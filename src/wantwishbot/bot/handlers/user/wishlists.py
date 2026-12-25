from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    add_wish_to_wishlist,
    create_wishlist,
    delete_wishlist,
    get_user_wishlists,
    get_wish_by_id,
    get_wishes_not_in_wishlist,
    get_wishlist_by_id,
    get_wishlist_wishes,
    move_user_wishlist,
    move_wishlist_item,
    remove_wish_from_wishlist,
    rename_wishlist,
    toggle_wishlist_public,
)
from wantwishbot.bot.keyboards.builders import (
    kb_back_main,
    kb_back_to_wishlist,
    kb_new_wish,
    kb_rename_wishlist,
    kb_wishlist_created,
    kb_wishlist_settings,
    kb_wishlist_view,
    kb_wishlists_list,
    kb_wishlists_reorder,
)
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishlistCD
from wantwishbot.bot.keyboards.section_placement import place_sections_after_wishes
from wantwishbot.bot.keyboards.wishlist_access import (
    add_access_button_to_settings,
    kb_wishlist_access_list,
)
from wantwishbot.bot.keyboards.wishlist_choose import kb_choose_wishlist
from wantwishbot.bot.keyboards.wishlist_io import add_io_buttons_to_wishlists
from wantwishbot.bot.keyboards.wishlist_pick import kb_pick_existing_wishes_multi
from wantwishbot.bot.keyboards.wishlist_reorder import kb_wishlist_reorder_full
from wantwishbot.bot.keyboards.wishlist_sections import add_sections_to_wishlist_view
from wantwishbot.bot.keyboards.wishlist_selection import (
    add_select_button_to_wishlists,
)
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import (
    CreateWishlistState,
    CreateWishState,
    EditWishlistState,
    MenuState,
)
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send
from wantwishbot.bot.utils.section_pages import (
    add_sections_mode_button,
    split_page,
)
from wantwishbot.db.repositories.nicknames import get_contact_nicknames_map
from wantwishbot.db.repositories.wishlist_access import (
    get_wishlist_viewers,
    toggle_wishlist_user_restriction,
)
from wantwishbot.db.repositories.wishlist_section_modes import (
    toggle_sections_every_page,
)
from wantwishbot.db.repositories.wishlist_sections import (
    get_sections_with_wishes,
    move_section,
    toggle_sections_at_end,
)

router = Router(name="user_wishlists")

_CHOOSE_ACTIONS = ("access", "share", "add_existing", "reorder", "view")
_CHOOSE_TEXTS: dict[str, str] = {
    "access": texts.CHOOSE_WISHLIST_ACCESS,
    "share": texts.CHOOSE_WISHLIST_SHARE,
    "add_existing": texts.CHOOSE_WISHLIST_PICK,
    "reorder": (
        f"{texts.em('reorder')} <b>Порядок желаний и папок</b>\n\n"
        "Выберите вишлист, в котором хотите изменить порядок:"
    ),
    "view": (
        f"{texts.em('group')} <b>Папки в вишлисте</b>\n\n"
        "Выберите вишлист — внутри него кнопка «Группировать» создаёт папки "
        "и переносит в них желания:"
    ),
}

_SECTIONS_REORDER_HINT = (
    "\n\nПапки: отправьте <code>п2 1</code>, чтобы поставить папку №2 на 1-е место."
)
_NEED_TWO_WISHLISTS = (
    "Для изменения порядка нужно минимум два вишлиста. "
    "Создать новый можно командой /newwishlist."
)


