from aiogram.fsm.state import State, StatesGroup


class Flow(StatesGroup):
    browse = State()
    wishlist = State()
    wish = State()
    broadcast = State()
    confirm_broadcast = State()
