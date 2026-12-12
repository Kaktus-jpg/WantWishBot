from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    create_wish,
    delete_wish,
    get_user_wishes,
    get_wish_by_id,
    get_wishlist_by_id,
    toggle_wish_fulfilled,
)
from wantwishbot.bot.handlers.user.wishlists import render_wishlist_view
from wantwishbot.bot.keyboards.builders import (
    kb_cancel,
    kb_skip_or_cancel,
    kb_wish_detail,
    kb_wishes_list,
)
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import CreateWishState, MenuState
from wantwishbot.bot.utils.helpers import (
    format_wish_details,
    paginate,
    smart_edit_or_send,
)

router = Router(name="user_wishes")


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
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wish_detail(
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
    await smart_edit_or_send(
        target, text, reply_markup=kb, photo_file_id=wish.photo_file_id
    )


async def _finish_create_wish(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    description: str | None,
) -> None:
    data = await state.get_data()
    title: str = data["wish_title"]
    photo_file_id: str | None = data.get("wish_photo")
    price: str | None = data.get("wish_price")
    target_wl_id: int | None = data.get("target_wishlist_id")

    wish = await create_wish(
        owner_id=db_user.id,
        title=title,
        photo_file_id=photo_file_id,
        price=price,
        description=description,
        wishlist_id=target_wl_id,
    )
    await state.clear()

    if target_wl_id:
        wl = await get_wishlist_by_id(target_wl_id)
        if wl is not None:
            msg_text = texts.WISH_CREATED_AND_LINKED.format(
                title=html.escape(wish.title),
                wl_title=html.escape(wl.title),
            )
            if isinstance(target, CallbackQuery):
                await target.answer(msg_text, show_alert=True)
            else:
                await target.answer(msg_text)
            await render_wishlist_view(target, db_user, state, wl.id, page=1)
            return

    msg_text = texts.WISH_CREATED.format(title=html.escape(wish.title))
    if isinstance(target, CallbackQuery):
        await target.answer(msg_text, show_alert=True)
    else:
        await target.answer(msg_text)
    await render_wish_detail(target, db_user, state, wish.id)


# ---- Команды ----
@router.message(Command("wishes"))
async def cmd_wishes(message: Message, db_user: User, state: FSMContext) -> None:
    await render_wishes_list(message, db_user, state, page=1)


@router.message(Command("addwish"))
async def cmd_add_wish(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(CreateWishState.waiting_title)
    await message.answer(texts.WISH_ASK_TITLE, reply_markup=kb_cancel())


# ---- Callbacks списка и просмотра ----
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
    await smart_edit_or_send(callback, texts.WISH_ASK_TITLE, reply_markup=kb_cancel())
    await callback.answer()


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
    wish = await delete_wish(callback_data.wish_id, db_user.id)
    if wish is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await callback.answer(
        texts.WISH_DELETED.format(title=wish.title), show_alert=True
    )
    if callback_data.wishlist_id:
        await render_wishlist_view(
            callback, db_user, state, callback_data.wishlist_id, page=1
        )
    else:
        await render_wishes_list(callback, db_user, state, page=1)


# ---- FSM создания желания ----
@router.message(CreateWishState.waiting_title, F.text)
async def process_wish_title(message: Message, state: FSMContext) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 150:
        await message.answer(texts.WISH_TITLE_TOO_LONG, reply_markup=kb_cancel())
        return
    await state.update_data(wish_title=title)
    await state.set_state(CreateWishState.waiting_photo)
    await message.answer(
        texts.WISH_ASK_PHOTO, reply_markup=kb_skip_or_cancel("photo")
    )


@router.message(CreateWishState.waiting_photo, F.photo)
async def process_wish_photo(message: Message, state: FSMContext) -> None:
    assert message.photo is not None
    file_id = message.photo[-1].file_id
    await state.update_data(wish_photo=file_id)
    await state.set_state(CreateWishState.waiting_price)
    await message.answer(
        texts.WISH_ASK_PRICE, reply_markup=kb_skip_or_cancel("price")
    )


@router.message(CreateWishState.waiting_photo)
async def process_wish_photo_invalid(message: Message) -> None:
    await message.answer(
        texts.WISH_PHOTO_INVALID, reply_markup=kb_skip_or_cancel("photo")
    )


@router.callback_query(
    CreateWishState.waiting_photo, MenuCD.filter(F.action == "skip_photo")
)
async def cb_skip_photo(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(wish_photo=None)
    await state.set_state(CreateWishState.waiting_price)
    await smart_edit_or_send(
        callback, texts.WISH_ASK_PRICE, reply_markup=kb_skip_or_cancel("price")
    )
    await callback.answer()


@router.message(CreateWishState.waiting_price, F.text)
async def process_wish_price(message: Message, state: FSMContext) -> None:
    price = (message.text or "").strip()[:100]
    await state.update_data(wish_price=price)
    await state.set_state(CreateWishState.waiting_extra)
    await message.answer(
        texts.WISH_ASK_EXTRA, reply_markup=kb_skip_or_cancel("extra")
    )


@router.callback_query(
    CreateWishState.waiting_price, MenuCD.filter(F.action == "skip_price")
)
async def cb_skip_price(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(wish_price=None)
    await state.set_state(CreateWishState.waiting_extra)
    await smart_edit_or_send(
        callback, texts.WISH_ASK_EXTRA, reply_markup=kb_skip_or_cancel("extra")
    )
    await callback.answer()


@router.message(CreateWishState.waiting_extra, F.text)
async def process_wish_extra(
    message: Message, db_user: User, state: FSMContext
) -> None:
    extra = (message.text or "").strip()[:1000]
    await _finish_create_wish(message, db_user, state, description=extra)


@router.callback_query(
    CreateWishState.waiting_extra, MenuCD.filter(F.action == "skip_extra")
)
async def cb_skip_extra(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    await _finish_create_wish(callback, db_user, state, description=None)
