from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    delete_wish,
    get_user_wishes,
    toggle_wish_fulfilled,
)
from wantwishbot.bot.handlers.user.wishes import render_wishes_list
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.keyboards.wishes_bulk import (
    kb_wishes_all_actions,
    kb_wishes_delete_confirm,
)
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="user_wishes_bulk")


async def _show_selection(
    callback: CallbackQuery, db_user: User, state: FSMContext, page: int
) -> bool:
    wishes = await get_user_wishes(db_user.id)
    if not wishes:
        await callback.answer(texts.WISHES_BULK_NOTHING, show_alert=True)
        await render_wishes_list(callback, db_user, state, page=1)
        return False
    await state.set_state(MenuState.wishes)
    await smart_edit_or_send(
        callback,
        texts.WISHES_ALL_SELECTED.format(count=len(wishes)),
        reply_markup=kb_wishes_all_actions(page),
    )
    return True


async def _mark_all(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
    *,
    fulfilled: bool,
) -> None:
    wishes = await get_user_wishes(db_user.id)
    changed = 0
    for wish in wishes:
        if wish.is_fulfilled == fulfilled:
            continue
        if await toggle_wish_fulfilled(wish.id, db_user.id) is not None:
            changed += 1
    if await _show_selection(callback, db_user, state, callback_data.page):
        text = (
            texts.WISHES_BULK_MARKED_DONE
            if fulfilled
            else texts.WISHES_BULK_MARKED_ACTIVE
        )
        await callback.answer(text.format(count=changed))


@router.message(Command("selectall"))
async def cmd_selectall(message: Message, db_user: User, state: FSMContext) -> None:
    wishes = await get_user_wishes(db_user.id)
    if not wishes:
        await message.answer(texts.WISHES_BULK_NOTHING)
        return
    await state.set_state(MenuState.wishes)
    await smart_edit_or_send(
        message,
        texts.WISHES_ALL_SELECTED.format(count=len(wishes)),
        reply_markup=kb_wishes_all_actions(1),
    )


@router.callback_query(MenuCD.filter(F.action == "wishes_all"))
async def cb_wishes_all(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    if await _show_selection(callback, db_user, state, callback_data.page):
        await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "wishes_all_done"))
async def cb_wishes_all_done(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await _mark_all(callback, callback_data, db_user, state, fulfilled=True)


@router.callback_query(MenuCD.filter(F.action == "wishes_all_active"))
async def cb_wishes_all_active(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await _mark_all(callback, callback_data, db_user, state, fulfilled=False)


@router.callback_query(MenuCD.filter(F.action == "wishes_all_delete"))
async def cb_wishes_all_delete(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wishes = await get_user_wishes(db_user.id)
    if not wishes:
        await callback.answer(texts.WISHES_BULK_NOTHING, show_alert=True)
        await render_wishes_list(callback, db_user, state, page=1)
        return
    await smart_edit_or_send(
        callback,
        texts.WISHES_BULK_DELETE_WARNING.format(count=len(wishes)),
        reply_markup=kb_wishes_delete_confirm(len(wishes), callback_data.page),
    )
    await callback.answer()


@router.callback_query(MenuCD.filter(F.action == "wishes_all_delete_yes"))
async def cb_wishes_all_delete_yes(
    callback: CallbackQuery,
    callback_data: MenuCD,
    db_user: User,
    state: FSMContext,
) -> None:
    wishes = await get_user_wishes(db_user.id)
    deleted = 0
    for wish in wishes:
        if await delete_wish(wish.id, db_user.id) is not None:
            deleted += 1
    await callback.answer(
        texts.WISHES_BULK_DELETED.format(count=deleted), show_alert=True
    )
    await render_wishes_list(callback, db_user, state, page=1)
