from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class MenuState(StatesGroup):
    """Состояния навигации по разделам бота."""

    main = State()
    wishlists = State()
    wishlist_view = State()
    wishlist_reorder = State()
    wishlist_pick_existing = State()
    wishes = State()
    wish_view = State()
    wish_manage_fields = State()
    friends = State()
    friend_wishlists = State()
    shared_wishlist_view = State()
    shared_wish_view = State()
    profile = State()


class CreateWishlistState(StatesGroup):
    """Создание вишлиста."""

    waiting_title = State()


class CreateWishState(StatesGroup):
    """Создание желания (только название)."""

    waiting_title = State()


class EditWishState(StatesGroup):
    """Добавление характеристик и фото к уже созданному желанию."""

    waiting_field_name = State()
    waiting_field_value = State()
    waiting_photo = State()
