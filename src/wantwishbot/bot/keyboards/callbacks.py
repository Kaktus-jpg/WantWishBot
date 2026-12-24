from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class MenuCD(CallbackData, prefix="menu"):
    action: str
    page: int = 1


class WishlistCD(CallbackData, prefix="wl"):
    action: str  # view, settings, access, toggle_user_access, rename, share, delete, add_existing, pick_wish, new_wish, remove_wish, reorder, move_up, move_down, toggle_public, wl_up, wl_down
    wishlist_id: int
    wish_id: int = 0
    user_id: int = 0
    page: int = 1


class WishCD(CallbackData, prefix="wish"):
    action: str  # view, fields_menu, rename, fields_reorder, field_up, field_down, toggle, delete, add_field, manage_fields, del_field, set_photo, del_photo
    wish_id: int
    wishlist_id: int = 0
    field_id: int = 0
    page: int = 1
    section_id: int = 0
    folder_id: int = 0


class FriendCD(CallbackData, prefix="fr"):
    action: str  # tab, add_info, view, settings, set_nick, clear_nick, follow_back, remove, add_owner
    friend_id: int = 0
    wishlist_id: int = 0
    page: int = 1
    tab: str = "friends"  # friends | following | followers


class SharedCD(CallbackData, prefix="sh"):
    action: str
    wishlist_id: int
    wish_id: int = 0
    page: int = 1
    from_friend_id: int = 0
    section_id: int = 0


class AdminCD(CallbackData, prefix="adm"):
    action: str
