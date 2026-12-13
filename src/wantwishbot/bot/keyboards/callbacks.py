from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class MenuCD(CallbackData, prefix="menu"):
    action: str
    page: int = 1


class WishlistCD(CallbackData, prefix="wl"):
    action: str  # view, share, delete, add_existing, pick_wish, new_wish, remove_wish, reorder, move_up, move_down
    wishlist_id: int
    wish_id: int = 0
    page: int = 1


class WishCD(CallbackData, prefix="wish"):
    action: str  # view, toggle, delete, add_field, manage_fields, del_field, set_photo, del_photo
    wish_id: int
    wishlist_id: int = 0
    field_id: int = 0
    page: int = 1


class FriendCD(CallbackData, prefix="fr"):
    action: str  # list, add_info, view, remove, add_owner
    friend_id: int = 0
    wishlist_id: int = 0
    page: int = 1


class SharedCD(CallbackData, prefix="sh"):
    action: str  # view_wl, view_wish, toggle_reserve
    wishlist_id: int
    wish_id: int = 0
    page: int = 1
    from_friend_id: int = 0


class AdminCD(CallbackData, prefix="adm"):
    action: str
