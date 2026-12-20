from __future__ import annotations

import contextlib
import html
import re

from aiogram import Bot, F, Router
from aiogram.filters import StateFilter
from aiogram.filters.callback_data import CallbackData
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from wantwishbot.bot.database.models import User
from wantwishbot.bot.handlers.user.wishlists import (
    render_wishlist_reorder,
    render_wishlist_view,
    render_wishlists_reorder,
)
from wantwishbot.bot.keyboards.builders import _btn, kb_back_to_wishlist
from wantwishbot.bot.keyboards.callbacks import MenuCD
from wantwishbot.bot.misc import texts
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import parse_quick_wishes, smart_edit_or_send
from wantwishbot.db.repositories.wishes import create_wish, create_wishes_bulk
from wantwishbot.db.repositories.wishlist_sections import move_section_to
from wantwishbot.db.repositories.wishlists import (
    add_wish_to_wishlist,
    create_wishlist,
    get_user_wishlists,
    get_wishlist_by_id,
    move_user_wishlist_to,
    move_wishlist_item_to,
)

router = Router(name="user_quick_start")

_REORDER_PAIR_RE = re.compile(r"^\s*(\d+)\s*(?:->|[-:\s]+)\s*(\d+)\s*$")
_SECTION_PAIR_RE = re.compile(
    r"^\s*(?:п|папк\w*|f)\s*(\d+)\s*(?:->|[-:\s]+)\s*(\d+)\s*$",
    re.IGNORECASE,
)


class QuickStartState(StatesGroup):
    choosing_type = State()
    choosing_target = State()
    waiting_wl_title = State()
    confirm_wl_create = State()


class QuickCD(CallbackData, prefix="qs"):
    action: str
    kind: str = ""
    wishlist_id: int = 0


def _next_default_wl_title(existing_titles: set[str]) -> str:
    idx = 1
    while f"Мой Вишлист №{idx}" in existing_titles:
        idx += 1
    return f"Мой Вишлист №{idx}"


async def _show_share_menu(
    target: Message | CallbackQuery,
    bot: Bot,
    wishlist_id: int,
    title: str,
    share_token: str,
) -> None:
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=wl_{share_token}"
    text = texts.WISHLIST_SHARE_TEXT.format(title=html.escape(title), link=link)
    await smart_edit_or_send(
        target,
        text,
        reply_markup=kb_back_to_wishlist(
            wishlist_id, share_title=title, share_link=link
        ),
    )


async def _save_wishes_to_wishlist(
    owner_id: int, wishlist_id: int, kind: str, raw_text: str, raw_html: str
) -> int:
    wish_ids: list[int] = []
    if kind == "wishes":
        parsed = parse_quick_wishes(raw_html) if "\n" in raw_html else None
        if parsed:
            created = await create_wishes_bulk(owner_id=owner_id, items=parsed)
            wish_ids = [w.id for w in created]
        else:
            lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
            for line in lines:
                w = await create_wish(owner_id=owner_id, title=line[:150])
                wish_ids.append(w.id)
    else:
        w = await create_wish(owner_id=owner_id, title=raw_text[:150])
        wish_ids = [w.id]
    added = 0
    for wid in wish_ids:
        if await add_wish_to_wishlist(wishlist_id, wid):
            added += 1
    return added


@router.message(MenuState.wishlists_reorder, F.text)
async def reorder_wishlists_by_number(
    message: Message, db_user: User, state: FSMContext
) -> None:
    m = _REORDER_PAIR_RE.match(message.text or "")
    if not m:
        await message.answer(
            "Чтобы переставить вишлист, отправьте два числа через пробел — "
            "например <code>3 1</code> (поставить №3 на 1-е место)."
        )
        return
    src, dst = int(m.group(1)), int(m.group(2))
    moved = await move_user_wishlist_to(db_user.id, src, dst)
    if not moved:
        await message.answer("Не удалось переставить: проверьте номера.")
    await render_wishlists_reorder(message, db_user, state, page=1)


