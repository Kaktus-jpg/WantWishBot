from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    add_friendship,
    get_friends,
    get_shared_wishlists_of_friend,
    get_user_by_id,
    remove_friendship,
)
from wantwishbot.bot.handlers.user.shared import render_shared_wishlist
from wantwishbot.bot.keyboards.builders import (
    kb_back_to_friends,
    kb_friend_wishlists,
    kb_friends_list,
)
from wantwishbot.bot.keyboards.callbacks import FriendCD, MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send

router = Router(name="user_friends")


async def render_friends_list(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
) -> None:
    await state.set_state(MenuState.friends)
    friends = await get_friends(db_user.id)
    page_items, safe_page, total_pages = paginate(friends, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    if friends:
        text = texts.FRIENDS_HEADER.format(total=len(friends))
    else:
        text = texts.FRIENDS_EMPTY
    kb = kb_friends_list(page_items, safe_page, total_pages, offset)
    await smart_edit_or_send(target, text, reply_markup=kb)


async def render_add_friend_info(
    target: Message | CallbackQuery,
    db_user: User,
    bot: Bot,
) -> None:
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=fr_{db_user.friend_code}"
    text = texts.ADD_FRIEND_TEXT.format(link=link)
    await smart_edit_or_send(target, text, reply_markup=kb_back_to_friends())


async def render_friend_wishlists(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    friend_id: int,
    page: int = 1,
) -> None:
    friend = await get_user_by_id(friend_id)
    if friend is None:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.friend_wishlists)
    wishlists = await get_shared_wishlists_of_friend(db_user.id, friend.id)
    page_items, safe_page, total_pages = paginate(wishlists, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    name = html.escape(friend.display_label)
    if wishlists:
        text = texts.FRIEND_WISHLISTS_HEADER.format(name=name)
    else:
        text = texts.FRIEND_WISHLISTS_EMPTY.format(name=name)
    kb = kb_friend_wishlists(friend.id, page_items, safe_page, total_pages, offset)
    await smart_edit_or_send(target, text, reply_markup=kb)


# ---- Команды ----
@router.message(Command("friends"))
async def cmd_friends(message: Message, db_user: User, state: FSMContext) -> None:
    await render_friends_list(message, db_user, state, page=1)


@router.message(Command("addfriend"))
async def cmd_add_friend(message: Message, db_user: User, bot: Bot) -> None:
    await render_add_friend_info(message, db_user, bot)


# ---- Callbacks ----
@router.callback_query(MenuCD.filter(F.action == "friends"))
async def cb_friends(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_friends_list(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "add_info"))
async def cb_add_friend_info(
    callback: CallbackQuery, db_user: User, bot: Bot
) -> None:
    await render_add_friend_info(callback, db_user, bot)
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "view"))
async def cb_friend_view(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_friend_wishlists(
        callback, db_user, state, callback_data.friend_id, page=callback_data.page
    )
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "remove"))
async def cb_friend_remove(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await remove_friendship(db_user.id, callback_data.friend_id)
    await callback.answer(texts.FRIEND_REMOVED, show_alert=True)
    await render_friends_list(callback, db_user, state, page=1)


@router.callback_query(FriendCD.filter(F.action == "add_owner"))
async def cb_add_owner_as_friend(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    owner = await get_user_by_id(callback_data.friend_id)
    if owner is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    if owner.id == db_user.id:
        await callback.answer(texts.FRIEND_CANNOT_ADD_SELF, show_alert=True)
        return
    await add_friendship(db_user.id, owner.id, mutual=False)
    await callback.answer(
        texts.FRIEND_ADDED_ALERT.format(name=owner.display_label), show_alert=True
    )
    if callback_data.wishlist_id:
        await render_shared_wishlist(
            callback, db_user, state, callback_data.wishlist_id, page=1
        )
