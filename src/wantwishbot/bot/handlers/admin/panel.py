from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from wantwishbot.bot.keyboards.builders import kb_admin_panel
from wantwishbot.bot.keyboards.callbacks import AdminCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.admin_states import AdminState
from wantwishbot.bot.utils.debug_state import debug_manager
from wantwishbot.bot.utils.helpers import smart_edit_or_send

router = Router(name="admin_panel")


async def render_admin_panel(
    target: Message | CallbackQuery, state: FSMContext
) -> None:
    await state.set_state(AdminState.panel)
    debug_status = (
        texts.ADMIN_DEBUG_STATUS_ON
        if debug_manager.enabled
        else texts.ADMIN_DEBUG_STATUS_OFF
    )
    text = texts.ADMIN_PANEL_TEXT.format(debug_status=debug_status)
    await smart_edit_or_send(
        target, text, reply_markup=kb_admin_panel(debug_manager.enabled)
    )


@router.message(Command("panel"))
async def cmd_admin_panel(message: Message, state: FSMContext) -> None:
    await render_admin_panel(message, state)


@router.callback_query(AdminCD.filter(F.action == "panel"))
async def cb_admin_panel(callback: CallbackQuery, state: FSMContext) -> None:
    await render_admin_panel(callback, state)
    await callback.answer()


@router.callback_query(AdminCD.filter(F.action == "cancel"))
async def cb_admin_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await render_admin_panel(callback, state)
    await callback.answer(texts.ACTION_CANCELLED)
