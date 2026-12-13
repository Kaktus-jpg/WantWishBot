from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class MenuState(StatesGroup):
    """Состояния навигации по разделам бота."""

    main = State()
    wishlists = State()
    wishlists_reorder = State()
    wishlist_view = State()
    wishlist_settings = State()
    wishlist_reorder = State()
    wishlist_pick_existing = State()
    wishes = State()
    wish_view = State()
    wish_fields_menu = State()
    wish_fields_reorder = State()
    wish_manage_fields = State()
    friends = State()
    friend_wishlists = State()
    friend_settings = State()
    shared_wishlist_view = State()
    shared_wish_view = State()
    profile = State()


class CreateWishlistState(StatesGroup):
    """Создание вишлиста."""

    waiting_title = State()


class EditWishlistState(StatesGroup):
    """Редактирование вишлиста."""

    waiting_new_title = State()


class CreateWishState(StatesGroup):
    """Создание желания (название или быстрый список)."""

    waiting_title = State()


class EditWishState(StatesGroup):
    """Редактирование желания, характеристик и фото."""

    waiting_field_name = State()
    waiting_field_value = State()
    waiting_photo = State()
    waiting_new_title = State()


class EditContactState(StatesGroup):
    """Редактирование персонального ника контакта."""

    waiting_nickname = State()
