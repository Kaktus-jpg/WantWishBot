from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class AdminState(StatesGroup):
    """Состояния админ-панели."""

    panel = State()
    waiting_broadcast = State()
    confirm_broadcast = State()
