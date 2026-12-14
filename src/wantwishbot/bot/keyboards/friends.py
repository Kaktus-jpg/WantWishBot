from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import FriendCD, MenuCD, SharedCD
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import User, Wishlist
from wantwishbot.db.repositories.relations import RelationStatus


def kb_relations_list(
    items: list[User],
    tab: str,
    friends_count: int,
    following_count: int,
    followers_count: int,
    page: int,
    total_pages: int,
    offset: int,
    nicknames: dict[int, str] | None = None,
) -> InlineKeyboardMarkup:
    nick_map = nicknames or {}
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                f"{texts.BTN_TAB_FRIENDS} ({friends_count})",
                FriendCD(action="tab", tab="friends", page=1).pack(),
                style="primary" if tab == "friends" else None,
                emoji_key="friends",
            ),
        ],
        [
            _btn(
                f"{texts.BTN_TAB_FOLLOWING} ({following_count})",
                FriendCD(action="tab", tab="following", page=1).pack(),
                style="primary" if tab == "following" else None,
                emoji_key="active",
            ),
            _btn(
                f"{texts.BTN_TAB_FOLLOWERS} ({followers_count})",
                FriendCD(action="tab", tab="followers", page=1).pack(),
                style="primary" if tab == "followers" else None,
                emoji_key="party",
            ),
        ],
    ]

    for idx, user in enumerate(items, start=offset + 1):
        label = nick_map.get(user.id) or user.display_label
        rows.append(
            [
                _btn(
                    f"{idx}. {label}",
                    FriendCD(
                        action="view", friend_id=user.id, page=1, tab=tab
                    ).pack(),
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
        prev_cb=FriendCD(action="tab", tab=tab, page=page - 1).pack(),
        next_cb=FriendCD(action="tab", tab=tab, page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_relation_wishlists(
    friend_id: int,
    status: RelationStatus,
    tab: str,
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

    if status == "follower":
        rows.append(
            [
                _btn(
                    texts.BTN_FOLLOW_BACK,
                    FriendCD(
                        action="follow_back", friend_id=friend_id, tab=tab
                    ).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_WISHLIST_SETTINGS,
                FriendCD(
                    action="settings", friend_id=friend_id, page=page, tab=tab
                ).pack(),
                emoji_key="settings",
            )
        ]
    )

    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                FriendCD(action="tab", tab=tab, page=1).pack(),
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
        prev_cb=FriendCD(
            action="view", friend_id=friend_id, page=page - 1, tab=tab
        ).pack(),
        next_cb=FriendCD(
            action="view", friend_id=friend_id, page=page + 1, tab=tab
        ).pack(),
    )
    if pag:
        rows.append(pag)

    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_relation_settings(
    friend_id: int,
    status: RelationStatus,
    tab: str,
    has_nickname: bool,
    page: int = 1,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                texts.BTN_CHANGE_NICK if has_nickname else texts.BTN_SET_NICK,
                FriendCD(
                    action="set_nick", friend_id=friend_id, page=page, tab=tab
                ).pack(),
                emoji_key="edit",
            )
        ]
    ]

    if has_nickname:
        rows.append(
            [
                _btn(
                    texts.BTN_CLEAR_NICK,
                    FriendCD(
                        action="clear_nick", friend_id=friend_id, page=page, tab=tab
                    ).pack(),
                    emoji_key="delete",
                )
            ]
        )

    if status == "follower":
        rows.append(
            [
                _btn(
                    texts.BTN_FOLLOW_BACK,
                    FriendCD(
                        action="follow_back", friend_id=friend_id, tab=tab
                    ).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
    elif status == "friends":
        rows.append(
            [
                _btn(
                    texts.BTN_REMOVE_FRIEND,
                    FriendCD(action="remove", friend_id=friend_id, tab=tab).pack(),
                    emoji_key="delete",
                )
            ]
        )
    elif status == "following":
        rows.append(
            [
                _btn(
                    texts.BTN_UNFOLLOW,
                    FriendCD(action="remove", friend_id=friend_id, tab=tab).pack(),
                    emoji_key="delete",
                )
            ]
        )

    rows.append(
        [
            _btn(
                texts.BTN_BACK,
                FriendCD(
                    action="view", friend_id=friend_id, page=page, tab=tab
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
