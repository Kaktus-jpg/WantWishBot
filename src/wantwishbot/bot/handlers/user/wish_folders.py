from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User, Wish
from wantwishbot.bot.handlers.user.wishes import render_wishes_list
from wantwishbot.bot.handlers.user.wishlists import (
    render_pick_existing_wishes,
    render_wishlist_view,
)
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.keyboards.wish_folders import (
    FolderCD,
    kb_add_pick,
    kb_back_main,
    kb_cancel,
    kb_choose_folder,
    kb_delete_confirm,
    kb_folder_select,
    kb_folder_settings,
    kb_folder_unlink,
    kb_folder_view,
    kb_folder_wl_select,
    kb_folders_list,
    kb_scope_pick,
)
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import (
    paginate,
    parse_quick_fields,
    parse_quick_wishes,
    smart_edit_or_send,
)
from wantwishbot.db.repositories.wish_folders import (
    add_fields_to_wishes,
    add_wishes_to_folder,
    create_folder,
    delete_folder,
    get_folder_by_id,
    get_folder_wishes,
    get_user_folders,
    remove_wish_from_folder,
    rename_folder,
)
from wantwishbot.db.repositories.wishes import (
    create_wish,
    create_wishes_bulk,
    get_user_wishes,
    get_wish_by_id,
)
from wantwishbot.db.repositories.wishlists import (
    add_wish_to_wishlist,
    get_wishes_not_in_wishlist,
    get_wishlist_by_id,
    get_wishlist_wishes,
)

router = Router(name="user_wish_folders")


class FolderState(StatesGroup):
    waiting_title = State()
    waiting_new_title = State()
    waiting_fields = State()
    waiting_new_wish = State()


async def _folder_or_alert(
    callback: CallbackQuery, db_user: User, folder_id: int
):
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return None
    return folder


async def _available_for_folder(owner_id: int, folder_id: int) -> list[Wish]:
    in_folder = {w.id for w in await get_folder_wishes(folder_id)}
    return [w for w in await get_user_wishes(owner_id) if w.id not in in_folder]


