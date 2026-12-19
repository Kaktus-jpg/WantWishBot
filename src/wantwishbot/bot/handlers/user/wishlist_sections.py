from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    get_wishlist_by_id,
    get_wishlist_wishes,
)
from wantwishbot.bot.handlers.user.wishlists import render_wishlist_view
from wantwishbot.bot.keyboards.builders import kb_main_menu
from wantwishbot.bot.keyboards.wish_folders import kb_back_main
from wantwishbot.bot.keyboards.wishlist_sections import (
    SecCD,
    kb_section_choose,
    kb_section_pick,
    kb_section_select,
    kb_section_settings,
    kb_section_shared,
    kb_section_unlink,
    kb_section_view,
)
from wantwishbot.bot.misc import section_texts as st
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send
from wantwishbot.db.repositories.wishlist_access import (
    is_user_restricted_from_wishlist,
)
from wantwishbot.db.repositories.wishlist_sections import (
    add_wishes_to_section,
    create_section,
    delete_section,
    get_section_by_id,
    get_section_wishes,
    get_sections_with_wishes,
    remove_wish_from_section,
    rename_section,
)

router = Router(name="user_wishlist_sections")


class SectionState(StatesGroup):
    waiting_title = State()
    waiting_new_title = State()


async def _owned_wishlist(callback: CallbackQuery, db_user: User, wishlist_id: int):
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return None
    return wl


