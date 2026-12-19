from __future__ import annotations

from secrets import token_hex

from aiogram import F, Router
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from wantwishbot.bot.database.models import User, Wish
from wantwishbot.bot.database.requests import (
    delete_wish,
    get_user_wishes,
    toggle_wish_fulfilled,
)
from wantwishbot.bot.handlers.user.wish_folders import (
    start_fields_flow,
    start_group_flow,
)
from wantwishbot.bot.handlers.user.wishes import render_wishes_list
from wantwishbot.bot.keyboards.builders import _btn, _pagination_row
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import folder_texts as ft
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send

router = Router(name="wish_selection")


class Selection(StatesGroup):
    picking = State()


class PickCD(CallbackData, prefix="wpick"):
    token: str
    action: str
    page: int
    wish_id: int = 0


def _button(label: str, token: str, action: str, page: int, wish_id: int = 0) -> InlineKeyboardButton:
    return InlineKeyboardButton(
        text=label,
        callback_data=PickCD(token=token, action=action, page=page, wish_id=wish_id).pack(),
    )


def _action(
    label: str,
    token: str,
    action: str,
    page: int,
    emoji_key: str,
    style: str | None = None,
) -> InlineKeyboardButton:
    return _btn(
        label,
        PickCD(token=token, action=action, page=page).pack(),
        style=style,
        emoji_key=emoji_key,
    )