async def render_folders_list(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
    wishlist_id: int = 0,
) -> None:
    if not wishlist_id:
        await state.set_state(None)
    folders = await get_user_folders(db_user.id)
    items, safe_page, total_pages = paginate(folders, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = (
        ft.FOLDERS_HEADER.format(total=len(folders)) if folders else ft.FOLDERS_EMPTY
    )
    markup = kb_folders_list(items, safe_page, total_pages, offset, wishlist_id)
    await smart_edit_or_send(target, text, reply_markup=markup)


@router.message(Command("folders"))
async def cmd_folders(message: Message, db_user: User, state: FSMContext) -> None:
    await render_folders_list(message, db_user, state, page=1)


async def render_folder_view(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    folder_id: int,
    page: int = 1,
    wishlist_id: int = 0,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    if not wishlist_id:
        await state.set_state(None)
    wishes = await get_folder_wishes(folder.id)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(folder.title)
    if wishes:
        text = ft.FOLDER_VIEW_HEADER.format(title=title, count=len(wishes))
    else:
        text = ft.FOLDER_VIEW_EMPTY.format(title=title)
    markup = kb_folder_view(
        folder, items, len(wishes), safe_page, total_pages, offset, wishlist_id
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_folder_select(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    folder_id: int,
    page: int = 1,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    wishes = await get_folder_wishes(folder.id)
    data = await state.get_data()
    stored = data.get("fw_sel", []) if data.get("fw_sel_folder") == folder.id else []
    valid = {w.id for w in wishes}
    selected = [wid for wid in stored if wid in valid]
    await state.update_data(fw_sel_folder=folder.id, fw_sel=selected)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = ft.FOLDER_SELECT_HEADER.format(
        title=html.escape(folder.title),
        selected=len(selected),
        total=len(wishes),
    )
    markup = kb_folder_select(
        folder.id, items, set(selected), len(wishes), safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_folder_wl_select(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    folder_id: int,
    wishlist_id: int,
    page: int = 1,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    wishes = await get_folder_wishes(folder.id)
    data = await state.get_data()
    same = (
        data.get("fw_wls_folder") == folder.id
        and data.get("fw_wls_wl") == wishlist_id
    )
    stored = data.get("fw_wls_sel", []) if same else []
    valid = {w.id for w in wishes}
    selected = [wid for wid in stored if wid in valid]
    await state.update_data(
        fw_wls_folder=folder.id, fw_wls_wl=wishlist_id, fw_wls_sel=selected
    )
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = ft.FOLDER_WL_SELECT_HEADER.format(
        title=html.escape(folder.title),
        selected=len(selected),
        total=len(wishes),
    )
    markup = kb_folder_wl_select(
        folder.id,
        wishlist_id,
        items,
        set(selected),
        len(wishes),
        safe_page,
        total_pages,
        offset,
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_folder_settings(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    folder_id: int,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(None)
    text = ft.FOLDER_SETTINGS_HEADER.format(
        title=html.escape(folder.title), count=len(folder.items)
    )
    await smart_edit_or_send(
        target,
        text,
        reply_markup=kb_folder_settings(folder.id, len(folder.items)),
    )


async def render_folder_edit(
    target: Message | CallbackQuery,
    db_user: User,
    folder_id: int,
    page: int = 1,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    wishes = await get_folder_wishes(folder.id)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = ft.FOLDER_EDIT_HEADER.format(title=html.escape(folder.title))
    markup = kb_folder_unlink(folder.id, items, safe_page, total_pages, offset)
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_add_pick(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    folder_id: int,
    page: int = 1,
) -> None:
    folder = await get_folder_by_id(folder_id)
    if folder is None or folder.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    available = await _available_for_folder(db_user.id, folder.id)
    data = await state.get_data()
    stored = data.get("fw_add_sel", []) if data.get("fw_add_folder") == folder.id else []
    valid = {w.id for w in available}
    selected = [wish_id for wish_id in stored if wish_id in valid]
    await state.update_data(fw_add_folder=folder.id, fw_add_sel=selected)
    items, safe_page, total_pages = paginate(available, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(folder.title)
    if available:
        text = ft.ADD_PICK_HEADER.format(
            title=title, selected=len(selected), total=len(available)
        )
    else:
        text = ft.ADD_PICK_EMPTY.format(title=title)
    markup = kb_add_pick(
        folder.id,
        items,
        set(selected),
        len(available),
        safe_page,
        total_pages,
        offset,
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_choose_folder(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
) -> None:
    data = await state.get_data()
    count = len(data.get("fw_ids", []))
    folders = await get_user_folders(db_user.id)
    items, safe_page, total_pages = paginate(folders, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    markup = kb_choose_folder(items, safe_page, total_pages, offset)
    await smart_edit_or_send(
        target, ft.CHOOSE_FOLDER_TEXT.format(count=count), reply_markup=markup
    )


async def render_scope_pick(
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
    wishes = await get_wishlist_wishes(wl.id)
    data = await state.get_data()
    stored = data.get("fw_scope_sel", []) if data.get("fw_scope_wl") == wl.id else []
    valid = {w.id for w in wishes}
    selected = [wish_id for wish_id in stored if wish_id in valid]
    await state.update_data(fw_scope_wl=wl.id, fw_scope_sel=selected)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(wl.title)
    if wishes:
        text = ft.SCOPE_PICK_HEADER.format(
            title=title, selected=len(selected), total=len(wishes)
        )
    else:
        text = ft.SCOPE_EMPTY.format(title=title)
    markup = kb_scope_pick(
        wl.id, items, set(selected), len(wishes), safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def start_group_flow(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wish_ids: list[int],
    back_wishlist_id: int = 0,
    page: int = 1,
) -> None:
    """Запускает выбор папки для уже отмеченных желаний."""
    await state.set_state(None)
    await state.set_data(
        {
            "fw_ids": sorted(set(wish_ids)),
            "fw_wl": back_wishlist_id,
            "fw_page": page,
        }
    )
    await render_choose_folder(target, db_user, state, page=1)


async def start_fields_flow(
    target: Message | CallbackQuery,
    state: FSMContext,
    wish_ids: list[int],
    page: int = 1,
) -> None:
    """Запускает ввод характеристик, которые получат все выбранные желания."""
    ids = sorted(set(wish_ids))
    await state.set_state(FolderState.waiting_fields)
    await state.set_data({"fw_ids": ids, "fw_wl": 0, "fw_page": page})
    await smart_edit_or_send(
        target,
        ft.BULK_FIELDS_ASK.format(count=len(ids)),
        reply_markup=kb_back_main(
            texts.BTN_BACK, MenuCD(action="wishes", page=page).pack()
        ),
    )


@router.callback_query(FolderCD.filter(F.action == "list"))
async def cb_folders_list(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_folders_list(
        callback, db_user, state, callback_data.page, callback_data.wishlist_id
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "view"))
async def cb_folder_view(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_folder_view(
        callback,
        db_user,
        state,
        callback_data.folder_id,
        callback_data.page,
        callback_data.wishlist_id,
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "sel_open"))
async def cb_folder_sel_open(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.update_data(fw_sel_folder=callback_data.folder_id, fw_sel=[])
    await render_folder_select(callback, db_user, state, callback_data.folder_id)
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action.in_({"sel_tg", "sel_all", "sel_pg"})))
async def cb_folder_sel_update(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    data = await state.get_data()
    stored = list(data.get("fw_sel", [])) if data.get("fw_sel_folder") == folder.id else []
    if callback_data.action == "sel_tg":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "sel_all":
        stored = [w.id for w in await get_folder_wishes(folder.id)]
    await state.update_data(fw_sel_folder=folder.id, fw_sel=stored)
    await render_folder_select(
        callback, db_user, state, folder.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "sel_rm"))
async def cb_folder_sel_remove(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    data = await state.get_data()
    stored = list(data.get("fw_sel", [])) if data.get("fw_sel_folder") == folder.id else []
    if not stored:
        await callback.answer(ft.FOLDER_NOTHING_SELECTED, show_alert=True)
        return
    removed = 0
    for wid in stored:
        if await remove_wish_from_folder(folder.id, db_user.id, wid):
            removed += 1
    await state.update_data(fw_sel=[])
    await callback.answer(
        ft.FOLDER_WISHES_REMOVED.format(count=removed), show_alert=True
    )
    await render_folder_view(callback, db_user, state, folder.id)


@router.callback_query(FolderCD.filter(F.action == "wl_sel_open"))
async def cb_folder_wl_sel_open(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.update_data(
        fw_wls_folder=callback_data.folder_id,
        fw_wls_wl=callback_data.wishlist_id,
        fw_wls_sel=[],
    )
    await render_folder_wl_select(
        callback, db_user, state, callback_data.folder_id, callback_data.wishlist_id
    )
    await callback.answer()


@router.callback_query(
    FolderCD.filter(F.action.in_({"wl_sel_tg", "wl_sel_all", "wl_sel_pg"}))
)
async def cb_folder_wl_sel_update(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    data = await state.get_data()
    same = (
        data.get("fw_wls_folder") == folder.id
        and data.get("fw_wls_wl") == callback_data.wishlist_id
    )
    stored = list(data.get("fw_wls_sel", [])) if same else []
    if callback_data.action == "wl_sel_tg":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "wl_sel_all":
        stored = [w.id for w in await get_folder_wishes(folder.id)]
    await state.update_data(
        fw_wls_folder=folder.id,
        fw_wls_wl=callback_data.wishlist_id,
        fw_wls_sel=stored,
    )
    await render_folder_wl_select(
        callback,
        db_user,
        state,
        folder.id,
        callback_data.wishlist_id,
        page=callback_data.page,
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "wl_sel_ok"))
async def cb_folder_wl_sel_ok(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    data = await state.get_data()
    same = data.get("fw_wls_folder") == folder.id and data.get("fw_wls_wl") == wl.id
    stored = list(data.get("fw_wls_sel", [])) if same else []
    if not stored:
        await callback.answer(ft.FOLDER_NOTHING_SELECTED, show_alert=True)
        return
    added = 0
    for wid in stored:
        wish = await get_wish_by_id(wid)
        if (
            wish is not None
            and wish.owner_id == db_user.id
            and await add_wish_to_wishlist(wl.id, wish.id)
        ):
            added += 1
    await state.update_data(fw_wls_sel=[])
    await callback.answer(
        texts.WISHLIST_PICK_ADDED.format(title=wl.title, count=added),
        show_alert=True,
    )
    await render_wishlist_view(callback, db_user, state, wl.id)


@router.callback_query(FolderCD.filter(F.action == "settings"))
async def cb_folder_settings(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_folder_settings(callback, db_user, state, callback_data.folder_id)
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "edit"))
async def cb_folder_edit(
    callback: CallbackQuery, callback_data: FolderCD, db_user: User
) -> None:
    await render_folder_edit(
        callback, db_user, callback_data.folder_id, callback_data.page
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "unlink"))
async def cb_folder_unlink(
    callback: CallbackQuery, callback_data: FolderCD, db_user: User
) -> None:
    await remove_wish_from_folder(
        callback_data.folder_id, db_user.id, callback_data.wish_id
    )
    await render_folder_edit(
        callback, db_user, callback_data.folder_id, callback_data.page
    )
    await callback.answer(ft.FOLDER_WISH_REMOVED)


@router.callback_query(FolderCD.filter(F.action == "rename"))
async def cb_folder_rename(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    await state.set_state(FolderState.waiting_new_title)
    await state.update_data(fw_folder_id=folder.id)
    await smart_edit_or_send(
        callback,
        ft.FOLDER_ASK_NEW_TITLE.format(title=html.escape(folder.title)),
        reply_markup=kb_cancel("settings", folder.id),
    )
    await callback.answer()


@router.message(FolderState.waiting_new_title, F.text)
async def process_folder_new_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    title = (message.text or "").strip()
    data = await state.get_data()
    folder_id: int = data.get("fw_folder_id", 0)
    if not title or len(title) > 100:
        await message.answer(
            ft.FOLDER_TITLE_INVALID, reply_markup=kb_cancel("settings", folder_id)
        )
        return
    folder = await rename_folder(folder_id, db_user.id, title)
    await state.clear()
    if folder is None:
        await message.answer(texts.NOT_FOUND_TEXT)
        return
    await message.answer(ft.FOLDER_RENAMED.format(title=html.escape(folder.title)))
    await render_folder_settings(message, db_user, state, folder.id)


@router.callback_query(FolderCD.filter(F.action == "delete_ask"))
async def cb_folder_delete_ask(
    callback: CallbackQuery, callback_data: FolderCD, db_user: User
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    await smart_edit_or_send(
        callback,
        ft.FOLDER_DELETE_WARNING.format(title=html.escape(folder.title)),
        reply_markup=kb_delete_confirm(folder.id),
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "delete_yes"))
async def cb_folder_delete_yes(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await delete_folder(callback_data.folder_id, db_user.id)
    if folder is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await callback.answer(
        ft.FOLDER_DELETED.format(title=folder.title), show_alert=True
    )
    await render_folders_list(callback, db_user, state, page=1)


@router.callback_query(FolderCD.filter(F.action == "new_empty"))
async def cb_folder_new_empty(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_data({"fw_ids": [], "fw_wl": 0, "fw_page": 1})
    await state.set_state(FolderState.waiting_title)
    await smart_edit_or_send(
        callback, ft.FOLDER_ASK_TITLE.format(count=0), reply_markup=kb_cancel()
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "new"))
async def cb_folder_new(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    count = len(data.get("fw_ids", []))
    await state.set_state(FolderState.waiting_title)
    await smart_edit_or_send(
        callback, ft.FOLDER_ASK_TITLE.format(count=count), reply_markup=kb_cancel()
    )
    await callback.answer()


@router.message(FolderState.waiting_title, F.text)
async def process_folder_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 100:
        await message.answer(ft.FOLDER_TITLE_INVALID, reply_markup=kb_cancel())
        return
    data = await state.get_data()
    ids: list[int] = list(data.get("fw_ids", []))
    folder = await create_folder(db_user.id, title)
    added = await add_wishes_to_folder(folder.id, db_user.id, ids) if ids else 0
    await state.clear()
    await message.answer(
        ft.FOLDER_CREATED.format(title=html.escape(folder.title), count=added)
    )
    await render_folder_view(message, db_user, state, folder.id)


@router.callback_query(FolderCD.filter(F.action == "choose"))
async def cb_folder_choose(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_choose_folder(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "put"))
async def cb_folder_put(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    data = await state.get_data()
    ids: list[int] = list(data.get("fw_ids", []))
    if not ids:
        await state.clear()
        await callback.answer(ft.FOLDER_NOTHING_SELECTED, show_alert=True)
        await render_wishes_list(callback, db_user, state, page=1)
        return
    added = await add_wishes_to_folder(folder.id, db_user.id, ids)
    await state.clear()
    await callback.answer(
        ft.FOLDER_ADDED_ALERT.format(title=folder.title, count=added),
        show_alert=True,
    )
    await render_folder_view(callback, db_user, state, folder.id)


@router.callback_query(FolderCD.filter(F.action == "cancel_flow"))
async def cb_cancel_flow(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    wishlist_id: int = data.get("fw_wl", 0)
    page: int = data.get("fw_page", 1)
    await state.clear()
    if wishlist_id:
        await render_wishlist_view(callback, db_user, state, wishlist_id)
    else:
        await render_wishes_list(callback, db_user, state, page=page)
    await callback.answer()


@router.message(FolderState.waiting_fields, F.text)
async def process_bulk_fields(
    message: Message, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    ids: list[int] = list(data.get("fw_ids", []))
    page: int = data.get("fw_page", 1)
    fields = parse_quick_fields((message.html_text or "").strip())
    if not fields:
        await message.answer(
            ft.BULK_FIELDS_INVALID,
            reply_markup=kb_back_main(
                texts.BTN_BACK, MenuCD(action="wishes", page=page).pack()
            ),
        )
        return
    updated = await add_fields_to_wishes(db_user.id, ids, fields)
    await state.clear()
    await message.answer(
        ft.BULK_FIELDS_DONE.format(fields=len(fields), wishes=updated)
    )
    await render_wishes_list(message, db_user, state, page=page)


@router.callback_query(FolderCD.filter(F.action == "add_open"))
async def cb_add_open(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.set_state(None)
    await state.set_data({})
    await render_add_pick(callback, db_user, state, callback_data.folder_id)
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action.in_({"add_page", "add_toggle", "add_all"})))
async def cb_add_update(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder_id = callback_data.folder_id
    data = await state.get_data()
    stored = list(data.get("fw_add_sel", [])) if data.get("fw_add_folder") == folder_id else []
    if callback_data.action == "add_toggle":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "add_all":
        folder = await get_folder_by_id(folder_id)
        if folder is not None and folder.owner_id == db_user.id:
            stored = [w.id for w in await _available_for_folder(db_user.id, folder.id)]
    await state.update_data(fw_add_folder=folder_id, fw_add_sel=stored)
    await render_add_pick(
        callback, db_user, state, folder_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "add_confirm"))
async def cb_add_confirm(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    data = await state.get_data()
    stored = data.get("fw_add_sel", []) if data.get("fw_add_folder") == folder.id else []
    if not stored:
        await callback.answer(ft.FOLDER_NOTHING_SELECTED, show_alert=True)
        return
    added = await add_wishes_to_folder(folder.id, db_user.id, list(stored))
    await state.clear()
    await callback.answer(
        ft.FOLDER_ADDED_ALERT.format(title=folder.title, count=added),
        show_alert=True,
    )
    await render_folder_view(callback, db_user, state, folder.id)


@router.callback_query(FolderCD.filter(F.action == "add_new"))
async def cb_add_new(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    await state.set_state(FolderState.waiting_new_wish)
    await state.update_data(fw_add_folder=folder.id)
    await smart_edit_or_send(
        callback,
        texts.WISH_ASK_TITLE,
        reply_markup=kb_back_main(
            texts.BTN_BACK, FolderCD(action="add_open", folder_id=folder.id).pack()
        ),
    )
    await callback.answer()


@router.message(FolderState.waiting_new_wish, F.text)
async def process_new_wish_for_folder(
    message: Message, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    folder_id: int = data.get("fw_add_folder", 0)
    back = kb_back_main(
        texts.BTN_BACK, FolderCD(action="add_open", folder_id=folder_id).pack()
    )
    raw_html = (message.html_text or "").strip()
    if not raw_html:
        await message.answer(texts.WISH_TITLE_TOO_LONG, reply_markup=back)
        return
    parsed = parse_quick_wishes(raw_html) if "\n" in raw_html else None
    if parsed:
        created = await create_wishes_bulk(owner_id=db_user.id, items=parsed)
        wish_ids = [wish.id for wish in created]
    else:
        title = (message.text or "").strip()
        if not title or len(title) > 150:
            await message.answer(texts.WISH_TITLE_TOO_LONG, reply_markup=back)
            return
        wish = await create_wish(owner_id=db_user.id, title=title)
        wish_ids = [wish.id]
    added = await add_wishes_to_folder(folder_id, db_user.id, wish_ids)
    await state.clear()
    await message.answer(ft.WISHES_ADDED_MESSAGE.format(count=added))
    await render_folder_view(message, db_user, state, folder_id)


@router.callback_query(FolderCD.filter(F.action == "add_to_wl"))
async def cb_add_to_wishlist(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    wish = await get_wish_by_id(callback_data.wish_id)
    if (
        wl is None
        or wl.owner_id != db_user.id
        or wish is None
        or wish.owner_id != db_user.id
    ):
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    added = await add_wish_to_wishlist(wl.id, wish.id)
    text = (
        texts.WISH_ADDED_TO_WISHLIST.format(wish_title=wish.title, wl_title=wl.title)
        if added
        else ft.WISH_ALREADY_IN_WISHLIST
    )
    await callback.answer(text, show_alert=True)
    await render_wishlist_view(callback, db_user, state, wl.id)


@router.callback_query(FolderCD.filter(F.action == "pick_folder"))
async def cb_pick_folder(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    folder = await _folder_or_alert(callback, db_user, callback_data.folder_id)
    if folder is None:
        return
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    folder_wishes = await get_folder_wishes(folder.id)
    available = {w.id for w in await get_wishes_not_in_wishlist(db_user.id, wl.id)}
    data = await state.get_data()
    selected: list[int] = list(data.get("pick_selected", []))
    picked = 0
    for wish in folder_wishes:
        if wish.id in available and wish.id not in selected:
            selected.append(wish.id)
            picked += 1
    await state.update_data(pick_wishlist_id=wl.id, pick_selected=selected)
    await state.set_state(MenuState.wishlist_pick_existing)
    await render_pick_existing_wishes(callback, db_user, state, wl.id, page=1)
    await callback.answer(ft.FOLDER_PICKED_ALERT.format(count=picked))


@router.callback_query(FolderCD.filter(F.action == "wl_group"))
async def cb_scope_open(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.set_state(None)
    await state.set_data({})
    await render_scope_pick(callback, db_user, state, callback_data.wishlist_id)
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action.in_({"wl_page", "wl_toggle", "wl_all"})))
async def cb_scope_update(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wishlist_id = callback_data.wishlist_id
    data = await state.get_data()
    stored = list(data.get("fw_scope_sel", [])) if data.get("fw_scope_wl") == wishlist_id else []
    if callback_data.action == "wl_toggle":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "wl_all":
        wl = await get_wishlist_by_id(wishlist_id)
        if wl is not None and wl.owner_id == db_user.id:
            all_ids = [w.id for w in await get_wishlist_wishes(wl.id)]
            stored = [] if set(all_ids) <= set(stored) else all_ids
    await state.update_data(fw_scope_wl=wishlist_id, fw_scope_sel=stored)
    await render_scope_pick(
        callback, db_user, state, wishlist_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "wl_next"))
async def cb_scope_next(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    data = await state.get_data()
    stored = data.get("fw_scope_sel", []) if data.get("fw_scope_wl") == wl.id else []
    valid = {w.id for w in await get_wishlist_wishes(wl.id)}
    selected = [wish_id for wish_id in stored if wish_id in valid]
    if not selected:
        await callback.answer(ft.FOLDER_NOTHING_SELECTED, show_alert=True)
        return
    await start_group_flow(
        callback, db_user, state, selected, back_wishlist_id=wl.id
    )
    await callback.answer()


@router.callback_query(FolderCD.filter(F.action == "cancel_scope"))
async def cb_scope_cancel(
    callback: CallbackQuery,
    callback_data: FolderCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.clear()
    await render_wishlist_view(callback, db_user, state, callback_data.wishlist_id)
    await callback.answer()
