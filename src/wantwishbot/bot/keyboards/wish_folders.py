from __future__ import annotations

from collections.abc import Collection, Sequence

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD, WishCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts
from wantwishbot.db.models import Wish, WishFolder

_MAX_TITLE_LEN = 40


class FolderCD(CallbackData, prefix="fld"):
    action: str
    folder_id: int = 0
    wishlist_id: int = 0
    wish_id: int = 0
    page: int = 1


def _short(title: str) -> str:
    if len(title) <= _MAX_TITLE_LEN:
        return title
    return title[: _MAX_TITLE_LEN - 1] + "…"


def _nav_row(back_text: str, back_cb: str) -> list[InlineKeyboardButton]:
    return [
        _btn(back_text, back_cb, emoji_key="back"),
        _btn(texts.BTN_MAIN_MENU, MenuCD(action="main").pack(), emoji_key="home"),
    ]


def kb_back_main(back_text: str, back_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[_nav_row(back_text, back_cb)])


def _wishlist_back(wishlist_id: int) -> str:
    from wantwishbot.bot.keyboards.callbacks import WishlistCD

    return WishlistCD(
        action="add_existing", wishlist_id=wishlist_id, page=1
    ).pack()


def kb_folders_list(
    folders: Sequence[WishFolder],
    page: int,
    total_pages: int,
    offset: int,
    wishlist_id: int = 0,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, folder in enumerate(folders, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(folder.title)} ({len(folder.items)})",
                    FolderCD(
                        action="view", folder_id=folder.id, wishlist_id=wishlist_id
                    ).pack(),
                    emoji_key="list",
                )
            ]
        )
    if wishlist_id:
        rows.append(_nav_row(ft.BTN_TO_SELECTION, _wishlist_back(wishlist_id)))
    else:
        rows.append(
            [
                _btn(
                    ft.BTN_NEW_FOLDER,
                    FolderCD(action="new_empty").pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
        rows.append(_nav_row(texts.BTN_BACK, MenuCD(action="wishes", page=1).pack()))
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="list", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=FolderCD(
            action="list", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_folder_view(
    folder: WishFolder,
    wishes: Sequence[Wish],
    total_wishes: int,
    page: int,
    total_pages: int,
    offset: int,
    wishlist_id: int = 0,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, wish in enumerate(wishes, start=offset + 1):
        if wishlist_id:
            wish_cb = FolderCD(
                action="add_to_wl",
                folder_id=folder.id,
                wishlist_id=wishlist_id,
                wish_id=wish.id,
            ).pack()
        else:
            wish_cb = WishCD(
                action="view",
                wish_id=wish.id,
                folder_id=folder.id,
                page=page,
            ).pack()
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(wish.title)}",
                    wish_cb,
                    emoji_key="done" if wish.is_fulfilled else "active",
                )
            ]
        )
    if wishlist_id:
        if total_wishes:
            rows.append(
                [
                    _btn(
                        ft.BTN_SELECT_MODE,
                        FolderCD(
                            action="wl_sel_open",
                            folder_id=folder.id,
                            wishlist_id=wishlist_id,
                        ).pack(),
                        emoji_key="selected",
                    )
                ]
            )
            rows.append(
                [
                    _btn(
                        ft.BTN_PICK_FOLDER.format(count=total_wishes),
                        FolderCD(
                            action="pick_folder",
                            folder_id=folder.id,
                            wishlist_id=wishlist_id,
                        ).pack(),
                        style="success",
                        emoji_key="selected",
                    )
                ]
            )
    else:
        rows.append(
            [
                _btn(
                    ft.BTN_ADD_WISHES,
                    FolderCD(action="add_open", folder_id=folder.id).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
        if total_wishes:
            rows.append(
                [
                    _btn(
                        ft.BTN_SELECT_MODE,
                        FolderCD(action="sel_open", folder_id=folder.id).pack(),
                        emoji_key="selected",
                    )
                ]
            )
        rows.append(
            [
                _btn(
                    ft.BTN_FOLDER_SETTINGS,
                    FolderCD(action="settings", folder_id=folder.id).pack(),
                    emoji_key="settings",
                )
            ]
        )
    rows.append(
        _nav_row(
            ft.BTN_BACK_TO_FOLDERS,
            FolderCD(action="list", wishlist_id=wishlist_id).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="view",
            folder_id=folder.id,
            wishlist_id=wishlist_id,
            page=page - 1,
        ).pack(),
        next_cb=FolderCD(
            action="view",
            folder_id=folder.id,
            wishlist_id=wishlist_id,
            page=page + 1,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_folder_select(
    folder_id: int,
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
                    FolderCD(
                        action="sel_tg",
                        folder_id=folder_id,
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
                FolderCD(action="sel_all", folder_id=folder_id, page=page).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                FolderCD(action="sel_open", folder_id=folder_id).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)
    if selected_ids:
        rows.append(
            [
                _btn(
                    ft.BTN_REMOVE_SELECTED.format(count=len(selected_ids)),
                    FolderCD(action="sel_rm", folder_id=folder_id).pack(),
                    style="danger",
                    emoji_key="remove",
                )
            ]
        )
    rows.append(
        _nav_row(
            ft.BTN_BACK_TO_FOLDER, FolderCD(action="view", folder_id=folder_id).pack()
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="sel_pg", folder_id=folder_id, page=page - 1
        ).pack(),
        next_cb=FolderCD(
            action="sel_pg", folder_id=folder_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_folder_wl_select(
    folder_id: int,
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
                    FolderCD(
                        action="wl_sel_tg",
                        folder_id=folder_id,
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
                FolderCD(
                    action="wl_sel_all",
                    folder_id=folder_id,
                    wishlist_id=wishlist_id,
                    page=page,
                ).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                FolderCD(
                    action="wl_sel_open",
                    folder_id=folder_id,
                    wishlist_id=wishlist_id,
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
                    texts.BTN_PICK_CONFIRM.format(count=len(selected_ids)),
                    FolderCD(
                        action="wl_sel_ok",
                        folder_id=folder_id,
                        wishlist_id=wishlist_id,
                    ).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
    rows.append(
        _nav_row(
            ft.BTN_BACK_TO_FOLDER,
            FolderCD(
                action="view", folder_id=folder_id, wishlist_id=wishlist_id
            ).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="wl_sel_pg",
            folder_id=folder_id,
            wishlist_id=wishlist_id,
            page=page - 1,
        ).pack(),
        next_cb=FolderCD(
            action="wl_sel_pg",
            folder_id=folder_id,
            wishlist_id=wishlist_id,
            page=page + 1,
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_add_pick(
    folder_id: int,
    wishes: Sequence[Wish],
    selected_ids: Collection[int],
    total_available: int,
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
                    FolderCD(
                        action="add_toggle",
                        folder_id=folder_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="selected" if wish.id in selected_ids else "unselected",
                )
            ]
        )
    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total_available:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total_available),
                FolderCD(action="add_all", folder_id=folder_id, page=page).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                FolderCD(action="add_open", folder_id=folder_id).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)
    if selected_ids:
        rows.append(
            [
                _btn(
                    texts.BTN_PICK_CONFIRM.format(count=len(selected_ids)),
                    FolderCD(action="add_confirm", folder_id=folder_id).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
    rows.append(
        [
            _btn(
                texts.BTN_NEW_WISH,
                FolderCD(action="add_new", folder_id=folder_id).pack(),
                style=None if selected_ids else "success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        _nav_row(
            ft.BTN_BACK_TO_FOLDER, FolderCD(action="view", folder_id=folder_id).pack()
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="add_page", folder_id=folder_id, page=page - 1
        ).pack(),
        next_cb=FolderCD(
            action="add_page", folder_id=folder_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_folder_settings(folder_id: int, wishes_count: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                ft.BTN_RENAME_FOLDER,
                FolderCD(action="rename", folder_id=folder_id).pack(),
                emoji_key="edit",
            )
        ]
    ]
    if wishes_count:
        rows.append(
            [
                _btn(
                    ft.BTN_EDIT_FOLDER_WISHES,
                    FolderCD(action="edit", folder_id=folder_id).pack(),
                    emoji_key="remove",
                )
            ]
        )
    rows.append(
        [
            _btn(
                ft.BTN_DELETE_FOLDER,
                FolderCD(action="delete_ask", folder_id=folder_id).pack(),
                emoji_key="delete",
            )
        ]
    )
    rows.append(
        _nav_row(
            ft.BTN_BACK_TO_FOLDER, FolderCD(action="view", folder_id=folder_id).pack()
        )
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_folder_unlink(
    folder_id: int,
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
                    FolderCD(
                        action="unlink",
                        folder_id=folder_id,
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
                    ft.BTN_SELECT_MODE,
                    FolderCD(action="sel_open", folder_id=folder_id).pack(),
                    emoji_key="selected",
                )
            ]
        )
    rows.append(
        [
            _btn(
                texts.BTN_DONE_REORDER,
                FolderCD(action="settings", folder_id=folder_id).pack(),
                style="success",
                emoji_key="done",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(action="edit", folder_id=folder_id, page=page - 1).pack(),
        next_cb=FolderCD(action="edit", folder_id=folder_id, page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_delete_confirm(folder_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    ft.BTN_CONFIRM_DELETE_FOLDER,
                    FolderCD(action="delete_yes", folder_id=folder_id).pack(),
                    style="danger",
                    emoji_key="delete",
                )
            ],
            [
                _btn(
                    texts.BTN_CANCEL,
                    FolderCD(action="settings", folder_id=folder_id).pack(),
                    emoji_key="cancel",
                )
            ],
        ]
    )


def kb_choose_folder(
    folders: Sequence[WishFolder],
    page: int,
    total_pages: int,
    offset: int,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, folder in enumerate(folders, start=offset + 1):
        rows.append(
            [
                _btn(
                    f"{idx}. {_short(folder.title)} ({len(folder.items)})",
                    FolderCD(action="put", folder_id=folder.id).pack(),
                    emoji_key="list",
                )
            ]
        )
    rows.append(
        [
            _btn(
                ft.BTN_NEW_FOLDER,
                FolderCD(action="new").pack(),
                style="success",
                emoji_key="add",
            )
        ]
    )
    rows.append(
        [
            _btn(
                texts.BTN_CANCEL,
                FolderCD(action="cancel_flow").pack(),
                emoji_key="cancel",
            )
        ]
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(action="choose", page=page - 1).pack(),
        next_cb=FolderCD(action="choose", page=page + 1).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_cancel(action: str = "cancel_flow", folder_id: int = 0) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    texts.BTN_CANCEL,
                    FolderCD(action=action, folder_id=folder_id).pack(),
                    emoji_key="cancel",
                )
            ]
        ]
    )


def kb_scope_pick(
    wishlist_id: int,
    wishes: Sequence[Wish],
    selected_ids: Collection[int],
    total_wishes: int,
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
                    FolderCD(
                        action="wl_toggle",
                        wishlist_id=wishlist_id,
                        wish_id=wish.id,
                        page=page,
                    ).pack(),
                    emoji_key="selected" if wish.id in selected_ids else "unselected",
                )
            ]
        )
    bulk_row: list[InlineKeyboardButton] = []
    if len(selected_ids) < total_wishes:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_ALL.format(count=total_wishes),
                FolderCD(
                    action="wl_all", wishlist_id=wishlist_id, page=page
                ).pack(),
                emoji_key="selected",
            )
        )
    if selected_ids:
        bulk_row.append(
            _btn(
                texts.BTN_PICK_CLEAR,
                FolderCD(action="wl_group", wishlist_id=wishlist_id).pack(),
                emoji_key="cancel",
            )
        )
    if bulk_row:
        rows.append(bulk_row)
    if selected_ids:
        rows.append(
            [
                _btn(
                    ft.BTN_NEXT_COUNT.format(count=len(selected_ids)),
                    FolderCD(action="wl_next", wishlist_id=wishlist_id).pack(),
                    style="success",
                    emoji_key="add",
                )
            ]
        )
    rows.append(
        _nav_row(
            texts.BTN_BACK_TO_WISHLIST,
            FolderCD(action="cancel_scope", wishlist_id=wishlist_id).pack(),
        )
    )
    pag = _pagination_row(
        page=page,
        total_pages=total_pages,
        prev_cb=FolderCD(
            action="wl_page", wishlist_id=wishlist_id, page=page - 1
        ).pack(),
        next_cb=FolderCD(
            action="wl_page", wishlist_id=wishlist_id, page=page + 1
        ).pack(),
    )
    if pag:
        rows.append(pag)
    return InlineKeyboardMarkup(inline_keyboard=rows)