async def _show(callback: CallbackQuery | Message, state: FSMContext, wishes: list[Wish], selected: set[int], page: int) -> None:
    items, safe_page, total_pages = paginate(wishes, page, ITEMS_PER_PAGE)
    token = token_hex(6)
    await state.set_data({"token": token, "selected": sorted(selected), "confirming": False})
    rows = []
    for wish in items:
        mark = "selected" if wish.id in selected else "unselected"
        rows.append(
            [
                _btn(
                    wish.title,
                    PickCD(
                        token=token, action="toggle", page=safe_page, wish_id=wish.id
                    ).pack(),
                    emoji_key=mark,
                )
            ]
        )
    nav = _pagination_row(
        page=safe_page,
        total_pages=total_pages,
        prev_cb=PickCD(token=token, action="page", page=safe_page - 1).pack(),
        next_cb=PickCD(token=token, action="page", page=safe_page + 1).pack(),
    )
    if nav:
        rows.append(nav)
    if len(selected) < len(wishes):
        rows.append(
            [
                _action(
                    texts.BTN_PICK_ALL.format(count=len(wishes)),
                    token,
                    "all",
                    safe_page,
                    "selected",
                )
            ]
        )
    if selected:
        rows.extend([
            [_action(ft.BTN_GROUP_SELECTED, token, "folder", safe_page, "group")],
            [_action(ft.BTN_FIELDS_SELECTED, token, "fields", safe_page, "fields")],
            [_action("Отметить выбранные исполненными", token, "done", safe_page, "done")],
            [_action("Вернуть выбранные в активные", token, "active", safe_page, "refresh")],
            [
                _action(
                    f"Удалить выбранные ({len(selected)})",
                    token,
                    "delete",
                    safe_page,
                    "delete",
                    style="danger",
                )
            ],
            [_action("Сбросить выбор", token, "clear", safe_page, "cancel")],
        ])
    rows.append([_action(texts.BTN_BACK, token, "back", safe_page, "back")])
    await smart_edit_or_send(
        callback,
        texts.WISHES_SELECT_TEXT.format(count=len(selected), total=len(wishes)),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


@router.callback_query(MenuCD.filter(F.action == "wishes_pick"))
async def open_selection(callback: CallbackQuery, callback_data: MenuCD, db_user: User, state: FSMContext) -> None:
    wishes = await get_user_wishes(db_user.id)
    if not wishes:
        await callback.answer(texts.WISHES_BULK_NOTHING, show_alert=True)
        return
    await state.set_state(Selection.picking)
    await _show(callback, state, wishes, set(), callback_data.page)
    await callback.answer()


async def open_selection_all(
    target: CallbackQuery | Message, db_user: User, state: FSMContext, page: int
) -> None:
    """Открывает ручной выбор, где сразу отмечены все желания."""
    wishes = await get_user_wishes(db_user.id)
    if not wishes:
        if isinstance(target, CallbackQuery):
            await target.answer(texts.WISHES_BULK_NOTHING, show_alert=True)
        else:
            await target.answer(texts.WISHES_BULK_NOTHING)
        return
    await state.set_state(Selection.picking)
    await _show(target, state, wishes, {w.id for w in wishes}, page)
    if isinstance(target, CallbackQuery):
        await target.answer()


@router.callback_query(PickCD.filter())
async def handle_selection(callback: CallbackQuery, callback_data: PickCD, db_user: User, state: FSMContext) -> None:
    data = await state.get_data()
    if await state.get_state() != Selection.picking.state or data.get("token") != callback_data.token:
        await callback.answer("Этот экран устарел. Откройте «Выбрать» заново.")
        return
    action, page = callback_data.action, callback_data.page
    if action == "back":
        await state.clear()
        await render_wishes_list(callback, db_user, state, page=page)
        await callback.answer()
        return
    wishes = await get_user_wishes(db_user.id)
    owned = {wish.id: wish for wish in wishes}
    selected = set(data["selected"]).intersection(owned)
    if not wishes:
        await state.clear()
        await render_wishes_list(callback, db_user, state, page=1)
        await callback.answer(texts.WISHES_BULK_NOTHING, show_alert=True)
        return
    if action == "toggle" and callback_data.wish_id in owned:
        selected.symmetric_difference_update({callback_data.wish_id})
    elif action == "all":
        selected = set(owned)
    elif action == "clear":
        selected.clear()
    elif action in {"folder", "fields"} and selected:
        if action == "folder":
            await start_group_flow(
                callback, db_user, state, sorted(selected), page=page
            )
        else:
            await start_fields_flow(callback, state, sorted(selected), page=page)
        await callback.answer()
        return
    elif action == "delete" and selected:
        token = token_hex(6)
        await state.set_data({"token": token, "selected": sorted(selected), "confirming": True})
        await smart_edit_or_send(
            callback,
            f"Удалить выбранные желания ({len(selected)})? Они исчезнут и из вишлистов. Это действие нельзя отменить.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [
                    _action(
                        f"Да, удалить ({len(selected)})",
                        token,
                        "confirm",
                        page,
                        "delete",
                        style="danger",
                    )
                ],
                [
                    _action(texts.BTN_BACK, token, "page", page, "back"),
                    _btn(
                        texts.BTN_MAIN_MENU,
                        MenuCD(action="main").pack(),
                        emoji_key="home",
                    ),
                ],
            ]),
        )
        await callback.answer()
        return
    elif action == "confirm" and data.get("confirming"):
        await state.clear()
        deleted = 0
        for wish_id in sorted(selected):
            if await delete_wish(wish_id, db_user.id) is not None:
                deleted += 1
        await render_wishes_list(callback, db_user, state, page=page)
        await callback.answer(texts.WISHES_BULK_DELETED.format(count=deleted), show_alert=True)
        return
    elif action in {"done", "active"}:
        fulfilled = action == "done"
        changed = 0
        for wish_id in sorted(selected):
            if (
                owned[wish_id].is_fulfilled != fulfilled
                and await toggle_wish_fulfilled(wish_id, db_user.id) is not None
            ):
                changed += 1
        await _show(callback, state, wishes, selected, page)
        result = texts.WISHES_BULK_MARKED_DONE if fulfilled else texts.WISHES_BULK_MARKED_ACTIVE
        await callback.answer(result.format(count=changed))
        return
    await _show(callback, state, wishes, selected, page)
    await callback.answer()
