from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    add_wish_field,
    add_wish_fields_bulk,
    create_wish,
    create_wishes_bulk,
    delete_wish,
    delete_wish_field,
    get_user_wishes,
    get_wish_by_id,
    get_wishlist_by_id,
    move_wish_field,
    rename_wish,
    toggle_wish_fulfilled,
    update_wish_photo,
)
from wantwishbot.bot.handlers.user.wishlists import render_wishlist_view
from wantwishbot.bot.keyboards.back_nav import apply_wish_back
from wantwishbot.bot.keyboards.builders import (
    kb_manage_wish_fields,
    kb_new_wish,
    kb_rename_wish,
    kb_wish_detail,
    kb_wish_fields_menu,
    kb_wish_fields_reorder,
    kb_wishes_back,
    kb_wishes_list,
)
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishCD
from wantwishbot.bot.keyboards.wishes_bulk import add_select_all_button
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import (
    CreateWishState,
    EditWishState,
    MenuState,
)
from wantwishbot.bot.utils.helpers import (
    format_wish_details,
    paginate,
    parse_quick_fields,
    parse_quick_wishes,
    smart_edit_or_send,
)
from wantwishbot.services.parsers import normalize_links

router = Router(name="user_wishes")

_WISH_INNER_STATES = {
    MenuState.wish_view.state,
    MenuState.wish_fields_menu.state,
    MenuState.wish_fields_reorder.state,
    MenuState.wish_manage_fields.state,
}


