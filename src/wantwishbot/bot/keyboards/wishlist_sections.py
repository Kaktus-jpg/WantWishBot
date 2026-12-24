from __future__ import annotations

from collections.abc import Collection, Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import (
    MenuCD,
    SharedCD,
    WishCD,
    WishlistCD,
)
from wantwishbot.bot.misc import section_texts as st
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wish, WishlistSection

_MAX_TITLE_LEN = 40

SectionData = Sequence[tuple[WishlistSection, Sequence[Wish]]]


class SecCD(CallbackData, prefix="wsec"):
    action: str
    wishlist_id: int = 0
    section_id: int = 0
    wish_id: int = 0
    page: int = 1
    from_friend_id: int = 0


def _short(title: str) -> str:
    if len(title) <= _MAX_TITLE_LEN:
        return title
    return title[: _MAX_TITLE_LEN - 1] + "…"


def _nav_row(back_text: str, back_cb: str) -> list[InlineKeyboardButton]:
    return [
        _btn(back_text, back_cb, emoji_key="back"),
        _btn(texts.BTN_MAIN_MENU, MenuCD(action="main").pack(), emoji_key="home"),
    ]


def _section_rows(
    wishlist_id: int, sections: SectionData, action: str, from_friend_id: int = 0
) -> list[list[InlineKeyboardButton]]:
    return [
        [
            _btn(
                f"{_short(section.title)} ({len(wishes)})",
                SecCD(
                    action=action,
                    wishlist_id=wishlist_id,
                    section_id=section.id,
                    from_friend_id=from_friend_id,
                ).pack(),
                emoji_key="list",
            )
        ]
        for section, wishes in sections
    ]


def add_sections_to_wishlist_view(
    kb: InlineKeyboardMarkup,
    wishlist_id: int,
    sections: SectionData,
    has_wishes: bool,
    is_public: bool = True,
    page: int = 1,
) -> InlineKeyboardMarkup:
    rows = [list(row) for row in kb.inline_keyboard]
    if has_wishes:
        group_row = [
            _btn(
                st.BTN_GROUP,
                SecCD(action="grp", wishlist_id=wishlist_id).pack(),
                emoji_key="group",
            )
        ]
        add_cb = WishlistCD(
            action="add_existing", wishlist_id=wishlist_id, page=1
        ).pack()
        idx = next(
            (
                i
                for i, row in enumerate(rows)
                if any(b.callback_data == add_cb for b in row)
            ),
            None,
        )
        if idx is None:
            rows.append(group_row)
        else:
            rows.insert(idx + 1, group_row)

    vis_row = [
        _btn(
            texts.BTN_MAKE_PRIVATE if is_public else texts.BTN_MAKE_PUBLIC,
            WishlistCD(
                action="toggle_public_view", wishlist_id=wishlist_id, page=page
            ).pack(),
            emoji_key="public" if is_public else "private",
        )
    ]
    share_cb = WishlistCD(action="share", wishlist_id=wishlist_id).pack()
    share_idx = next(
        (
            i
            for i, row in enumerate(rows)
            if any(b.callback_data == share_cb for b in row)
        ),
        None,
    )
    if share_idx is None:
        rows.append(vis_row)
    else:
        rows.insert(share_idx, vis_row)

    section_rows = _section_rows(wishlist_id, sections, "open")
    return InlineKeyboardMarkup(inline_keyboard=section_rows + rows)


def add_sections_to_shared_view(
    kb: InlineKeyboardMarkup,
    wishlist_id: int,
    sections: SectionData,
    from_friend_id: int,
) -> InlineKeyboardMarkup:
    rows = [list(row) for row in kb.inline_keyboard]
    section_rows = _section_rows(wishlist_id, sections, "fopen", from_friend_id)
    return InlineKeyboardMarkup(inline_keyboard=section_rows + rows)