@router.message(MenuState.wishlist_reorder, F.text)
async def reorder_wishlist_items_by_number(
    message: Message, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    wl_id: int = data.get("reorder_wishlist_id", 0)
    if not wl_id:
        return
    text = message.text or ""
    folder_match = _SECTION_PAIR_RE.match(text)
    if folder_match:
        src, dst = int(folder_match.group(1)), int(folder_match.group(2))
        moved = await move_section_to(wl_id, db_user.id, src, dst)
        if not moved:
            await message.answer("Не удалось переставить папку: проверьте номера.")
        await render_wishlist_reorder(message, db_user, state, wl_id, page=1)
        return
    m = _REORDER_PAIR_RE.match(text)
    if not m:
        await message.answer(
            "Чтобы переставить желание, отправьте два числа через пробел — "
            "например <code>5 1</code> (поставить №5 на 1-е место).\n"
            "Для папки добавьте «п» — например <code>п2 1</code>."
        )
        return
    src, dst = int(m.group(1)), int(m.group(2))
    moved = await move_wishlist_item_to(wl_id, src, dst)
    if not moved:
        await message.answer("Не удалось переставить: проверьте номера.")
    await render_wishlist_reorder(message, db_user, state, wl_id, page=1)


@router.message(
    StateFilter(None, MenuState.main), F.text, ~F.text.startswith("/")
)
async def quick_start_entry(
    message: Message, db_user: User, state: FSMContext
) -> None:
    raw_text = (message.text or "").strip()
    raw_html = (message.html_text or "").strip()
    if not raw_text:
        return
    await state.set_state(QuickStartState.choosing_type)
    await state.update_data(qs_text=raw_text, qs_html=raw_html)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                _btn(
                    "Несколько желаний",
                    QuickCD(action="type", kind="wishes").pack(),
                    style="primary",
                    emoji_key="list",
                )
            ],
            [
                _btn(
                    "Название вишлиста",
                    QuickCD(action="type", kind="wl").pack(),
                    emoji_key="wishlist",
                )
            ],
            [
                _btn(
                    "Одно желание",
                    QuickCD(action="type", kind="wish").pack(),
                    emoji_key="wish",
                )
            ],
            [
                _btn(
                    "Ничего",
                    QuickCD(action="dismiss").pack(),
                    emoji_key="cancel",
                ),
                _btn(
                    texts.BTN_MAIN_MENU,
                    MenuCD(action="main").pack(),
                    emoji_key="home",
                ),
            ],
        ]
    )
    await message.answer(
        f"{texts.em('bolt')} <b>Быстрый старт</b>\n\n"
        "Что именно вы отправили?",
        reply_markup=kb,
    )