def _ensure_reorder_button(
    kb: InlineKeyboardMarkup,
    wishlist_id: int,
    page: int,
    sections: list,
    has_wishes: bool,
) -> InlineKeyboardMarkup:
    """Показывает «Изменить порядок», если есть что переставлять (в т. ч. папки)."""
    if not sections:
        return kb
    rows = [list(row) for row in kb.inline_keyboard]
    buttons = [b for row in rows for b in row]
    if any((b.callback_data or "").startswith("wl:reorder:") for b in buttons):
        return kb
    if len(sections) < 2 and not has_wishes:
        return kb
    reorder_row = [
        _btn_reorder(wishlist_id, page),
    ]
    anchor = next(
        (
            i
            for i, row in enumerate(rows)
            if any(
                (b.callback_data or "").startswith("wl:toggle_public_view:")
                for b in row
            )
        ),
        None,
    )
    if anchor is None:
        anchor = next(
            (
                i
                for i, row in enumerate(rows)
                if any((b.callback_data or "").startswith("wl:share:") for b in row)
            ),
            None,
        )
    if anchor is None:
        rows.append(reorder_row)
    else:
        rows.insert(anchor, reorder_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _btn_reorder(wishlist_id: int, page: int):
    from wantwishbot.bot.keyboards.builders import _btn

    return _btn(
        texts.BTN_REORDER_WISHLIST,
        WishlistCD(action="reorder", wishlist_id=wishlist_id, page=page).pack(),
        emoji_key="reorder",
    )


async def render_wishlists_list(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
) -> None:
    await state.set_state(MenuState.wishlists)
    all_wls = await get_user_wishlists(db_user.id)
    page_items, safe_page, total_pages = paginate(all_wls, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    if all_wls:
        text = texts.WISHLISTS_HEADER.format(total=len(all_wls))
    else:
        text = texts.WISHLISTS_EMPTY
    kb = kb_wishlists_list(page_items, len(all_wls), safe_page, total_pages, offset)
    kb = add_io_buttons_to_wishlists(kb, has_wishlists=bool(all_wls))
    if all_wls:
        kb = add_select_button_to_wishlists(kb, page=safe_page)
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_choose_wishlist(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    action: str,
    page: int = 1,
) -> None:
    await state.set_state(MenuState.wishlists)
    all_wls = await get_user_wishlists(db_user.id)
    page_items, safe_page, total_pages = paginate(all_wls, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = _CHOOSE_TEXTS[action] if all_wls else texts.CHOOSE_WISHLIST_EMPTY
    kb = kb_choose_wishlist(page_items, action, safe_page, total_pages, offset)
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wishlists_reorder(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
) -> None:
    await state.set_state(MenuState.wishlists_reorder)
    all_wls = await get_user_wishlists(db_user.id)
    page_items, safe_page, total_pages = paginate(all_wls, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    kb = kb_wishlists_reorder(
        page_items, len(all_wls), safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, texts.WISHLISTS_REORDER_HEADER, reply_markup=kb)


async def render_wishlist_view(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_view)
    wishes = await get_wishlist_wishes(wl.id)
    sections = await get_sections_with_wishes(wl.id)
    in_sections = {w.id for _, sw in sections for w in sw}
    unsectioned = [w for w in wishes if w.id not in in_sections]
    page_sections, page_items, safe_page, total_pages, offset = split_page(
        sections,
        unsectioned,
        page,
        ITEMS_PER_PAGE,
        wl.sections_every_page,
        wl.sections_at_end,
    )
    visibility = (
        texts.WISHLIST_VISIBILITY_PUBLIC
        if wl.is_public
        else texts.WISHLIST_VISIBILITY_PRIVATE
    )
    if wishes:
        text = texts.WISHLIST_VIEW_HEADER.format(
            title=html.escape(wl.title),
            visibility=visibility,
            count=len(wishes),
        )
    else:
        text = texts.WISHLIST_VIEW_EMPTY.format(
            title=html.escape(wl.title),
            visibility=visibility,
        )
    kb = kb_wishlist_view(
        wl.id,
        page_items,
        len(unsectioned),
        safe_page,
        total_pages,
        offset,
    )
    kb = add_sections_to_wishlist_view(
        kb,
        wl.id,
        page_sections,
        has_wishes=bool(wishes),
        is_public=wl.is_public,
        page=safe_page,
    )
    if wl.sections_at_end:
        kb = place_sections_after_wishes(kb, len(page_sections), len(page_items))
    kb = _ensure_reorder_button(kb, wl.id, safe_page, sections, bool(unsectioned))
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wishlist_settings(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_settings)
    visibility = (
        texts.WISHLIST_VISIBILITY_PUBLIC
        if wl.is_public
        else texts.WISHLIST_VISIBILITY_PRIVATE
    )
    created_str = wl.created_at.strftime("%d.%m.%Y %H:%M:%S")
    created_line = f"Создан: <code>{created_str} UTC</code>"
    base_text = texts.WISHLIST_SETTINGS_HEADER.format(
        title=html.escape(wl.title),
        visibility=visibility,
    )
    first_line, sep, rest = base_text.partition("\n")
    text = (
        f"{first_line}\n{created_line}{sep}{rest}"
        if sep
        else f"{base_text}\n{created_line}"
    )
    kb = add_access_button_to_settings(
        kb_wishlist_settings(wl.id, wl.is_public, page=page),
        wishlist_id=wl.id,
        page=page,
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wishlist_access(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_settings)
    entries = await get_wishlist_viewers(wl.id, db_user.id)
    page_items, safe_page, total_pages = paginate(entries, page, ITEMS_PER_PAGE)
    nicknames = await get_contact_nicknames_map(
        db_user.id, [e.user.id for e in page_items]
    )

    if wl.is_public:
        intro = texts.WISHLIST_ACCESS_INTRO_PUBLIC
        empty_hint = texts.WISHLIST_ACCESS_EMPTY_PUBLIC
    else:
        intro = texts.WISHLIST_ACCESS_INTRO_PRIVATE
        empty_hint = texts.WISHLIST_ACCESS_EMPTY_PRIVATE

    header = texts.WISHLIST_ACCESS_HEADER.format(
        title=html.escape(wl.title), intro=intro
    )
    text = header + (texts.WISHLIST_ACCESS_LEGEND if entries else empty_hint)
    kb = kb_wishlist_access_list(
        wishlist_id=wl.id,
        entries=page_items,
        page=safe_page,
        total_pages=total_pages,
        nicknames=nicknames,
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_wishlist_reorder(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_reorder)
    await state.update_data(reorder_wishlist_id=wl.id)
    all_wishes = await get_wishlist_wishes(wl.id)
    sections_data = await get_sections_with_wishes(wl.id)
    in_sections = {w.id for _, sw in sections_data for w in sw}
    wishes = [w for w in all_wishes if w.id not in in_sections]
    sections = [s for s, _ in sections_data]
    page_sections, page_items, safe_page, total_pages, offset = split_page(
        sections,
        wishes,
        page,
        ITEMS_PER_PAGE,
        wl.sections_every_page,
        wl.sections_at_end,
    )
    text = texts.WISHLIST_REORDER_HEADER.format(title=html.escape(wl.title))
    if len(sections) >= 2:
        text += _SECTIONS_REORDER_HINT
    kb = kb_wishlist_reorder_full(
        wl.id,
        sections,
        page_items,
        len(wishes),
        safe_page,
        total_pages,
        offset,
        sections_at_end=wl.sections_at_end,
        page_sections=page_sections,
    )
    if sections:
        kb = add_sections_mode_button(
            kb, wl.id, safe_page, wl.sections_every_page
        )
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_pick_existing_wishes(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
    reset: bool = False,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return

    data = await state.get_data()
    current_state = await state.get_state()
    keep_selection = (
        not reset
        and current_state == MenuState.wishlist_pick_existing.state
        and data.get("pick_wishlist_id") == wl.id
    )
    stored: list[int] = list(data.get("pick_selected", [])) if keep_selection else []

    await state.set_state(MenuState.wishlist_pick_existing)
    available = await get_wishes_not_in_wishlist(db_user.id, wl.id)
    available_ids = {w.id for w in available}
    selected = [wid for wid in stored if wid in available_ids]
    await state.update_data(pick_wishlist_id=wl.id, pick_selected=selected)

    page_items, safe_page, total_pages = paginate(available, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(wl.title)
    if available:
        text = texts.WISHLIST_PICK_MULTI_HEADER.format(
            title=title, selected=len(selected), total=len(available)
        )
    else:
        text = texts.WISHLIST_PICK_EXISTING_EMPTY.format(title=title)
    kb = kb_pick_existing_wishes_multi(
        wishlist_id=wl.id,
        wishes=page_items,
        selected_ids=set(selected),
        total_available=len(available),
        page=safe_page,
        total_pages=total_pages,
        offset=offset,
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


@router.message(Command("wishlists"))
async def cmd_wishlists(message: Message, db_user: User, state: FSMContext) -> None:
    await render_wishlists_list(message, db_user, state, page=1)


@router.message(Command("reorder"))
async def cmd_reorder(message: Message, db_user: User, state: FSMContext) -> None:
    if len(await get_user_wishlists(db_user.id)) < 2:
        await message.answer(_NEED_TWO_WISHLISTS)
        return
    await render_wishlists_reorder(message, db_user, state, page=1)


@router.message(Command("reorderwishes"))
async def cmd_reorderwishes(
    message: Message, db_user: User, state: FSMContext
) -> None:
    await render_choose_wishlist(message, db_user, state, "reorder", page=1)


@router.message(Command("sections"))
async def cmd_sections(message: Message, db_user: User, state: FSMContext) -> None:
    await render_choose_wishlist(message, db_user, state, "view", page=1)


@router.message(Command("access"))
async def cmd_access(message: Message, db_user: User, state: FSMContext) -> None:
    await render_choose_wishlist(message, db_user, state, "access", page=1)


@router.message(Command("share"))
async def cmd_share(message: Message, db_user: User, state: FSMContext) -> None:
    await render_choose_wishlist(message, db_user, state, "share", page=1)


@router.message(Command("pickwishes"))
async def cmd_pickwishes(message: Message, db_user: User, state: FSMContext) -> None:
    await render_choose_wishlist(message, db_user, state, "add_existing", page=1)


@router.callback_query(
    MenuCD.filter(F.action.in_({f"choose_{a}" for a in _CHOOSE_ACTIONS}))
)
async def cb_choose_wishlist(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    action = callback_data.action.removeprefix("choose_")
    await render_choose_wishlist(
        callback, db_user, state, action, page=callback_data.page
    )
    await callback.answer()


def _kb_new_wishlist() -> InlineKeyboardMarkup:
    return kb_back_main(MenuCD(action="wishlists", page=1).pack())


@router.message(Command("newwishlist"))
async def cmd_new_wishlist(message: Message, state: FSMContext) -> None:
    await state.set_state(CreateWishlistState.waiting_title)
    await message.answer(texts.WISHLIST_ASK_TITLE, reply_markup=_kb_new_wishlist())


@router.callback_query(MenuCD.filter(F.action == "wishlists"))
async def cb_wishlists(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlists_list(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "reorder_wishlists"))
async def cb_reorder_wishlists(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlists_reorder(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action.in_({"wl_up", "wl_down"})))
async def cb_move_user_wishlist(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    direction = "up" if callback_data.action == "wl_up" else "down"
    await move_user_wishlist(db_user.id, callback_data.wishlist_id, direction)
    await render_wishlists_reorder(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "new_wishlist"))
async def cb_new_wishlist(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CreateWishlistState.waiting_title)
    await smart_edit_or_send(
        callback, texts.WISHLIST_ASK_TITLE, reply_markup=_kb_new_wishlist()
    )
    await callback.answer()


@router.message(CreateWishlistState.waiting_title, F.text)
async def process_wishlist_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 100:
        await message.answer(texts.WISHLIST_TITLE_TOO_LONG, reply_markup=_kb_new_wishlist())
        return
    wl = await create_wishlist(db_user.id, title)
    await state.set_state(MenuState.wishlist_view)
    await message.answer(
        texts.WISHLIST_CREATED_EMPTY.format(title=html.escape(wl.title)),
        reply_markup=kb_wishlist_created(wl.id),
    )


@router.callback_query(WishlistCD.filter(F.action == "view"))
async def cb_wishlist_view(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlist_view(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "settings"))
async def cb_wishlist_settings(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlist_settings(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "access"))
async def cb_wishlist_access(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlist_access(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "toggle_user_access"))
async def cb_wishlist_toggle_user_access(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    restricted = await toggle_wishlist_user_restriction(
        wl.id, callback_data.user_id
    )
    msg = (
        texts.WISHLIST_ACCESS_RESTRICTED_ALERT
        if restricted
        else texts.WISHLIST_ACCESS_RESTORED_ALERT
    )
    await callback.answer(msg, show_alert=True)
    await render_wishlist_access(
        callback, db_user, state, wl.id, page=callback_data.page
    )


@router.callback_query(WishlistCD.filter(F.action == "rename"))
async def cb_wishlist_rename(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.update_data(
        edit_wishlist_id=wl.id,
        edit_wishlist_page=callback_data.page,
    )
    await state.set_state(EditWishlistState.waiting_new_title)
    await smart_edit_or_send(
        callback,
        texts.WISHLIST_ASK_NEW_TITLE.format(title=html.escape(wl.title)),
        reply_markup=kb_rename_wishlist(wl.id, callback_data.page),
    )
    await callback.answer()


@router.message(EditWishlistState.waiting_new_title, F.text)
async def process_wishlist_new_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    title = (message.text or "").strip()
    data = await state.get_data()
    wl_id: int = data["edit_wishlist_id"]
    page: int = data.get("edit_wishlist_page", 1)
    if not title or len(title) > 100:
        await message.answer(
            texts.WISHLIST_TITLE_TOO_LONG,
            reply_markup=kb_rename_wishlist(wl_id, page),
        )
        return
    wl = await rename_wishlist(wl_id, db_user.id, title)
    await state.clear()
    if wl is None:
        await message.answer(texts.NOT_FOUND_TEXT)
        return
    await message.answer(texts.WISHLIST_RENAMED.format(title=html.escape(wl.title)))
    await render_wishlist_settings(message, db_user, state, wl.id, page=page)


@router.callback_query(WishlistCD.filter(F.action == "toggle_public"))
async def cb_wishlist_toggle_public(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await toggle_wishlist_public(callback_data.wishlist_id, db_user.id)
    if wl is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    msg = (
        texts.WISHLIST_VISIBILITY_CHANGED_PUBLIC
        if wl.is_public
        else texts.WISHLIST_VISIBILITY_CHANGED_PRIVATE
    )
    await callback.answer(msg, show_alert=True)
    await render_wishlist_settings(
        callback, db_user, state, wl.id, page=callback_data.page
    )


@router.callback_query(WishlistCD.filter(F.action == "toggle_public_view"))
async def cb_wishlist_toggle_public_view(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await toggle_wishlist_public(callback_data.wishlist_id, db_user.id)
    if wl is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    msg = (
        texts.WISHLIST_VISIBILITY_CHANGED_PUBLIC
        if wl.is_public
        else texts.WISHLIST_VISIBILITY_CHANGED_PRIVATE
    )
    await callback.answer(msg, show_alert=True)
    await render_wishlist_view(
        callback, db_user, state, wl.id, page=callback_data.page
    )


@router.callback_query(WishlistCD.filter(F.action == "reorder"))
async def cb_wishlist_reorder(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_wishlist_reorder(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action.in_({"move_up", "move_down"})))
async def cb_wishlist_move(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    direction = "up" if callback_data.action == "move_up" else "down"
    await move_wishlist_item(wl.id, callback_data.wish_id, direction)
    await render_wishlist_reorder(
        callback, db_user, state, wl.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action.in_({"sec_up", "sec_down"})))
async def cb_wishlist_section_move(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    direction = "up" if callback_data.action == "sec_up" else "down"
    await move_section(wl.id, db_user.id, callback_data.wish_id, direction)
    await render_wishlist_reorder(
        callback, db_user, state, wl.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "sec_pos"))
async def cb_wishlist_sections_position(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await toggle_sections_at_end(wl.id, db_user.id)
    await render_wishlist_reorder(callback, db_user, state, wl.id, page=1)
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "sec_every"))
async def cb_wishlist_sections_every_page(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await toggle_sections_every_page(wl.id, db_user.id)
    await render_wishlist_reorder(callback, db_user, state, wl.id, page=1)
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "share"))
async def cb_wishlist_share(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    bot: Bot,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=wl_{wl.share_token}"
    text = texts.WISHLIST_SHARE_TEXT.format(
        title=html.escape(wl.title), link=link
    )
    await smart_edit_or_send(
        callback,
        text,
        reply_markup=kb_back_to_wishlist(
            wl.id, share_title=wl.title, share_link=link
        ),
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "delete"))
async def cb_wishlist_delete(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await delete_wishlist(callback_data.wishlist_id, db_user.id)
    if wl is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await callback.answer(
        texts.WISHLIST_DELETED.format(title=wl.title), show_alert=True
    )
    await render_wishlists_list(callback, db_user, state, page=1)


@router.callback_query(WishlistCD.filter(F.action == "add_existing"))
async def cb_wishlist_add_existing(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_pick_existing_wishes(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "toggle_pick"))
async def cb_wishlist_toggle_pick(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected: list[int] = list(data.get("pick_selected", []))
    if callback_data.wish_id in selected:
        selected.remove(callback_data.wish_id)
    else:
        selected.append(callback_data.wish_id)
    await state.update_data(
        pick_wishlist_id=callback_data.wishlist_id, pick_selected=selected
    )
    await state.set_state(MenuState.wishlist_pick_existing)
    await render_pick_existing_wishes(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "pick_all"))
async def cb_wishlist_pick_all(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    available = await get_wishes_not_in_wishlist(db_user.id, wl.id)
    await state.update_data(
        pick_wishlist_id=wl.id, pick_selected=[w.id for w in available]
    )
    await state.set_state(MenuState.wishlist_pick_existing)
    await render_pick_existing_wishes(
        callback, db_user, state, wl.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "pick_clear"))
async def cb_wishlist_pick_clear(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.update_data(
        pick_wishlist_id=callback_data.wishlist_id, pick_selected=[]
    )
    await state.set_state(MenuState.wishlist_pick_existing)
    await render_pick_existing_wishes(
        callback, db_user, state, callback_data.wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "pick_confirm"))
async def cb_wishlist_pick_confirm(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    data = await state.get_data()
    selected: list[int] = list(data.get("pick_selected", []))
    if not selected:
        await callback.answer(texts.WISHLIST_PICK_NOTHING_SELECTED, show_alert=True)
        return

    added = 0
    for wish_id in selected:
        wish = await get_wish_by_id(wish_id)
        if wish is None or wish.owner_id != db_user.id:
            continue
        if await add_wish_to_wishlist(wl.id, wish.id):
            added += 1

    await state.update_data(pick_selected=[])
    await callback.answer(
        texts.WISHLIST_PICK_ADDED.format(title=wl.title, count=added),
        show_alert=True,
    )
    await render_wishlist_view(callback, db_user, state, wl.id, page=1)


@router.callback_query(WishlistCD.filter(F.action == "new_wish"))
async def cb_wishlist_new_wish(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    state: FSMContext,
) -> None:
    await state.clear()
    await state.update_data(target_wishlist_id=callback_data.wishlist_id)
    await state.set_state(CreateWishState.waiting_title)
    await smart_edit_or_send(
        callback,
        texts.WISH_ASK_TITLE,
        reply_markup=kb_new_wish(callback_data.wishlist_id),
    )
    await callback.answer()


@router.callback_query(WishlistCD.filter(F.action == "remove_wish"))
async def cb_wishlist_remove_wish(
    callback: CallbackQuery,
    callback_data: WishlistCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await remove_wish_from_wishlist(wl.id, callback_data.wish_id)
    await callback.answer(texts.WISH_REMOVED_FROM_WISHLIST, show_alert=True)
    await render_wishlist_view(callback, db_user, state, wl.id, page=1)
