from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class MenuState(StatesGroup):
    """Состояния навигации по разделам бота."""

    main = State()
    wishlists = State()
    wishlist_view = State()
    wishlist_pick_existing = State()
    wishes = State()
    wish_view = State()
    friends = State()
    friend_wishlists = State()
    shared_wishlist_view = State()
    shared_wish_view = State()
    profile = State()


class CreateWishlistState(StatesGroup):
    """Пошаговое создание вишлиста."""

    waiting_title = State()


class CreateWishState(StatesGroup):
    """Пошаговое создание желания."""

    waiting_title = State()
    waiting_photo = State()
    waiting_price = State()
    waiting_extra = State()