def kb_section_pick(
    wishlist_id: int,
    wishes: Sequence[Wish],
    selected_ids: Collection[int],
    total: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    SecCD(
                        action="tg",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="selected" if wish.id in selected_ids else "unselected",
                )
            ]
        )
    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total),
                SecCD(action="all", wishlist_id=wishlist_id, page=page).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                SecCD(action="grp", wishlist_id=wishlist_id).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)
    if selected_ids:
        rows.append(
            [
                _btn(
                    st.BTN_NEXT.format(count=len(selected_ids)),
                    SecCD(action="next", wishlist_id=wishlist_id).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
    rows.append(
        _nav_row(
            texts.BTN_BACK_TO_WISHLIST,
            WishlistCD(action="view", wishlist_id=wishlist_id).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SecCD(action="pg", wishlist_id=wishlist_id, page=page - 1).pack(),
        next_cb=SecCD(action="pg", wishlist_id=wishlist_id, page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_choose(wishlist_id: int, sections: SectionData) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for section, wishes in sections:
        rows.append(
            [
                _btn(
                    f"{_short(section.title)} ({len(wishes)})",
                    SecCD(
                        action="put",
                        wishlist_id=wishlist_id,
                        section_id=section.id,
                    ).pack(),
                    emoji_key="list",
                )
            ]
        )
    rows.append(
        [
            _btn(
                st.BTN_NEW,
                SecCD(action="new", wishlist_id=wishlist_id).pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        _nav_row(
            texts.BTN_BACK,
            SecCD(action="pg", wishlist_id=wishlist_id, page=1).pack(),
        )
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_view(
    wishlist_id: int,
    section: WishlistSection,
    wishes: Sequence[Wish],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    WishCD(
                        action="view",
                        wish_id=wish.id,
                        wishlist_id=wishlist_id,
                        section_id=section.id,
                        page=page,
                    ).pack(),
                    emoji_key="done" if wish.is_fulfilled else "active",
                )
            ]
        )
    if wishes:
        rows.append(
            [
                _btn(
                    st.BTN_SELECT,
                    SecCD(
                        action="sel_open",
                        wishlist_id=wishlist_id,
                        section_id=section.id,
                    ).pack(),
                    emoji_key="selected",
                )
            ]
        )
    rows.append(
        [
            _btn(
                st.BTN_SETTINGS,
                SecCD(
                    action="settings",
                    wishlist_id=wishlist_id,
                    section_id=section.id,
                ).pack(),
                emoji_key="settings",
            )
        ]
    )
    rows.append(
        _nav_row(
            texts.BTN_BACK_TO_WISHLIST,
            WishlistCD(action="view", wishlist_id=wishlist_id).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SecCD(
            action="open",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page - 1,
        ).pack(),
        next_cb=SecCD(
            action="open",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page + 1,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_settings(
    wishlist_id: int, section_id: int, wishes_count: int
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                st.BTN_RENAME,
                SecCD(
                    action="ren", wishlist_id=wishlist_id, section_id=section_id
                ).pack(),
                emoji_key="edit",
            )
        ]
    ]
    if wishes_count:
        rows.append(
            [
                _btn(
                    st.BTN_UNLINK,
                    SecCD(
                        action="edit", wishlist_id=wishlist_id, section_id=section_id
                    ).pack(),
                    emoji_key="remove",
                )
            ]
        )
    rows.append(
        [
            _btn(
                st.BTN_DELETE,
                SecCD(
                    action="del", wishlist_id=wishlist_id, section_id=section_id
                ).pack(),
                emoji_key="delete",
            )
        ]
    )
    rows.append(
        _nav_row(
            st.BTN_BACK_TO_SECTION,
            SecCD(
                action="open", wishlist_id=wishlist_id, section_id=section_id
            ).pack(),
        )
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_select(
    wishlist_id: int,
    section_id: int,
    wishes: Sequence[Wish],
    selected_ids: Collection[int],
    total: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    SecCD(
                        action="sel_tg",
                        wishlist_id=wishlist_id,
                        section_id=section_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="selected" if wish.id in selected_ids else "unselected",
                )
            ]
        )
    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total),
                SecCD(
                    action="sel_all",
                    wishlist_id=wishlist_id,
                    section_id=section_id,
                    page=page,
                ).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                SecCD(
                    action="sel_open",
                    wishlist_id=wishlist_id,
                    section_id=section_id,
                ).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)
    if selected_ids:
        rows.append(
            [
                _btn(
                    st.BTN_REMOVE_SELECTED.format(count=len(selected_ids)),
                    SecCD(
                        action="sel_rm",
                        wishlist_id=wishlist_id,
                        section_id=section_id,
                    ).pack(),
                    style="danger",
                    emoji_key="remove",
                )
            ]
        )
    rows.append(
        _nav_row(
            st.BTN_BACK_TO_SECTION,
            SecCD(
                action="open", wishlist_id=wishlist_id, section_id=section_id
            ).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SecCD(
            action="sel_pg",
            wishlist_id=wishlist_id,
            section_id=section_id,
            page=page - 1,
        ).pack(),
        next_cb=SecCD(
            action="sel_pg",
            wishlist_id=wishlist_id,
            section_id=section_id,
            page=page + 1,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_unlink(
    wishlist_id: int,
    section: WishlistSection,
    wishes: Sequence[Wish],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    SecCD(
                        action="unlink",
                        wishlist_id=wishlist_id,
                        section_id=section.id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="remove",
                )
            ]
        )
    if wishes:
        rows.append(
            [
                _btn(
                    st.BTN_SELECT,
                    SecCD(
                        action="sel_open",
                        wishlist_id=wishlist_id,
                        section_id=section.id,
                    ).pack(),
                    emoji_key="selected",
                )
            ]
        )
    rows.append(
        [
            _btn(
                texts.BTN_DONE_REORDER,
                SecCD(
                    action="settings",
                    wishlist_id=wishlist_id,
                    section_id=section.id,
                ).pack(),
                style="success",
                emoji_key="done",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SecCD(
            action="edit",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page - 1,
        ).pack(),
        next_cb=SecCD(
            action="edit",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page + 1,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_section_shared(
    wishlist_id: int,
    section: WishlistSection,
    wishes: Sequence[Wish],
    from_friend_id: int,
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    SharedCD(
                        action="view_wish",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                        from_friend_id=from_friend_id,
                        section_id=section.id,
                    ).pack(),
                    emoji_key="active",
                )
            ]
        )
    rows.append(
        _nav_row(
            texts.BTN_BACK_TO_WISHLIST,
            SharedCD(
                action="view_wl",
                wishlist_id=wishlist_id,
                page=1,
                from_friend_id=from_friend_id,
            ).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=SecCD(
            action="fopen",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page - 1,
            from_friend_id=from_friend_id,
        ).pack(),
        next_cb=SecCD(
            action="fopen",
            wishlist_id=wishlist_id,
            section_id=section.id,
            page=page + 1,
            from_friend_id=from_friend_id,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)