@router.callback_query(QuickCD.filter(F.action == "dismiss"))
async def cb_qs_dismiss(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if isinstance(callback.message, Message):
        with contextlib.suppress(Exception):
            await callback.message.delete()
    await callback.answer()


@router.callback_query(QuickCD.filter(F.action == "type"))
async def cb_qs_type(
    callback: CallbackQuery,
    callback_data: QuickCD,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    raw_text: str = data.get("qs_text", "")
    if not raw_text:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    kind = callback_data.kind
    wishlists = await get_user_wishlists(db_user.id)

    if kind == "wl":
        target_lower = raw_text.strip().lower()
        found = next(
            (w for w in wishlists if w.title.strip().lower() == target_lower), None
        )
        if found is not None:
            await state.clear()
            await render_wishlist_view(callback, db_user, state, found.id, page=1)
            await callback.answer()
            return
        await state.set_state(QuickStartState.confirm_wl_create)
        title = raw_text[:100]
        await state.update_data(qs_wl_title=title)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    _btn(
                        "Создать вишлист",
                        QuickCD(action="confirm_wl").pack(),
                        style="success",
                        emoji_key="add",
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
        await smart_edit_or_send(
            callback,
            f"{texts.em('wishlist')} Вишлиста <b>«{html.escape(title)}»</b> пока нет.\n\n"
            "Создать новый вишлист с этим названием?",
            reply_markup=kb,
        )
        await callback.answer()
        return

    default_title = _next_default_wl_title({w.title for w in wishlists})
    await state.set_state(QuickStartState.choosing_target)
    await state.update_data(qs_kind=kind, qs_default_title=default_title)
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                f"Создать «{default_title}»",
                QuickCD(action="create_def").pack(),
                style="success",
                emoji_key="add",
            )
        ],
        [
            _btn(
                "Задать своё название вишлиста",
                QuickCD(action="ask_title").pack(),
                emoji_key="edit",
            )
        ],
    ]
    if wishlists:
        rows.append(
            [
                _btn(
                    "Добавить в существующий вишлист",
                    QuickCD(action="pick_wl").pack(),
                    emoji_key="wishlist",
                )
            ]
        )
    rows.append(
        [_btn(texts.BTN_MAIN_MENU, MenuCD(action="main").pack(), emoji_key="home")]
    )
    await smart_edit_or_send(
        callback,
        f"{texts.em('bolt')} <b>Куда добавить?</b>\n\n"
        f"Могу создать новый вишлист <b>«{html.escape(default_title)}»</b>, "
        "задать ему другое название или добавить в уже существующий.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


@router.callback_query(QuickCD.filter(F.action == "confirm_wl"))
async def cb_qs_confirm_wl(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    data = await state.get_data()
    title: str = data.get("qs_wl_title", "").strip()
    if not title:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    wl = await create_wishlist(db_user.id, title)
    await state.clear()
    await render_wishlist_view(callback, db_user, state, wl.id, page=1)
    await callback.answer()


@router.callback_query(QuickCD.filter(F.action == "create_def"))
async def cb_qs_create_default(
    callback: CallbackQuery, db_user: User, state: FSMContext, bot: Bot
) -> None:
    data = await state.get_data()
    title: str = data.get("qs_default_title", "Мой Вишлист №1")
    kind: str = data.get("qs_kind", "wish")
    raw_text: str = data.get("qs_text", "")
    raw_html: str = data.get("qs_html", raw_text)
    wl = await create_wishlist(db_user.id, title)
    await _save_wishes_to_wishlist(db_user.id, wl.id, kind, raw_text, raw_html)
    await state.clear()
    await _show_share_menu(callback, bot, wl.id, wl.title, wl.share_token)
    await callback.answer()


@router.callback_query(QuickCD.filter(F.action == "ask_title"))
async def cb_qs_ask_title(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(QuickStartState.waiting_wl_title)
    await smart_edit_or_send(
        callback,
        texts.WISHLIST_ASK_TITLE,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    _btn(
                        texts.BTN_MAIN_MENU,
                        MenuCD(action="main").pack(),
                        emoji_key="home",
                    )
                ]
            ]
        ),
    )
    await callback.answer()


@router.message(QuickStartState.waiting_wl_title, F.text)
async def process_qs_wl_title(
    message: Message, db_user: User, state: FSMContext, bot: Bot
) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 100:
        await message.answer(texts.WISHLIST_TITLE_TOO_LONG)
        return
    data = await state.get_data()
    kind: str = data.get("qs_kind", "wish")
    raw_text: str = data.get("qs_text", "")
    raw_html: str = data.get("qs_html", raw_text)
    wl = await create_wishlist(db_user.id, title)
    await _save_wishes_to_wishlist(db_user.id, wl.id, kind, raw_text, raw_html)
    await state.clear()
    await _show_share_menu(message, bot, wl.id, wl.title, wl.share_token)


@router.callback_query(QuickCD.filter(F.action == "pick_wl"))
async def cb_qs_pick_wl(
    callback: CallbackQuery, db_user: User, state: FSMContext
) -> None:
    wishlists = await get_user_wishlists(db_user.id)
    rows: list[list[InlineKeyboardButton]] = [
        [
            _btn(
                wl.title,
                QuickCD(action="put_wl", wishlist_id=wl.id).pack(),
                emoji_key="public" if wl.is_public else "private",
            )
        ]
        for wl in wishlists
    ]
    rows.append(
        [_btn(texts.BTN_MAIN_MENU, MenuCD(action="main").pack(), emoji_key="home")]
    )
    await smart_edit_or_send(
        callback,
        f"{texts.em('wishlist')} <b>Выберите вишлист:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )
    await callback.answer()


@router.callback_query(QuickCD.filter(F.action == "put_wl"))
async def cb_qs_put_wl(
    callback: CallbackQuery,
    callback_data: QuickCD,
    db_user: User,
    state: FSMContext,
    bot: Bot,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    data = await state.get_data()
    kind: str = data.get("qs_kind", "wish")
    raw_text: str = data.get("qs_text", "")
    raw_html: str = data.get("qs_html", raw_text)
    await _save_wishes_to_wishlist(db_user.id, wl.id, kind, raw_text, raw_html)
    await state.clear()
    await _show_share_menu(callback, bot, wl.id, wl.title, wl.share_token)
    await callback.answer()
