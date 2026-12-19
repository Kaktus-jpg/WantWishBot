from __future__ import annotations

import asyncio

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.database.requests import get_all_user_tg_ids
from wantwishbot.bot.keyboards.builders import (
    kb_admin_back,
    kb_admin_broadcast_confirm,
)
from wantwishbot.bot.keyboards.callbacks import AdminCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.admin_states import AdminState
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="admin_broadcast")


@router.message(Command("broadcast"))
async def cmd_broadcast_start(message: Message, state: FSMContext) -> None:
    await state.set_state(AdminState.waiting_broadcast)
    await message.answer(texts.ADMIN_BROADCAST_ASK, reply_markup=kb_admin_back())


@router.callback_query(AdminCD.filter(F.action == "broadcast"))
async def cb_broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminState.waiting_broadcast)
    await smart_edit_or_send(
        callback, texts.ADMIN_BROADCAST_ASK, reply_markup=kb_admin_back()
    )
    await callback.answer()


@router.message(AdminState.waiting_broadcast)
async def process_broadcast_message(
    message: Message, state: FSMContext, bot: Bot
) -> None:
    await state.update_data(
        broadcast_chat_id=message.chat.id,
        broadcast_message_id=message.message_id,
    )
    await state.set_state(AdminState.confirm_broadcast)
    users = await get_all_user_tg_ids()
    await bot.copy_message(
        chat_id=message.chat.id,
        from_chat_id=message.chat.id,
        message_id=message.message_id,
    )
    await message.answer(
        texts.ADMIN_BROADCAST_PREVIEW.format(count=len(users)),
        reply_markup=kb_admin_broadcast_confirm(),
    )


@router.callback_query(
    AdminState.confirm_broadcast, AdminCD.filter(F.action == "confirm_broadcast")
)
async def cb_broadcast_confirm(
    callback: CallbackQuery, state: FSMContext, bot: Bot
) -> None:
    data = await state.get_data()
    from_chat_id: int = data["broadcast_chat_id"]
    message_id: int = data["broadcast_message_id"]
    await state.set_state(AdminState.panel)

    users = await get_all_user_tg_ids()
    sent = 0
    failed = 0
    for tg_id in users:
        try:
            await bot.copy_message(
                chat_id=tg_id,
                from_chat_id=from_chat_id,
                message_id=message_id,
            )
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.04)

    await smart_edit_or_send(
        callback,
        texts.ADMIN_BROADCAST_DONE.format(sent=sent, failed=failed),
        reply_markup=kb_admin_back(),
    )
    await callback.answer()
