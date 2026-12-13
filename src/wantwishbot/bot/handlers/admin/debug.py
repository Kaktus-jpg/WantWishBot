from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.handlers.admin.panel import render_admin_panel
from wantwishbot.bot.keyboards.callbacks import AdminCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.utils.debug_state import debug_manager

router = Router(name="admin_debug")


@router.message(Command("debug"))
async def cmd_toggle_debug(message: Message, state: FSMContext) -> None:
    enabled = debug_manager.toggle()
    status = (
        texts.ADMIN_DEBUG_STATUS_ON if enabled else texts.ADMIN_DEBUG_STATUS_OFF
    )
    await message.answer(texts.ADMIN_DEBUG_TOGGLED.format(debug_status=status))
    await render_admin_panel(message, state)


@router.callback_query(AdminCD.filter(F.action == "toggle_debug"))
async def cb_toggle_debug(callback: CallbackQuery, state: FSMContext) -> None:
    enabled = debug_manager.toggle()
    status = (
        texts.ADMIN_DEBUG_STATUS_ON if enabled else texts.ADMIN_DEBUG_STATUS_OFF
    )
    await callback.answer(
        texts.ADMIN_DEBUG_TOGGLED.format(debug_status=status), show_alert=True
    )
    await render_admin_panel(callback, state)
