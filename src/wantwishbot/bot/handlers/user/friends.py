from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.handlers.user.shared import render_shared_wishlist
from wantwishbot.bot.keyboards.builders import kb_back_to_friends, kb_cancel
from wantwishbot.bot.keyboards.callbacks import FriendCD, MenuCD
from wantwishbot.bot.keyboards.friends import (
    kb_relation_settings,
    kb_relation_wishlists,
    kb_relations_list,
)
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.user_states import EditContactState, MenuState
from wantwishbot.bot.utils.helpers import smart_edit_or_send
from wantwishbot.config import ITEMS_PER_PAGE
from wantwishbot.db.models import User
from wantwishbot.db.repositories.nicknames import (
    delete_contact_nickname,
    format_contact_label,
    get_contact_nickname,
    get_contact_nicknames_map,
    set_contact_nickname,
)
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
    nicknames = await get_contact_nicknames_map(
        db_user.id, [u.id for u in page_items]
    )
    kb = kb_relations_list(
        items=page_items,
        tab=tab,
        friends_count=len(summary.friends),
        following_count=len(summary.following),
        followers_count=len(summary.followers),
        page=safe_page,
        total_pages=total_pages,
        offset=offset,
        nicknames=nicknames,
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
    nickname = await get_contact_nickname(db_user.id, friend.id)
    wishlists = await get_shared_wishlists_of_friend(db_user.id, friend.id)
    page_items, safe_page, total_pages = paginate(wishlists, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    name = html.escape(format_contact_label(friend, nickname))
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


async def render_friend_settings(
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
    await state.set_state(MenuState.friend_settings)
    status = await get_relation_status(db_user.id, friend.id)
    nickname = await get_contact_nickname(db_user.id, friend.id)
    full_name = html.escape(friend.full_name)
    username_line = (
        f"@{html.escape(friend.username)}" if friend.username else "не указан"
    )
    nick_line = html.escape(nickname) if nickname else "не задан"
    status_label = _STATUS_LABELS[status]

    text = (
        "⚙️ <b>Настройки контакта</b>\n\n"
        f"<b>Имя в Telegram:</b> {full_name}\n"
        f"<b>Username:</b> {username_line}\n"
        f"<b>Ваш ник:</b> {nick_line}\n"
        f"<b>Статус:</b> <i>{status_label}</i>\n\n"
        "Ник виден только вам — рядом с ним всегда останутся имя и username, чтобы не запутаться."
    )
    kb = kb_relation_settings(
        friend_id=friend.id,
        status=status,
        tab=tab,
        has_nickname=bool(nickname),
        page=page,
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


@router.message(Command("friends"))
async def cmd_friends(message: Message, db_user: User, state: FSMContext) -> None:
    await render_friends_list(message, db_user, state, page=1, tab="friends")


@router.message(Command("following"))
async def cmd_following(message: Message, db_user: User, state: FSMContext) -> None:
    await render_friends_list(message, db_user, state, page=1, tab="following")


@router.message(Command("followers"))
async def cmd_followers(message: Message, db_user: User, state: FSMContext) -> None:
    await render_friends_list(message, db_user, state, page=1, tab="followers")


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


@router.callback_query(FriendCD.filter(F.action == "settings"))
async def cb_friend_settings(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await render_friend_settings(
        callback,
        db_user,
        state,
        callback_data.friend_id,
        page=callback_data.page,
        tab=callback_data.tab,
    )
    await callback.answer()


@router.callback_query(FriendCD.filter(F.action == "set_nick"))
async def cb_friend_set_nick(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    friend = await get_user_by_id(callback_data.friend_id)
    if friend is None:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    await state.update_data(
        edit_contact_id=friend.id,
        edit_contact_tab=callback_data.tab,
        edit_contact_page=callback_data.page,
    )
    await state.set_state(EditContactState.waiting_nickname)
    await smart_edit_or_send(
        callback,
        f"Введите ник для <b>{html.escape(friend.display_label)}</b> (до 64 символов):",
        reply_markup=kb_cancel(),
    )
    await callback.answer()


@router.message(EditContactState.waiting_nickname, F.text)
async def process_contact_nickname(
    message: Message, db_user: User, state: FSMContext
) -> None:
    nick = (message.text or "").strip()
    if not nick or len(nick) > 64:
        await message.answer(
            "Ник должен быть от 1 до 64 символов. Попробуйте ещё раз:",
            reply_markup=kb_cancel(),
        )
        return
    data = await state.get_data()
    friend_id: int = data["edit_contact_id"]
    tab: str = data.get("edit_contact_tab", "friends")
    page: int = data.get("edit_contact_page", 1)
    await set_contact_nickname(db_user.id, friend_id, nick)
    await state.clear()
    await message.answer(f"Ник сохранён: <b>{html.escape(nick)}</b>")
    await render_friend_settings(
        message, db_user, state, friend_id, page=page, tab=tab
    )


@router.callback_query(FriendCD.filter(F.action == "clear_nick"))
async def cb_friend_clear_nick(
    callback: CallbackQuery,
    callback_data: FriendCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await delete_contact_nickname(db_user.id, callback_data.friend_id)
    await callback.answer("Ник удалён.", show_alert=True)
    await render_friend_settings(
        callback,
        db_user,
        state,
        callback_data.friend_id,
        page=callback_data.page,
        tab=callback_data.tab,
    )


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
