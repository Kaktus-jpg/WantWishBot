from __future__ import annotations

from urllib.parse import quote

from aiogram.enums import ButtonStyle
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.database.models import User, Wish, Wishlist
from wantwishbot.bot.keyboards.callbacks import (
    AdminCD,
    FriendCD,
    MenuCD,
    SharedCD,
    WishCD,
    WishlistCD,
)
from wantwishbot.bot.misc import texts


def _btn(
    text: str,
    callback_data: str,
    *,
    style: str | None = None,
    emoji_key: str | None = None,
) -> InlineKeyboardButton:
    icon_id = texts.EMOJI_IDS.get(emoji_key) if emoji_key else None
    kwargs: dict[str, object] = {}
    if style is not None:
        kwargs["style"] = style
    if icon_id is not None:
        kwargs["icon_custom_emoji_id"] = icon_id
    return InlineKeyboardButton(text=text, callback_data=callback_data, **kwargs)


def _share_btn(text: str, full_share_text: str) -> InlineKeyboardButton:
    share_url = f"https://t.me/share/url?url={quote(full_share_text)}"
    kwargs: dict[str, object] = {
        "text": text,
        "url": share_url,
        "style": ButtonStyle.PRIMARY,
    }
    share_emoji = texts.EMOJI_IDS.get("share")
    if share_emoji:
        kwargs["icon_custom_emoji_id"] = share_emoji
    return InlineKeyboardButton(**kwargs)


def _pagination_row(
    page: int,
    total_pages: int,
    prev_cb: str,
    next_cb: str,
) -> list[InlineKeyboardButton]:
    if total_pages <= 1:
        return []
    row: list[InlineKeyboardButton] = []
    if page > 1:
        row.append(_btn(texts.BTN_PREV_PAGE, prev_cb))
    row.append(
        _btn(
            texts.PAGE_INDICATOR.format(current=page, total=total_pages),
            MenuCD(action="noop").pack(),
        )
    )
    if page < total_pages:
        row.append(_btn(texts.BTN_NEXT_PAGE, next_cb))
    return row


# ==============================================================================
# Главное меню
# ==============================================================================
def kb_main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_MY_WISHLISTS,
                    MenuCD(action="wishlists", page=1).pack(),
                    style="primary",
                    emoji_key="wishlist",
                )
            ],
            [
                _btn(
                    texts.BTN_WISHES,
                    MenuCD(action="wishes", page=1).pack(),
                    emoji_key="wish",
                ),
                _btn(
                    texts.BTN_FRIENDS,
                    MenuCD(action="friends", page=1).pack(),
                    emoji_key="friends",
                ),
            ],
            [
                _btn(
                    texts.BTN_PROFILE,
                    MenuCD(action="profile").pack(),
                    emoji_key="profile",
                )
            ],
        ]
    )