async def render_wishes_list(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
) -> None:
    await state.set_state(MenuState.wishes)
    wishes = await get_user_wishes(db_user.id)
    page_items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    if wishes:
        fulfilled = sum(1 for w in wishes if w.is_fulfilled)
        active = len(wishes) - fulfilled
        text = texts.WISHES_HEADER.format(
            total=len(wishes), fulfilled=fulfilled, active=active
        )
    else:
        text = texts.WISHES_EMPTY
    kb = kb_wishes_list(page_items, safe_page, total_pages, offset)
    if wishes:
        kb = add_select_all_button(kb, page=safe_page)
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wish_detail(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wish_id: int,
    wishlist_id: int = 0,
    page: int = 1,
    section_id: int = 0,
    folder_id: int = 0,
) -> None:
    wish = await get_wish_by_id(wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    cur_state = await state.get_state()
    data = await state.get_data()
    if section_id or folder_id:
        await state.update_data(
            wish_back_ctx={
                "wish_id": wish_id,
                "section_id": section_id,
                "folder_id": folder_id,
                "page": page,
            }
        )
    elif cur_state in _WISH_INNER_STATES:
        ctx = data.get("wish_back_ctx") or {}
        if ctx.get("wish_id") == wish_id:
            section_id = int(ctx.get("section_id", 0))
            folder_id = int(ctx.get("folder_id", 0))
            page = int(ctx.get("page", page))
    else:
        await state.update_data(wish_back_ctx=None)

    await state.set_state(MenuState.wish_view)
    status = (
        texts.WISH_STATUS_FULFILLED if wish.is_fulfilled else texts.WISH_STATUS_ACTIVE
    )
    text = texts.WISH_DETAIL_TEXT.format(
        title=html.escape(wish.title),
        status=status,
        details_block=format_wish_details(wish),
    )
    kb = kb_wish_detail(wish, wishlist_id=wishlist_id, page=page)
    kb = apply_wish_back(kb, wishlist_id, section_id, folder_id, page)
    await smart_edit_or_send(
        target, text, reply_markup=kb, photo_file_id=wish.photo_file_id
    )


async def render_wish_fields_menu(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wish_id: int,
    wishlist_id: int = 0,
    page: int = 1,
) -> None:
    wish = await get_wish_by_id(wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wish_fields_menu)
    text = texts.WISH_FIELDS_MENU_TEXT.format(
        title=html.escape(wish.title),
        details_block=format_wish_details(wish),
    )
    kb = kb_wish_fields_menu(wish, wishlist_id=wishlist_id, page=page)
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wish_fields_reorder(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wish_id: int,
    wishlist_id: int = 0,
    page: int = 1,
) -> None:
    wish = await get_wish_by_id(wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wish_fields_reorder)
    text = texts.WISH_FIELDS_REORDER_TEXT.format(title=html.escape(wish.title))
    kb = kb_wish_fields_reorder(wish, wishlist_id=wishlist_id, page=page)
    await smart_edit_or_send(target, text, reply_markup=kb)


@router.message(Command("wishes"))
async def cmd_wishes(message: Message, db_user: User, state: FSMContext) -> None:
    await render_wishes_list(message, db_user, state, page=1)


@router.message(Command("addwish"))
async def cmd_add_wish(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(CreateWishState.waiting_title)
    await message.answer(texts.WISH_ASK_TITLE, reply_markup=kb_new_wish())


@router.callback_query(MenuCD.filter(F.action == "wishes"))
async def cb_wishes(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishes_list(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "new_wish"))
async def cb_new_wish(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(CreateWishState.waiting_title)
    await smart_edit_or_send(callback, texts.WISH_ASK_TITLE, reply_markup=kb_new_wish())
    await callback.answer()


@router.message(CreateWishState.waiting_title, F.text)
async def process_wish_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    raw_html = (message.html_text or "").strip()
    data = await state.get_data()
    target_wl_id: int | None = data.get("target_wishlist_id")
    if not raw_html:
        await message.answer(
            texts.WISH_TITLE_TOO_LONG, reply_markup=kb_new_wish(target_wl_id)
        )
        return

    if "\n" in raw_html:
        parsed = parse_quick_wishes(raw_html)
        if parsed:
            created = await create_wishes_bulk(
                owner_id=db_user.id,
                items=parsed,
                wishlist_id=target_wl_id,
            )
            await state.clear()

            if target_wl_id:
                wl = await get_wishlist_by_id(target_wl_id)
                if wl is not None:
                    await message.answer(
                        texts.WISHES_BULK_CREATED_AND_LINKED.format(
                            wl_title=html.escape(wl.title), count=len(created)
                        )
                    )
                    if len(created) == 1:
                        await render_wish_detail(
                            message,
                            db_user,
                            state,
                            wish_id=created[0].id,
                            wishlist_id=wl.id,
                        )
                    else:
                        await render_wishlist_view(
                            message, db_user, state, wl.id, page=1
                        )
                    return

            await message.answer(
                texts.WISHES_BULK_CREATED.format(count=len(created))
            )
            if len(created) == 1:
                await render_wish_detail(
                    message, db_user, state, wish_id=created[0].id
                )
            else:
                await render_wishes_list(message, db_user, state, page=1)
            return

    title = (message.text or "").strip()
    if not title or len(title) > 150:
        await message.answer(texts.WISH_TITLE_TOO_LONG, reply_markup=kb_new_wish(target_wl_id))
        return

    wish = await create_wish(
        owner_id=db_user.id,
        title=title,
        wishlist_id=target_wl_id,
    )
    await state.clear()

    if target_wl_id:
        wl = await get_wishlist_by_id(target_wl_id)
        if wl is not None:
            await message.answer(
                texts.WISH_CREATED_AND_LINKED.format(
                    title=html.escape(wish.title),
                    wl_title=html.escape(wl.title),
                )
            )
            await render_wish_detail(
                message, db_user, state, wish_id=wish.id, wishlist_id=wl.id
            )
            return

    await message.answer(texts.WISH_CREATED.format(title=html.escape(wish.title)))
    await render_wish_detail(message, db_user, state, wish_id=wish.id)


@router.callback_query(WishCD.filter(F.action == "view"))
async def cb_wish_view(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wish_detail(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
        section_id=callback_data.section_id,
        folder_id=callback_data.folder_id,
    )
    await callback.answer()


@router.callback_query(WishCD.filter(F.action == "fields_menu"))
async def cb_wish_fields_menu(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wish_fields_menu(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )
    await callback.answer()


@router.callback_query(WishCD.filter(F.action == "rename"))
async def cb_wish_rename(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wish = await get_wish_by_id(callback_data.wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.update_data(
        edit_wish_id=wish.id,
        edit_wishlist_id=callback_data.wishlist_id,
        edit_page=callback_data.page,
    )
    await state.set_state(EditWishState.waiting_new_title)
    await smart_edit_or_send(
        callback,
        texts.WISH_ASK_NEW_TITLE.format(title=html.escape(wish.title)),
        reply_markup=kb_rename_wish(
            wish.id, callback_data.wishlist_id, callback_data.page
        ),
    )
    await callback.answer()


@router.message(EditWishState.waiting_new_title, F.text)
async def process_wish_new_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    title = (message.text or "").strip()
    data = await state.get_data()
    wish_id: int = data["edit_wish_id"]
    wishlist_id: int = data.get("edit_wishlist_id", 0)
    page: int = data.get("edit_page", 1)
    if not title or len(title) > 150:
        await message.answer(
            texts.WISH_TITLE_TOO_LONG,
            reply_markup=kb_rename_wish(wish_id, wishlist_id, page),
        )
        return
    wish = await rename_wish(wish_id, db_user.id, title)
    back_ctx = data.get("wish_back_ctx")
    await state.clear()
    if back_ctx:
        await state.update_data(wish_back_ctx=back_ctx)
    if wish is None:
        await message.answer(texts.NOT_FOUND_TEXT)
        return
    await message.answer(texts.WISH_RENAMED.format(title=html.escape(wish.title)))
    await render_wish_fields_menu(
        message, db_user, state, wish_id=wish.id, wishlist_id=wishlist_id, page=page
    )


@router.callback_query(WishCD.filter(F.action == "fields_reorder"))
async def cb_wish_fields_reorder(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wish_fields_reorder(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )
    await callback.answer()


@router.callback_query(WishCD.filter(F.action.in_({"field_up", "field_down"})))
async def cb_move_wish_field(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    direction = "up" if callback_data.action == "field_up" else "down"
    await move_wish_field(
        callback_data.wish_id, db_user.id, callback_data.field_id, direction
    )
    await render_wish_fields_reorder(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )
    await callback.answer()


@router.callback_query(WishCD.filter(F.action == "toggle"))
async def cb_wish_toggle(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wish = await toggle_wish_fulfilled(callback_data.wish_id, db_user.id)
    if wish is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    status = (
        texts.WISH_STATUS_FULFILLED if wish.is_fulfilled else texts.WISH_STATUS_ACTIVE
    )
    await callback.answer(texts.WISH_STATUS_UPDATED.format(status=status))
    await render_wish_detail(
        callback,
        db_user,
        state,
        wish_id=wish.id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )


@router.callback_query(WishCD.filter(F.action == "delete"))
async def cb_wish_delete(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    ctx = data.get("wish_back_ctx") or {}
    wish = await delete_wish(callback_data.wish_id, db_user.id)
    if wish is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await callback.answer(
        texts.WISH_DELETED.format(title=wish.title), show_alert=True
    )
    if ctx.get("wish_id") == callback_data.wish_id and ctx.get("section_id"):
        from wantwishbot.bot.handlers.user.wishlist_sections import render_section_view

        await render_section_view(
            callback,
            db_user,
            state,
            section_id=int(ctx["section_id"]),
            page=int(ctx.get("page", 1)),
        )
    elif ctx.get("wish_id") == callback_data.wish_id and ctx.get("folder_id"):
        from wantwishbot.bot.handlers.user.wish_folders import render_folder_view

        await render_folder_view(
            callback,
            db_user,
            state,
            folder_id=int(ctx["folder_id"]),
            page=int(ctx.get("page", 1)),
        )
    elif callback_data.wishlist_id:
        await render_wishlist_view(
            callback, db_user, state, callback_data.wishlist_id, page=1
        )
    else:
        await render_wishes_list(callback, db_user, state, page=1)


@router.callback_query(WishCD.filter(F.action == "add_field"))
async def cb_add_field(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wish = await get_wish_by_id(callback_data.wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.update_data(
        edit_wish_id=wish.id,
        edit_wishlist_id=callback_data.wishlist_id,
        edit_page=callback_data.page,
    )
    await state.set_state(EditWishState.waiting_field_name)
    await smart_edit_or_send(
        callback,
        texts.WISH_ASK_FIELD_NAME.format(title=html.escape(wish.title)),
        reply_markup=kb_wishes_back(
            wish.id, callback_data.wishlist_id, callback_data.page
        ),
    )
    await callback.answer()


@router.message(EditWishState.waiting_field_name, F.text)
async def process_field_name(
    message: Message, db_user: User, state: FSMContext
) -> None:
    raw_html = (message.html_text or "").strip()
    quick_fields = parse_quick_fields(raw_html)
    data = await state.get_data()

    if quick_fields:
        wish_id: int = data["edit_wish_id"]
        wishlist_id: int = data.get("edit_wishlist_id", 0)
        page: int = data.get("edit_page", 1)
        back_ctx = data.get("wish_back_ctx")

        added = await add_wish_fields_bulk(wish_id, db_user.id, quick_fields)
        await state.clear()
        if back_ctx:
            await state.update_data(wish_back_ctx=back_ctx)
        await message.answer(texts.WISH_FIELDS_BULK_ADDED.format(count=added))
        await render_wish_fields_menu(
            message,
            db_user,
            state,
            wish_id=wish_id,
            wishlist_id=wishlist_id,
            page=page,
        )
        return

    name = raw_html
    if not name or len(name) > 100:
        await message.answer(
            texts.WISH_FIELD_NAME_TOO_LONG,
            reply_markup=kb_wishes_back(
                data["edit_wish_id"],
                data.get("edit_wishlist_id", 0),
                data.get("edit_page", 1),
            ),
        )
        return
    await state.update_data(field_name=name)
    await state.set_state(EditWishState.waiting_field_value)
    await message.answer(
        texts.WISH_ASK_FIELD_VALUE.format(field_name=name),
        reply_markup=kb_wishes_back(
            data["edit_wish_id"],
            data.get("edit_wishlist_id", 0),
            data.get("edit_page", 1),
        ),
    )


@router.message(EditWishState.waiting_field_value, F.text)
async def process_field_value(
    message: Message, db_user: User, state: FSMContext
) -> None:
    value = normalize_links((message.html_text or "").strip())[:1000]
    data = await state.get_data()
    wish_id: int = data["edit_wish_id"]
    wishlist_id: int = data.get("edit_wishlist_id", 0)
    page: int = data.get("edit_page", 1)
    field_name: str = data["field_name"]
    back_ctx = data.get("wish_back_ctx")

    await add_wish_field(wish_id, db_user.id, field_name, value)
    await state.clear()
    if back_ctx:
        await state.update_data(wish_back_ctx=back_ctx)
    await message.answer(texts.WISH_FIELD_ADDED.format(field_name=field_name))
    await render_wish_fields_menu(
        message, db_user, state, wish_id=wish_id, wishlist_id=wishlist_id, page=page
    )


@router.callback_query(WishCD.filter(F.action == "manage_fields"))
async def cb_manage_fields(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wish = await get_wish_by_id(callback_data.wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.set_state(MenuState.wish_manage_fields)
    text = texts.WISH_MANAGE_FIELDS_TEXT.format(title=html.escape(wish.title))
    kb = kb_manage_wish_fields(
        wish, wishlist_id=callback_data.wishlist_id, page=callback_data.page
    )
    await smart_edit_or_send(callback, text, reply_markup=kb)
    await callback.answer()


@router.callback_query(WishCD.filter(F.action == "del_field"))
async def cb_del_field(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await delete_wish_field(callback_data.field_id, db_user.id)
    await callback.answer(texts.WISH_FIELD_DELETED)
    await render_wish_fields_menu(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )


@router.callback_query(WishCD.filter(F.action == "set_photo"))
async def cb_set_photo(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wish = await get_wish_by_id(callback_data.wish_id)
    if wish is None or wish.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.update_data(
        edit_wish_id=wish.id,
        edit_wishlist_id=callback_data.wishlist_id,
        edit_page=callback_data.page,
    )
    await state.set_state(EditWishState.waiting_photo)
    await smart_edit_or_send(
        callback,
        texts.WISH_ASK_PHOTO.format(title=html.escape(wish.title)),
        reply_markup=kb_wishes_back(
            wish.id, callback_data.wishlist_id, callback_data.page
        ),
    )
    await callback.answer()


@router.message(EditWishState.waiting_photo, F.photo)
async def process_wish_photo(
    message: Message, db_user: User, state: FSMContext
) -> None:
    assert message.photo is not None
    file_id = message.photo[-1].file_id
    data = await state.get_data()
    wish_id: int = data["edit_wish_id"]
    wishlist_id: int = data.get("edit_wishlist_id", 0)
    page: int = data.get("edit_page", 1)
    back_ctx = data.get("wish_back_ctx")

    await update_wish_photo(wish_id, db_user.id, file_id)
    await state.clear()
    if back_ctx:
        await state.update_data(wish_back_ctx=back_ctx)
        await state.set_state(MenuState.wish_view)
    await message.answer(texts.WISH_PHOTO_UPDATED)
    await render_wish_detail(
        message, db_user, state, wish_id=wish_id, wishlist_id=wishlist_id, page=page
    )


@router.message(EditWishState.waiting_photo)
async def process_wish_photo_invalid(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await message.answer(
        texts.WISH_PHOTO_INVALID,
        reply_markup=kb_wishes_back(
            data["edit_wish_id"],
            data.get("edit_wishlist_id", 0),
            data.get("edit_page", 1),
        ),
    )


@router.callback_query(WishCD.filter(F.action == "del_photo"))
async def cb_del_photo(
    callback: CallbackQuery,
    callback_data: WishCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await update_wish_photo(callback_data.wish_id, db_user.id, None)
    await callback.answer(texts.WISH_PHOTO_REMOVED)
    await render_wish_fields_menu(
        callback,
        db_user,
        state,
        wish_id=callback_data.wish_id,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
    )
