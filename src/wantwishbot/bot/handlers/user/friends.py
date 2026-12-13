from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.handlers.user.shared import render_shared_wishlist
from wantwishbot.bot.keyboards.builders import kb_back_to_friends
from wantwishbot.bot.keyboards.callbacks import FriendCD, MenuCD
from wantwishbot.bot.keyboards.friends import kb_relation_wishlists, kb_relations_list
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import smart_edit_or_send
from wantwishbot.config import ITEMS_PER_PAGE
from wantwishbot.db.models import User
from wantwishbot.db.repositories.relations import (
    follow_user,
    get_relation_status,
    get_relations_summary,
    get_shared_wishlists_of_friend,
    unfollow_user,
)
from wantwishbot.db.repositories.users import get_user_by_id
from wantwishbot.services.parsers import paginate

router = Router(name="user_friends")

_STATUS_LABELS: dict[str, str] = {
    "friends": "Взаимные друзья",
    "following": "Вы подписаны",
    "follower": "Подписан(а) на вас",
    "none": "Нет связи",
}


async def render_friends_list(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
    tab: str = "friends",
) -> None:
    await state.set_state(MenuState.friends)
    summary = await get_relations_summary(db_user.id)

    if tab == "following":
        users = summary.following
        header = (
            f"👀 <b>Ваши подписки ({len(users)})</b>\n\n"
            "Вы следите за их вишлистами, но они ещё не подписались в ответ. "
            "Как только подпишутся — вы автоматически станете друзьями и откроются публичные вишлисты!"
            if users
            else "👀 <b>Ваши подписки</b>\n\n"
            "Здесь появятся люди, на которых вы подписались со страницы их вишлиста, "
            "но они ещё не ответили взаимностью."
        )
    elif tab == "followers":
        users = summary.followers
        header = (
            f"✨ <b>Ваши подписчики ({len(users)})</b>\n\n"
            "Эти люди уже подписались на вас! Откройте профиль и нажмите "
            "«Подписаться в ответ», чтобы стать взаимными друзьями."
            if users
            else "✨ <b>Ваши подписчики</b>\n\n"
            "Пока никто не подписался на вас в одностороннем порядке. "
            "Поделитесь ссылкой на свой вишлист или отправьте инвайт другу!"
        )
    else:
        tab = "friends"
        users = summary.friends
        header = (
            texts.FRIENDS_HEADER.format(total=len(users))
            if users
            else texts.FRIENDS_EMPTY
        )

    page_items, safe_page, total_pages = paginate(users, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    kb = kb_relations_list(
        items=page_items,
        tab=tab,
        friends_count=len(summary.friends),
        following_count=len(summary.following),
        followers_count=len(summary.followers),
        page=safe_page,
        total_pages=total_pages,
        offset=offset,
    )
    await smart_edit_or_send(target, header, reply_markup=kb)


async def render_add_friend_info(
    target: Message | CallbackQuery,
    db_user: User,
    bot: Bot,
) -> None:
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=fr_{db_user.friend_code}"
    text = texts.ADD_FRIEND_TEXT.format(link=link)
    await smart_edit_or_send(
        target, text, reply_markup=kb_back_to_friends(share_link=link)
    )


async def render_friend_wishlists(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    friend_id: int,
    page: int = 1,
    tab: str = "friends",
) -> None:
    friend = await get_user_by_id(friend_id)
    if friend is None:
        await smart_edit_or_send(target, texts.NOT_FOUND_TEXT)
        return
    await state.set_state(MenuState.friend_wishlists)
    status = await get_relation_status(db_user.id, friend.id)
    wishlists = await get_shared_wishlists_of_friend(db_user.id, friend.id)
    page_items, safe_page, total_pages = paginate(wishlists, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    name = html.escape(friend.display_label)
    status_label = _STATUS_LABELS[status]
    if wishlists:
        text = (
            f"{texts.FRIEND_WISHLISTS_HEADER.format(name=name)}\n"
            f"Статус: <i>{status_label}</i>"
        )
    else:
        text = (
            f"{texts.FRIEND_WISHLISTS_EMPTY.format(name=name)}\n"
            f"Статус: <i>{status_label}</i>"
        )
    kb = kb_relation_wishlists(
        friend_id=friend.id,
        status=status,
        tab=tab,
        wishlists=page_items,
        page=safe_page,
        total_pages=total_pages,
        offset=offset,
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


@router.message(Command("friends"))
async def cmd_friends(message: Message, db_user: User, state: FSMContext) -> None:
    await render_friends_list(message, db_user, state, page=1, tab="friends")


@router.message(Command("addfriend"))
async def cmd_add_friend(message: Message, db_user: User, bot: Bot) -> None:
    await render_add_friend_info(message, db_user, bot)


@router.callback_query(MenuCD.filter(F.action == "friends"))
async def cb_friends(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_friends_list(
        callback, db_user, state, page=callback_data.page, tab="friends"
    )
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "tab"))
async def cb_friends_tab(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_friends_list(
        callback, db_user, state, page=callback_data.page, tab=callback_data.tab
    )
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
        callback,
        db_user,
        state,
        callback_data.friend_id,
        page=callback_data.page,
        tab=callback_data.tab,
    )
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "follow_back"))
async def cb_friend_follow_back(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    target = await get_user_by_id(callback_data.friend_id)
    if target is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    new_status = await follow_user(db_user.id, target.id)
    if new_status == "friends":
        await callback.answer(
            f"Вы и {target.display_label} теперь взаимные друзья!", show_alert=True
        )
        next_tab = "friends"
    else:
        await callback.answer(
            f"Вы подписались на {target.display_label}.", show_alert=True
        )
        next_tab = "following"
    await render_friend_wishlists(
        callback, db_user, state, target.id, page=1, tab=next_tab
    )


@router.callback_query(FriendCD.filter(F.action == "remove"))
async def cb_friend_remove(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await unfollow_user(db_user.id, callback_data.friend_id)
    await callback.answer(texts.FRIEND_REMOVED, show_alert=True)
    await render_friends_list(
        callback, db_user, state, page=1, tab=callback_data.tab
    )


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
    new_status = await follow_user(db_user.id, owner.id)
    if new_status == "friends":
        alert = f"Вы и {owner.display_label} теперь взаимные друзья!"
    else:
        alert = f"Вы подписались на {owner.display_label}."
    await callback.answer(alert, show_alert=True)
    if callback_data.wishlist_id:
        await render_shared_wishlist(
            callback, db_user, state, callback_data.wishlist_id, page=1
        )
