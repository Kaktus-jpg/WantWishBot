from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    get_wish_by_id,
    get_wishlist_by_id,
    get_wishlist_wishes,
    is_friend,
    reserve_wish,
)
from wantwishbot.bot.keyboards.back_nav import apply_shared_wish_back
from wantwishbot.bot.keyboards.builders import (
    kb_main_menu,
    kb_shared_wish_detail,
    kb_shared_wishlist,
)
from wantwishbot.bot.keyboards.callbacks import SharedCD
from wantwishbot.bot.keyboards.section_placement import place_sections_after_wishes
from wantwishbot.bot.keyboards.wishlist_sections import add_sections_to_shared_view
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import (
    format_wish_details,
    smart_edit_or_send,
)
from wantwishbot.bot.utils.section_pages import split_page
from wantwishbot.db.repositories.wishlist_access import (
    is_user_restricted_from_wishlist,
)
from wantwishbot.db.repositories.wishlist_sections import get_sections_with_wishes

router = Router(name="user_shared")


async def render_shared_wishlist(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    page: int = 1,
    from_friend_id: int = 0,
) -> None:
    wl = await get_wishlist_by_id(wishlist_id)
    if wl is None:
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
    all_wishes = [w for w in await get_wishlist_wishes(wl.id) if not w.is_fulfilled]
    raw_sections = await get_sections_with_wishes(wl.id)
    sections = [
        (s, active)
        for s, sw in raw_sections
        if (active := [w for w in sw if not w.is_fulfilled])
    ]
    in_sections = {w.id for _, sw in sections for w in sw}
    unsectioned = [w for w in all_wishes if w.id not in in_sections]
    page_sections, page_items, safe_page, total_pages, offset = split_page(
        sections,
        unsectioned,
        page,
        ITEMS_PER_PAGE,
        wl.sections_every_page,
        wl.sections_at_end,
    )
    already_friends = await is_friend(db_user.id, wl.owner_id)
    owner_name = html.escape(wl.owner.display_label)

    if all_wishes:
        text = texts.SHARED_WISHLIST_HEADER.format(
            title=html.escape(wl.title),
            owner_name=owner_name,
            count=len(all_wishes),
        )
    else:
        text = texts.SHARED_WISHLIST_EMPTY.format(
            title=html.escape(wl.title),
            owner_name=owner_name,
        )

    kb = kb_shared_wishlist(
        wishlist_id=wl.id,
        owner_id=wl.owner_id,
        viewer_id=db_user.id,
        wishes=page_items,
        already_friends=already_friends,
        page=safe_page,
        total_pages=total_pages,
        offset=offset,
        from_friend_id=from_friend_id,
    )
    if page_sections:
        kb = add_sections_to_shared_view(kb, wl.id, page_sections, from_friend_id)
        if wl.sections_at_end:
            kb = place_sections_after_wishes(
                kb, len(page_sections), len(page_items)
            )
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_shared_wish_detail(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    wishlist_id: int,
    wish_id: int,
    page: int = 1,
    from_friend_id: int = 0,
    section_id: int = 0,
) -> None:
    if await is_user_restricted_from_wishlist(wishlist_id, db_user.id):
        await smart_edit_or_send(
            target, texts.WISHLIST_ACCESS_DENIED, reply_markup=kb_main_menu()
        )
        return
    wish = await get_wish_by_id(wish_id)
    if wish is None:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.shared_wish_view)

    if wish.reserved_by_user_id is None:
        reserve_status = texts.RESERVE_STATUS_FREE
    elif wish.reserved_by_user_id == db_user.id:
        reserve_status = texts.RESERVE_STATUS_BY_YOU
    else:
        reserve_status = texts.RESERVE_STATUS_BY_OTHER

    text = texts.SHARED_WISH_DETAIL_TEXT.format(
        title=html.escape(wish.title),
        owner_name=html.escape(wish.owner.display_label),
        reserve_status=reserve_status,
        details_block=format_wish_details(wish),
    )
    kb = kb_shared_wish_detail(
        wishlist_id=wishlist_id,
        wish=wish,
        viewer_id=db_user.id,
        page=page,
        from_friend_id=from_friend_id,
    )
    kb = apply_shared_wish_back(
        kb, wishlist_id, section_id, page, from_friend_id
    )
    await smart_edit_or_send(
        target, text, reply_markup=kb, photo_file_id=wish.photo_file_id
    )


@router.callback_query(SharedCD.filter(F.action == "view_wl"))
async def cb_shared_wl(
    callback: CallbackQuery,
    callback_data: SharedCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_shared_wishlist(
        callback,
        db_user,
        state,
        wishlist_id=callback_data.wishlist_id,
        page=callback_data.page,
        from_friend_id=callback_data.from_friend_id,
    )
    await callback.answer()


@router.callback_query(SharedCD.filter(F.action == "view_wish"))
async def cb_shared_wish(
    callback: CallbackQuery,
    callback_data: SharedCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_shared_wish_detail(
        callback,
        db_user,
        state,
        wishlist_id=callback_data.wishlist_id,
        wish_id=callback_data.wish_id,
        page=callback_data.page,
        from_friend_id=callback_data.from_friend_id,
        section_id=callback_data.section_id,
    )
    await callback.answer()


@router.callback_query(SharedCD.filter(F.action == "toggle_reserve"))
async def cb_toggle_reserve(
    callback: CallbackQuery,
    callback_data: SharedCD,
    db_user: User,
    state: FSMContext,
) -> None:
    if await is_user_restricted_from_wishlist(
        callback_data.wishlist_id, db_user.id
    ):
        await callback.answer(texts.WISHLIST_ACCESS_DENIED, show_alert=True)
        return
    wish = await get_wish_by_id(callback_data.wish_id)
    if wish is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return

    res = await reserve_wish(wish.id, db_user.id)
    if res == "own":
        await callback.answer(texts.CANNOT_RESERVE_OWN_WISH, show_alert=True)
        return
    if res == "already_reserved":
        await callback.answer(texts.WISH_ALREADY_RESERVED_ALERT, show_alert=True)
    elif res == "reserved":
        await callback.answer(
            texts.WISH_RESERVED_ALERT.format(title=wish.title), show_alert=True
        )
    elif res == "unreserved":
        await callback.answer(
            texts.WISH_UNRESERVED_ALERT.format(title=wish.title), show_alert=True
        )

    await render_shared_wish_detail(
        callback,
        db_user,
        state,
        wishlist_id=callback_data.wishlist_id,
        wish_id=wish.id,
        page=callback_data.page,
        from_friend_id=callback_data.from_friend_id,
        section_id=callback_data.section_id,
    )
