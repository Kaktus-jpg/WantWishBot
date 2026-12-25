from __future__ import annotations

import html

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    add_friendship,
    get_user_by_friend_code,
    get_wishlist_by_token,
    record_shared_access,
)
from wantwishbot.bot.handlers.user.shared import render_shared_wishlist
from wantwishbot.bot.handlers.user.wishlists import (
    render_wishlist_view,
    render_wishlists_list,
)
from wantwishbot.bot.keyboards.builders import kb_main_menu, kb_share_bot
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.io_texts import IO_HELP_SECTION
from wantwishbot.bot.states.user_states import CreateWishlistState, MenuState
from wantwishbot.bot.utils.helpers import smart_edit_or_send
from wantwishbot.db.repositories.wishlist_access import (
    is_user_restricted_from_wishlist,
)

router = Router(name="user_start")


async def show_main_menu(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.clear()
    await state.set_state(MenuState.main)
    text = texts.MAIN_MENU_TEXT.format(name=html.escape(db_user.first_name))
    await smart_edit_or_send(target, text, reply_markup=kb_main_menu())


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    db_user: User,
    state: FSMContext,
) -> None:
    arg = (command.args or "").strip()

    if arg.startswith("wl_"):
        token = arg[3:]
        wl = await get_wishlist_by_token(token)
        if wl is None:
            await message.answer(texts.NOT_FOUND_TEXT, reply_markup=kb_main_menu())
            await state.set_state(MenuState.main)
            return
        if wl.owner_id == db_user.id:
            await message.answer(texts.SHARED_OWN_WISHLIST_HINT)
            await render_wishlist_view(message, db_user, state, wl.id, page=1)
            return
        if await is_user_restricted_from_wishlist(wl.id, db_user.id):
            await message.answer(
                texts.WISHLIST_ACCESS_DENIED, reply_markup=kb_main_menu()
            )
            await state.set_state(MenuState.main)
            return
        await record_shared_access(db_user.id, wl.id)
        await render_shared_wishlist(message, db_user, state, wl.id, page=1)
        return

    if arg.startswith("fr_"):
        code = arg[3:]
        target_user = await get_user_by_friend_code(code)
        if target_user is None:
            await message.answer(texts.NOT_FOUND_TEXT, reply_markup=kb_main_menu())
            await state.set_state(MenuState.main)
            return
        if target_user.id == db_user.id:
            await message.answer(texts.FRIEND_CANNOT_ADD_SELF)
            await show_main_menu(message, db_user, state)
            return
        created = await add_friendship(db_user.id, target_user.id, mutual=True)
        if created:
            await message.answer(
                texts.FRIEND_ADDED_VIA_LINK.format(
                    name=html.escape(target_user.display_label)
                )
            )
        else:
            await message.answer(
                texts.FRIEND_ALREADY_EXISTS.format(
                    name=html.escape(target_user.display_label)
                )
            )
        await show_main_menu(message, db_user, state)
        return

    await show_main_menu(message, db_user, state)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        texts.HELP_TEXT + IO_HELP_SECTION, reply_markup=kb_main_menu()
    )


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, db_user: User, state: FSMContext) -> None:
    current_state = await state.get_state()
    await message.answer(texts.ACTION_CANCELLED)
    if current_state == CreateWishlistState.waiting_title:
        await state.clear()
        await render_wishlists_list(message, db_user, state, page=1)
        return
    await show_main_menu(message, db_user, state)


@router.callback_query(MenuCD.filter(F.action == "main"))
async def cb_main_menu(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    await show_main_menu(callback, db_user, state)
    await callback.answer()


async def show_bot_share(target: Message | CallbackQuery, bot: Bot) -> None:
    me = await bot.get_me()
    link = f"https://t.me/{me.username}"
    await smart_edit_or_send(
        target,
        texts.BOT_SHARE_TEXT.format(link=link),
        reply_markup=kb_share_bot(link),
    )


@router.message(Command("sharebot"))
async def cmd_share_bot(message: Message, bot: Bot) -> None:
    await show_bot_share(message, bot)


@router.callback_query(MenuCD.filter(F.action == "share_bot"))
async def cb_share_bot(callback: CallbackQuery, bot: Bot) -> None:
    await show_bot_share(callback, bot)
    await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "cancel"))
async def cb_cancel(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    current_state = await state.get_state()
    if current_state == CreateWishlistState.waiting_title:
        await state.clear()
        await render_wishlists_list(callback, db_user, state, page=1)
    else:
        await show_main_menu(callback, db_user, state)
    await callback.answer(texts.ACTION_CANCELLED)


@router.callback_query(MenuCD.filter(F.action == "noop"))
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()