async def _owned_section(callback: CallbackQuery, db_user: User, section_id: int):
    section = await get_section_by_id(section_id)
    if section is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return None
    wl = await get_wishlist_by_id(section.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return None
    return section


async def render_section_pick(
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
    stored = list(data.get("ws_sel", [])) if data.get("ws_wl") == wl.id else []
    valid = {w.id for w in wishes}
    selected = [wish_id for wish_id in stored if wish_id in valid]
    await state.update_data(ws_wl=wl.id, ws_sel=selected)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(wl.title)
    if wishes:
        text = st.PICK_HEADER.format(
            title=title, selected=len(selected), total=len(wishes)
        )
    else:
        text = st.PICK_EMPTY.format(title=title)
    markup = kb_section_pick(
        wl.id, items, set(selected), len(wishes), safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_section_choose(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    data = await state.get_data()
    count = len(data.get("ws_sel", [])) if data.get("ws_wl") == wl.id else 0
    sections = await get_sections_with_wishes(wl.id)
    await smart_edit_or_send(
        target,
        st.CHOOSE_TEXT.format(count=count),
        reply_markup=kb_section_choose(wl.id, sections),
    )


async def render_section_view(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    section_id: int,
    page: int = 1,
) -> None:
    section = await get_section_by_id(section_id)
    wl = await get_wishlist_by_id(section.wishlist_id) if section else None
    if section is None or wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_view)
    wishes = await get_section_wishes(section.id)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(section.title)
    if wishes:
        text = st.VIEW_HEADER.format(title=title, count=len(wishes))
    else:
        text = st.VIEW_EMPTY.format(title=title)
    markup = kb_section_view(wl.id, section, items, safe_page, total_pages, offset)
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_section_settings(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    section_id: int,
) -> None:
    section = await get_section_by_id(section_id)
    wl = await get_wishlist_by_id(section.wishlist_id) if section else None
    if section is None or wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.wishlist_view)
    wishes = await get_section_wishes(section.id)
    text = st.SETTINGS_HEADER.format(
        title=html.escape(section.title), count=len(wishes)
    )
    await smart_edit_or_send(
        target,
        text,
        reply_markup=kb_section_settings(wl.id, section.id, len(wishes)),
    )


async def render_section_select(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    section_id: int,
    page: int = 1,
) -> None:
    section = await get_section_by_id(section_id)
    wl = await get_wishlist_by_id(section.wishlist_id) if section else None
    if section is None or wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    wishes = await get_section_wishes(section.id)
    data = await state.get_data()
    stored = data.get("ws_rm_sel", []) if data.get("ws_rm_sec") == section.id else []
    valid = {w.id for w in wishes}
    selected = [wid for wid in stored if wid in valid]
    await state.update_data(ws_rm_sec=section.id, ws_rm_sel=selected)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = st.SELECT_HEADER.format(
        title=html.escape(section.title),
        selected=len(selected),
        total=len(wishes),
    )
    markup = kb_section_select(
        wl.id,
        section.id,
        items,
        set(selected),
        len(wishes),
        safe_page,
        total_pages,
        offset,
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


async def render_section_edit(
    target: Message | CallbackQuery,
    db_user: User,
    section_id: int,
    page: int = 1,
) -> None:
    section = await get_section_by_id(section_id)
    wl = await get_wishlist_by_id(section.wishlist_id) if section else None
    if section is None or wl is None or wl.owner_id != db_user.id:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    wishes = await get_section_wishes(section.id)
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    markup = kb_section_unlink(wl.id, section, items, safe_page, total_pages, offset)
    await smart_edit_or_send(
        target,
        st.UNLINK_HEADER.format(title=html.escape(section.title)),
        reply_markup=markup,
    )


async def render_shared_section(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    section_id: int,
    page: int = 1,
    from_friend_id: int = 0,
) -> None:
    section = await get_section_by_id(section_id)
    wl = await get_wishlist_by_id(section.wishlist_id) if section else None
    if section is None or wl is None:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    if wl.owner_id != db_user.id and await is_user_restricted_from_wishlist(
        wl.id, db_user.id
    ):
        await smart_edit_or_send(
            target, texts.WISHLIST_ACCESS_DENIED, reply_markup=kb_main_menu()
        )
        return
    await state.set_state(MenuState.shared_wishlist_view)
    wishes = [w for w in await get_section_wishes(section.id) if not w.is_fulfilled]
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    title = html.escape(section.title)
    wl_title = html.escape(wl.title)
    if wishes:
        text = st.SHARED_HEADER.format(
            title=title, wl_title=wl_title, count=len(wishes)
        )
    else:
        text = st.SHARED_EMPTY.format(title=title, wl_title=wl_title)
    markup = kb_section_shared(
        wl.id, section, items, from_friend_id, safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, text, reply_markup=markup)


@router.callback_query(SecCD.filter(F.action == "grp"))
async def cb_section_group(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.set_state(None)
    await state.set_data({})
    await render_section_pick(callback, db_user, state, callback_data.wishlist_id)
    await callback.answer()


@router.callback_query(SecCD.filter(F.action.in_({"tg", "all", "pg"})))
async def cb_section_pick_update(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await _owned_wishlist(callback, db_user, callback_data.wishlist_id)
    if wl is None:
        return
    data = await state.get_data()
    stored = list(data.get("ws_sel", [])) if data.get("ws_wl") == wl.id else []
    if callback_data.action == "tg":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "all":
        stored = [w.id for w in await get_wishlist_wishes(wl.id)]
    await state.set_state(None)
    await state.update_data(ws_wl=wl.id, ws_sel=stored)
    await render_section_pick(
        callback, db_user, state, wl.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "next"))
async def cb_section_next(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await _owned_wishlist(callback, db_user, callback_data.wishlist_id)
    if wl is None:
        return
    data = await state.get_data()
    stored = data.get("ws_sel", []) if data.get("ws_wl") == wl.id else []
    if not stored:
        await callback.answer(st.NOTHING_SELECTED, show_alert=True)
        return
    await state.set_state(None)
    await render_section_choose(callback, db_user, state, wl.id)
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "put"))
async def cb_section_put(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    section = await _owned_section(callback, db_user, callback_data.section_id)
    if section is None:
        return
    data = await state.get_data()
    stored = (
        list(data.get("ws_sel", [])) if data.get("ws_wl") == section.wishlist_id else []
    )
    if not stored:
        await callback.answer(st.NOTHING_SELECTED, show_alert=True)
        return
    added = await add_wishes_to_section(section.id, db_user.id, stored)
    await state.clear()
    await callback.answer(
        st.ADDED_ALERT.format(title=section.title, count=added), show_alert=True
    )
    await render_wishlist_view(callback, db_user, state, section.wishlist_id)


@router.callback_query(SecCD.filter(F.action == "new"))
async def cb_section_new(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wl = await _owned_wishlist(callback, db_user, callback_data.wishlist_id)
    if wl is None:
        return
    await state.set_state(SectionState.waiting_title)
    await state.update_data(ws_wl=wl.id)
    await smart_edit_or_send(
        callback,
        st.ASK_TITLE,
        reply_markup=kb_back_main(
            texts.BTN_BACK, SecCD(action="next", wishlist_id=wl.id).pack()
        ),
    )
    await callback.answer()


@router.message(SectionState.waiting_title, F.text)
async def process_section_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    wishlist_id: int = data.get("ws_wl", 0)
    stored: list[int] = list(data.get("ws_sel", []))
    title = (message.text or "").strip()
    back = kb_back_main(
        texts.BTN_BACK, SecCD(action="next", wishlist_id=wishlist_id).pack()
    )
    if not title or len(title) > 100:
        await message.answer(st.TITLE_INVALID, reply_markup=back)
        return
    section = await create_section(wishlist_id, db_user.id, title)
    if section is None:
        await state.clear()
        await message.answer(texts.NOT_FOUND_TEXT)
        return
    added = await add_wishes_to_section(section.id, db_user.id, stored)
    await state.clear()
    await message.answer(
        st.CREATED.format(title=html.escape(section.title), count=added)
    )
    await render_wishlist_view(message, db_user, state, wishlist_id)


@router.callback_query(SecCD.filter(F.action == "open"))
async def cb_section_open(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_section_view(
        callback, db_user, state, callback_data.section_id, callback_data.page
    )
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "settings"))
async def cb_section_settings(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_section_settings(callback, db_user, state, callback_data.section_id)
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "sel_open"))
async def cb_section_sel_open(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.update_data(ws_rm_sec=callback_data.section_id, ws_rm_sel=[])
    await render_section_select(callback, db_user, state, callback_data.section_id)
    await callback.answer()


@router.callback_query(SecCD.filter(F.action.in_({"sel_tg", "sel_all", "sel_pg"})))
async def cb_section_sel_update(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    section = await _owned_section(callback, db_user, callback_data.section_id)
    if section is None:
        return
    data = await state.get_data()
    stored = list(data.get("ws_rm_sel", [])) if data.get("ws_rm_sec") == section.id else []
    if callback_data.action == "sel_tg":
        if callback_data.wish_id in stored:
            stored.remove(callback_data.wish_id)
        else:
            stored.append(callback_data.wish_id)
    elif callback_data.action == "sel_all":
        stored = [w.id for w in await get_section_wishes(section.id)]
    await state.update_data(ws_rm_sec=section.id, ws_rm_sel=stored)
    await render_section_select(
        callback, db_user, state, section.id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "sel_rm"))
async def cb_section_sel_remove(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    section = await _owned_section(callback, db_user, callback_data.section_id)
    if section is None:
        return
    data = await state.get_data()
    stored = list(data.get("ws_rm_sel", [])) if data.get("ws_rm_sec") == section.id else []
    if not stored:
        await callback.answer(st.NOTHING_SELECTED, show_alert=True)
        return
    removed = 0
    for wid in stored:
        if await remove_wish_from_section(section.id, db_user.id, wid):
            removed += 1
    await state.update_data(ws_rm_sel=[])
    await callback.answer(
        st.WISHES_UNLINKED.format(count=removed), show_alert=True
    )
    await render_section_view(callback, db_user, state, section.id)


@router.callback_query(SecCD.filter(F.action == "ren"))
async def cb_section_rename(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    section = await _owned_section(callback, db_user, callback_data.section_id)
    if section is None:
        return
    await state.set_state(SectionState.waiting_new_title)
    await state.update_data(ws_sec=section.id)
    await smart_edit_or_send(
        callback,
        st.ASK_NEW_TITLE.format(title=html.escape(section.title)),
        reply_markup=kb_back_main(
            texts.BTN_BACK,
            SecCD(
                action="settings",
                wishlist_id=section.wishlist_id,
                section_id=section.id,
            ).pack(),
        ),
    )
    await callback.answer()


@router.message(SectionState.waiting_new_title, F.text)
async def process_section_new_title(
    message: Message, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    section_id: int = data.get("ws_sec", 0)
    title = (message.text or "").strip()
    if not title or len(title) > 100:
        section = await get_section_by_id(section_id)
        wishlist_id = section.wishlist_id if section else 0
        await message.answer(
            st.TITLE_INVALID,
            reply_markup=kb_back_main(
                texts.BTN_BACK,
                SecCD(
                    action="settings",
                    wishlist_id=wishlist_id,
                    section_id=section_id,
                ).pack(),
            ),
        )
        return
    section = await rename_section(section_id, db_user.id, title)
    await state.clear()
    if section is None:
        await message.answer(texts.NOT_FOUND_TEXT)
        return
    await message.answer(st.RENAMED.format(title=html.escape(section.title)))
    await render_section_settings(message, db_user, state, section.id)


@router.callback_query(SecCD.filter(F.action == "edit"))
async def cb_section_edit(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
) -> None:
    await render_section_edit(
        callback, db_user, callback_data.section_id, callback_data.page
    )
    await callback.answer()


@router.callback_query(SecCD.filter(F.action == "unlink"))
async def cb_section_unlink(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
) -> None:
    await remove_wish_from_section(
        callback_data.section_id, db_user.id, callback_data.wish_id
    )
    await render_section_edit(
        callback, db_user, callback_data.section_id, callback_data.page
    )
    await callback.answer(st.WISH_UNLINKED)


@router.callback_query(SecCD.filter(F.action == "del"))
async def cb_section_delete(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    section = await delete_section(callback_data.section_id, db_user.id)
    if section is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await callback.answer(
        st.DELETED_ALERT.format(title=section.title), show_alert=True
    )
    await render_wishlist_view(callback, db_user, state, section.wishlist_id)


@router.callback_query(SecCD.filter(F.action == "fopen"))
async def cb_shared_section(
    callback: CallbackQuery,
    callback_data: SecCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_shared_section(
        callback,
        db_user,
        state,
        callback_data.section_id,
        callback_data.page,
        callback_data.from_friend_id,
    )
    await callback.answer()