# ==============================================================================
# Вишлисты владельца
# ==============================================================================
def kb_wishlists_list(
    items: list[Wishlist], page: int, total_pages: int, offset: int
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wl in enumerate(items, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {wl.title}",
                    WishlistCD(action="view", wishlist_id=wl.id, page=1).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_NEW_WISHLIST,
                MenuCD(action="new_wishlist").pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=MenuCD(action="wishlists", page=page - 1).pack(),
        next_cb=MenuCD(action="wishlists", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlist_view(
    wishlist_id: int,
    wishes: list[Wish],
    total_wishes: int,
    page: int,
    total_pages: int,
    offset: int,
    share_title: str = "",
    share_link: str | None = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, w in enumerate(wishes, start=offset + 1):
        suffix = " ✅" if w.is_fulfilled else " 🟢"
        rows.append(
            [
                _btn(
                    f"{idx}. {w.title}{suffix}",
                    WishCD(
                        action="view",
                        wish_id=w.id,
                        wishlist_id=wishlist_id,
                        page=page,
                    ).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_ADD_WISH,
                WishlistCD(
                    action="add_existing", wishlist_id=wishlist_id, page=1
                ).pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    if total_wishes >= 2:
        rows.append(
            [
                _btn(
                    texts.BTN_REORDER_WISHLIST,
                    WishlistCD(
                        action="reorder", wishlist_id=wishlist_id, page=page
                    ).pack(),
                )
            ]
        )

    action_row: list[InlineKeyboardButton] = []
    if share_link:
        full_text = texts.WISHLIST_SHARE_INVITE_TEXT.format(
            title=share_title, link=share_link
        )
        action_row.append(_share_btn(texts.BTN_SHARE_WISHLIST, full_text))
    else:
        action_row.append(
            _btn(
                texts.BTN_SHARE_WISHLIST,
                WishlistCD(action="share", wishlist_id=wishlist_id).pack(),
                style="primary",
                emoji_key="share",
            )
        )
    action_row.append(
        _btn(
            texts.BTN_DELETE_WISHLIST,
            WishlistCD(action="delete", wishlist_id=wishlist_id).pack(),
            style="danger",
            emoji_key="delete",
        )
    )
    rows.append(action_row)

    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                MenuCD(action="wishlists", page=1).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=WishlistCD(
            action="view", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="view", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlist_reorder(
    wishlist_id: int,
    wishes: list[Wish],
    total_wishes: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, w in enumerate(wishes, start=offset):
        global_num = idx + 1
        row: list[InlineKeyboardButton] = [
            _btn(
                f"{global_num}. {w.title}",
                MenuCD(action="noop").pack(),
            )
        ]
        if idx > 0:
            row.append(
                _btn(
                    texts.BTN_MOVE_UP,
                    WishlistCD(
                        action="move_up",
                        wishlist_id=wishlist_id,
                        wish_id=w.id,
                        page=page,
                    ).pack(),
                )
            )
        if idx < total_wishes - 1:
            row.append(
                _btn(
                    texts.BTN_MOVE_DOWN,
                    WishlistCD(
                        action="move_down",
                        wishlist_id=wishlist_id,
                        wish_id=w.id,
                        page=page,
                    ).pack(),
                )
            )
        rows.append(row)

    rows.append(
        [
            _btn(
                texts.BTN_DONE_REORDER,
                WishlistCD(action="view", wishlist_id=wishlist_id, page=page).pack(),
                style="success",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=WishlistCD(
            action="reorder", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="reorder", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wishlist_created(wishlist_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_ADD_EXISTING_WISH,
                    WishlistCD(
                        action="add_existing", wishlist_id=wishlist_id, page=1
                    ).pack(),
                    style="primary",
                )
            ],
            [
                _btn(
                    texts.BTN_NEW_WISH,
                    WishlistCD(action="new_wish", wishlist_id=wishlist_id).pack(),
                    style="success",
                    emoji_key="add",
                )
            ],
            [
                _btn(
                    texts.BTN_BACK_TO_WISHLIST,
                    WishlistCD(action="view", wishlist_id=wishlist_id, page=1).pack(),
                ),
                _btn(texts.BTN_MAIN_MENU, MenuCD(action="main").pack()),
            ],
        ]
    )


def kb_pick_existing_wishes(
    wishlist_id: int,
    wishes: list[Wish],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, w in enumerate(wishes, start=offset + 1):
        suffix = " ✅" if w.is_fulfilled else " 🟢"
        rows.append(
            [
                _btn(
                    f"{idx}. {w.title}{suffix}",
                    WishlistCD(
                        action="pick_wish",
                        wishlist_id=wishlist_id,
                        wish_id=w.id,
                        page=page,
                    ).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_NEW_WISH,
                WishlistCD(action="new_wish", wishlist_id=wishlist_id).pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_BACK_TO_WISHLIST,
                WishlistCD(action="view", wishlist_id=wishlist_id, page=1).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=WishlistCD(
            action="add_existing", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=WishlistCD(
            action="add_existing", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_back_to_wishlist(
    wishlist_id: int,
    share_title: str = "",
    share_link: str | None = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if share_link:
        full_text = texts.WISHLIST_SHARE_INVITE_TEXT.format(
            title=share_title, link=share_link
        )
        rows.append([_share_btn(texts.BTN_SHARE_WISHLIST, full_text)])
    rows.append(
        [
            _btn(
                texts.BTN_BACK_TO_WISHLIST,
                WishlistCD(action="view", wishlist_id=wishlist_id, page=1).pack(),
                emoji_key="back",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ==============================================================================
# Желания владельца
# ==============================================================================
def kb_wishes_list(
    wishes: list[Wish], page: int, total_pages: int, offset: int
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, w in enumerate(wishes, start=offset + 1):
        suffix = " ✅" if w.is_fulfilled else " 🟢"
        rows.append(
            [
                _btn(
                    f"{idx}. {w.title}{suffix}",
                    WishCD(action="view", wish_id=w.id, wishlist_id=0, page=page).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_NEW_WISH,
                MenuCD(action="new_wish").pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=MenuCD(action="wishes", page=page - 1).pack(),
        next_cb=MenuCD(action="wishes", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_wish_detail(
    wish: Wish, wishlist_id: int = 0, page: int = 1
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                texts.BTN_ADD_FIELD,
                WishCD(
                    action="add_field",
                    wish_id=wish.id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
                style="primary",
                emoji_key="add",
            )
        ]
    ]

    photo_row: list[InlineKeyboardButton] = [
        _btn(
            texts.BTN_CHANGE_PHOTO if wish.photo_file_id else texts.BTN_ADD_PHOTO,
            WishCD(
                action="set_photo",
                wish_id=wish.id,
                wishlist_id=wishlist_id,
                page=page,
            ).pack(),
        )
    ]
    if wish.photo_file_id:
        photo_row.append(
            _btn(
                texts.BTN_REMOVE_PHOTO,
                WishCD(
                    action="del_photo",
                    wish_id=wish.id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
            )
        )
    rows.append(photo_row)

    if wish.fields:
        rows.append(
            [
                _btn(
                    texts.BTN_MANAGE_FIELDS,
                    WishCD(
                        action="manage_fields",
                        wish_id=wish.id,
                        wishlist_id=wishlist_id,
                        page=page,
                    ).pack(),
                )
            ]
        )

    toggle_text = (
        texts.BTN_MARK_ACTIVE if wish.is_fulfilled else texts.BTN_MARK_FULFILLED
    )
    toggle_style = "primary" if wish.is_fulfilled else "success"
    rows.append(
        [
            _btn(
                toggle_text,
                WishCD(
                    action="toggle",
                    wish_id=wish.id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
                style=toggle_style,
                emoji_key="done",
            )
        ]
    )

    if wishlist_id:
        rows.append(
            [
                _btn(
                    texts.BTN_REMOVE_FROM_WISHLIST,
                    WishlistCD(
                        action="remove_wish",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_DELETE_WISH,
                WishCD(
                    action="delete",
                    wish_id=wish.id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
                style="danger",
                emoji_key="delete",
            )
        ]
    )

    if wishlist_id:
        rows.append(
            [
                _btn(
                    texts.BTN_BACK_TO_WISHLIST,
                    WishlistCD(action="view", wishlist_id=wishlist_id, page=page).pack(),
                    emoji_key="back",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                ),
            ]
        )
    else:
        rows.append(
            [
                _btn(
                    texts.BTN_BACK,
                    MenuCD(action="wishes", page=page).pack(),
                    emoji_key="back",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                ),
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_manage_wish_fields(
    wish: Wish, wishlist_id: int = 0, page: int = 1
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for field in wish.fields:
        rows.append(
            [
                _btn(
                    f"❌ {field.name}",
                    WishCD(
                        action="del_field",
                        wish_id=wish.id,
                        wishlist_id=wishlist_id,
                        field_id=field.id,
                        page=page,
                    ).pack(),
                    style="danger",
                )
            ]
        )
    rows.append(
        [
            _btn(
                texts.BTN_BACK_TO_WISH,
                WishCD(
                    action="view",
                    wish_id=wish.id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
                emoji_key="back",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ==============================================================================
# Чужой вишлист (гость / друг)
# ==============================================================================
def kb_shared_wishlist(
    wishlist_id: int,
    owner_id: int,
    viewer_id: int,
    wishes: list[Wish],
    already_friends: bool,
    page: int,
    total_pages: int,
    offset: int,
    from_friend_id: int = 0,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, w in enumerate(wishes, start=offset + 1):
        if w.reserved_by_user_id == viewer_id:
            suffix = " ✅"
        elif w.reserved_by_user_id is not None:
            suffix = " 🔒"
        else:
            suffix = " 🟢"
        rows.append(
            [
                _btn(
                    f"{idx}. {w.title}{suffix}",
                    SharedCD(
                        action="view_wish",
                        wishlist_id=wishlist_id,
                        wish_id=w.id,
                        page=page,
                        from_friend_id=from_friend_id,
                    ).pack(),
                )
            ]
        )

    if not already_friends:
        rows.append(
            [
                _btn(
                    texts.BTN_ADD_OWNER_AS_FRIEND,
                    FriendCD(
                        action="add_owner",
                        friend_id=owner_id,
                        wishlist_id=wishlist_id,
                    ).pack(),
                    style="primary",
                    emoji_key="friends",
                )
            ]
        )

    nav_row: list[InlineKeyboardButton] = []
    if from_friend_id:
        nav_row.append(
            _btn(
                texts.BTN_BACK,
                FriendCD(action="view", friend_id=from_friend_id, page=1).pack(),
                emoji_key="back",
            )
        )
    nav_row.append(
        _btn(
            texts.BTN_MAIN_MENU,
            MenuCD(action="main").pack(),
            emoji_key="home",
        )
    )
    rows.append(nav_row)

    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SharedCD(
            action="view_wl",
            wishlist_id=wishlist_id,
            page=page - 1,
            from_friend_id=from_friend_id,
        ).pack(),
        next_cb=SharedCD(
            action="view_wl",
            wishlist_id=wishlist_id,
            page=page + 1,
            from_friend_id=from_friend_id,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_shared_wish_detail(
    wishlist_id: int,
    wish: Wish,
    viewer_id: int,
    page: int = 1,
    from_friend_id: int = 0,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if wish.reserved_by_user_id is None:
        rows.append(
            [
                _btn(
                    texts.BTN_RESERVE_WISH,
                    SharedCD(
                        action="toggle_reserve",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                        from_friend_id=from_friend_id,
                    ).pack(),
                    style="success",
                    emoji_key="reserve",
                )
            ]
        )
    elif wish.reserved_by_user_id == viewer_id:
        rows.append(
            [
                _btn(
                    texts.BTN_UNRESERVE_WISH,
                    SharedCD(
                        action="toggle_reserve",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                        from_friend_id=from_friend_id,
                    ).pack(),
                    style="danger",
                )
            ]
        )
    else:
        rows.append(
            [
                _btn(
                    texts.BTN_ALREADY_RESERVED,
                    MenuCD(action="noop").pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_BACK_TO_WISHLIST,
                SharedCD(
                    action="view_wl",
                    wishlist_id=wishlist_id,
                    page=page,
                    from_friend_id=from_friend_id,
                ).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ==============================================================================
# Друзья и Профиль
# ==============================================================================
def kb_friends_list(
    friends: list[User], page: int, total_pages: int, offset: int
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, fr in enumerate(friends, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {fr.display_label}",
                    FriendCD(action="view", friend_id=fr.id, page=1).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_ADD_FRIEND,
                FriendCD(action="add_info").pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=MenuCD(action="friends", page=page - 1).pack(),
        next_cb=MenuCD(action="friends", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_friend_wishlists(
    friend_id: int,
    wishlists: list[Wishlist],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wl in enumerate(wishlists, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {wl.title}",
                    SharedCD(
                        action="view_wl",
                        wishlist_id=wl.id,
                        page=1,
                        from_friend_id=friend_id,
                    ).pack(),
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_REMOVE_FRIEND,
                FriendCD(action="remove", friend_id=friend_id).pack(),
                style="danger",
                emoji_key="delete",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                MenuCD(action="friends", page=1).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FriendCD(action="view", friend_id=friend_id, page=page - 1).pack(),
        next_cb=FriendCD(action="view", friend_id=friend_id, page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_back_to_friends(share_link: str | None = None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if share_link:
        full_text = texts.FRIEND_SHARE_INVITE_TEXT.format(link=share_link)
        rows.append([_share_btn(texts.BTN_SHARE_FRIEND_LINK, full_text)])
    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                MenuCD(action="friends", page=1).pack(),
                emoji_key="back",
            ),
            _btn(
                texts.BTN_MAIN_MENU,
                MenuCD(action="main").pack(),
                emoji_key="home",
            ),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_profile() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_BACK,
                    MenuCD(action="main").pack(),
                    emoji_key="back",
                )
            ]
        ]
    )


# ==============================================================================
# Служебные
# ==============================================================================
def kb_cancel() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_CANCEL,
                    MenuCD(action="cancel").pack(),
                    style="danger",
                )
            ]
        ]
    )


# ==============================================================================
# Админ-панель
# ==============================================================================
def kb_admin_panel(debug_enabled: bool) -> InlineKeyboardMarkup:
    debug_btn_text = (
        texts.BTN_ADMIN_DEBUG_ON if debug_enabled else texts.BTN_ADMIN_DEBUG_OFF
    )
    debug_style = "success" if debug_enabled else "primary"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_ADMIN_STATS,
                    AdminCD(action="stats").pack(),
                    style="primary",
                    emoji_key="admin",
                )
            ],
            [
                _btn(
                    debug_btn_text,
                    AdminCD(action="toggle_debug").pack(),
                    style=debug_style,
                )
            ],
            [
                _btn(
                    texts.BTN_ADMIN_BROADCAST,
                    AdminCD(action="broadcast").pack(),
                )
            ],
            [
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                )
            ],
        ]
    )


def kb_admin_back() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_BACK,
                    AdminCD(action="panel").pack(),
                    emoji_key="back",
                )
            ]
        ]
    )


def kb_admin_broadcast_confirm() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_ADMIN_CONFIRM_BROADCAST,
                    AdminCD(action="confirm_broadcast").pack(),
                    style="success",
                )
            ],
            [
                _btn(
                    texts.BTN_CANCEL,
                    AdminCD(action="cancel").pack(),
                    style="danger",
                )
            ],
        ]
    )
