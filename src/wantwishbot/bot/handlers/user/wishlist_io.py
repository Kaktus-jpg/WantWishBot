from __future__ import annotations

from contextlib import suppress
import html
import io

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    add_wish_fields_bulk,
    add_wish_to_wishlist,
    create_wish,
    create_wishlist,
    get_user_wishes,
    get_user_wishlists,
    get_wishlist_by_id,
    get_wishlist_wishes,
    toggle_wish_fulfilled,
)
from wantwishbot.bot.handlers.user.start import show_main_menu
from wantwishbot.bot.handlers.user.wishlists import (
    render_wishlist_view,
    render_wishlists_list,
)
from wantwishbot.bot.keyboards.wishlist_io import (
    IoCD,
    kb_export_choose_wishlist,
    kb_export_file_nav,
    kb_export_format,
    kb_import_wait,
)
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send
from wantwishbot.db.repositories.wishlist_sections import (
    add_wishes_to_section,
    create_section,
    get_sections_with_wishes,
)
from wantwishbot.services.wishlist_io import (
    ExportedField,
    ExportedSection,
    ExportedWish,
    ExportedWishlist,
    export_wishlist,
    parse_wishlist_file,
)

router = Router(name="user_wishlist_io")

_MAX_IMPORT_BYTES = 2 * 1024 * 1024


class ImportWishlistState(StatesGroup):
    waiting_file = State()


def _wish_signature(
    title: str,
    is_fulfilled: bool,
    fields: list[tuple[str, str]],
) -> tuple[str, bool, tuple[tuple[str, str], ...]]:
    return (
        title.strip(),
        bool(is_fulfilled),
        tuple((n.strip(), v.strip()) for n, v in fields),
    )


@router.callback_query(IoCD.filter(F.action == "exp_pick"))
async def cb_export_pick(
    callback: CallbackQuery,
    callback_data: IoCD,
    db_user: User,
) -> None:
    wls = await get_user_wishlists(db_user.id)
    if not wls:
        await callback.answer("У вас пока нет вишлистов.", show_alert=True)
        return
    page_items, safe_page, total_pages = paginate(
        wls, callback_data.page, ITEMS_PER_PAGE
    )
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = (
        f"{texts.em('share')} <b>Экспорт вишлиста</b>\n\n"
        "Выберите вишлист, который хотите выгрузить в файл:"
    )
    await smart_edit_or_send(
        callback,
        text,
        reply_markup=kb_export_choose_wishlist(
            page_items, safe_page, total_pages, offset
        ),
    )
    await callback.answer()


@router.callback_query(IoCD.filter(F.action == "exp_fmt"))
async def cb_export_format(
    callback: CallbackQuery,
    callback_data: IoCD,
    db_user: User,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    text = (
        f"{texts.em('share')} <b>Экспорт «{html.escape(wl.title)}»</b>\n\n"
        "Выберите формат файла:"
    )
    await smart_edit_or_send(
        callback, text, reply_markup=kb_export_format(wl.id)
    )
    await callback.answer()


@router.callback_query(IoCD.filter(F.action == "exp_go"))
async def cb_export_go(
    callback: CallbackQuery,
    callback_data: IoCD,
    db_user: User,
) -> None:
    wl = await get_wishlist_by_id(callback_data.wishlist_id)
    if wl is None or wl.owner_id != db_user.id:
        await callback.answer(texts.NOT_FOUND_TEXT, show_alert=True)
        return
    all_wishes = await get_wishlist_wishes(wl.id)
    raw_sections = await get_sections_with_wishes(wl.id)
    in_sections = {w.id for _, sw in raw_sections for w in sw}

    def _to_exported(w) -> ExportedWish:
        return ExportedWish(
            title=w.title,
            is_fulfilled=w.is_fulfilled,
            fields=[ExportedField(f.name, f.value) for f in w.fields],
        )

    sections = [
        ExportedSection(
            title=sec.title,
            wishes=[_to_exported(w) for w in sw],
        )
        for sec, sw in raw_sections
    ]
    unsectioned = [_to_exported(w) for w in all_wishes if w.id not in in_sections]

    filename, payload = export_wishlist(
        ExportedWishlist(title=wl.title, wishes=unsectioned, sections=sections),
        callback_data.fmt,
    )
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(payload, filename=filename),
            caption=f"{texts.em('done')} Экспорт вишлиста <b>{html.escape(wl.title)}</b>",
            reply_markup=kb_export_file_nav(wl.id),
        )
    await callback.answer("Файл отправлен!")


@router.callback_query(IoCD.filter(F.action == "file_back"))
async def cb_export_file_back(
    callback: CallbackQuery,
    db_user: User,
    state: FSMContext,
) -> None:
    if isinstance(callback.message, Message):
        with suppress(TelegramBadRequest):
            await callback.message.edit_reply_markup(reply_markup=None)
        await render_wishlists_list(callback.message, db_user, state, page=1)
    await callback.answer()


@router.callback_query(IoCD.filter(F.action == "file_main"))
async def cb_export_file_main(
    callback: CallbackQuery,
    db_user: User,
    state: FSMContext,
) -> None:
    if isinstance(callback.message, Message):
        with suppress(TelegramBadRequest):
            await callback.message.edit_reply_markup(reply_markup=None)
        await show_main_menu(callback.message, db_user, state)
    await callback.answer()


@router.callback_query(IoCD.filter(F.action == "imp_ask"))
async def cb_import_ask(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await state.set_state(ImportWishlistState.waiting_file)
    text = (
        f"{texts.em('add')} <b>Импорт вишлиста</b>\n\n"
        "Отправьте файл в формате <code>.md</code>, <code>.html</code>, "
        "<code>.json</code> или <code>.txt</code>.\n"
        "Бот создаст новый вишлист с желаниями, характеристиками и папками."
    )
    await smart_edit_or_send(callback, text, reply_markup=kb_import_wait())
    await callback.answer()


@router.message(ImportWishlistState.waiting_file, F.document)
async def process_import_file(
    message: Message,
    db_user: User,
    state: FSMContext,
    bot: Bot,
) -> None:
    doc = message.document
    assert doc is not None
    if doc.file_size and doc.file_size > _MAX_IMPORT_BYTES:
        await message.answer(
            "Файл слишком большой (максимум 2 МБ).",
            reply_markup=kb_import_wait(),
        )
        return

    buf = io.BytesIO()
    await bot.download(doc, destination=buf)
    filename = doc.file_name or "wishlist.md"
    try:
        parsed = parse_wishlist_file(filename, buf.getvalue())
    except Exception as exc:
        await message.answer(
            f"Не удалось прочитать файл: {html.escape(str(exc))}",
            reply_markup=kb_import_wait(),
        )
        return

    total_wishes = len(parsed.wishes) + sum(len(s.wishes) for s in parsed.sections)
    if total_wishes == 0:
        await message.answer(
            "В файле не найдено ни одного желания.",
            reply_markup=kb_import_wait(),
        )
        return

    wl = await create_wishlist(db_user.id, parsed.title)
    existing_wishes = await get_user_wishes(db_user.id)
    existing_map: dict[
        tuple[str, bool, tuple[tuple[str, str], ...]], int
    ] = {}
    for w in existing_wishes:
        sig = _wish_signature(
            w.title,
            w.is_fulfilled,
            [(f.name, f.value) for f in w.fields],
        )
        existing_map.setdefault(sig, w.id)

    reused_count = 0

    async def _save_wish(item: ExportedWish) -> int:
        nonlocal reused_count
        flds = [(f.name, f.value) for f in item.fields]
        sig = _wish_signature(item.title, item.is_fulfilled, flds)
        existing_id = existing_map.get(sig)
        if existing_id is not None:
            await add_wish_to_wishlist(wl.id, existing_id)
            reused_count += 1
            return existing_id

        wish = await create_wish(db_user.id, item.title, wishlist_id=wl.id)
        if flds:
            await add_wish_fields_bulk(wish.id, db_user.id, flds)
        if item.is_fulfilled:
            await toggle_wish_fulfilled(wish.id, db_user.id)
        existing_map[sig] = wish.id
        return wish.id

    for sec in parsed.sections:
        created_sec = await create_section(wl.id, db_user.id, sec.title)
        wish_ids = [await _save_wish(w) for w in sec.wishes]
        if created_sec is not None and wish_ids:
            await add_wishes_to_section(created_sec.id, db_user.id, wish_ids)

    for w in parsed.wishes:
        await _save_wish(w)

    await state.clear()
    reused_note = (
        f" (из них переиспользовано существующих: <b>{reused_count}</b>)"
        if reused_count
        else ""
    )
    await message.answer(
        f"{texts.em('done')} Вишлист <b>{html.escape(wl.title)}</b> импортирован!\n"
        f"Желаний: <b>{total_wishes}</b>{reused_note}, "
        f"папок: <b>{len(parsed.sections)}</b>."
    )
    await render_wishlist_view(message, db_user, state, wl.id, page=1)


@router.message(ImportWishlistState.waiting_file)
async def process_import_invalid(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте файл документом (.md, .html, .json или .txt).",
        reply_markup=kb_import_wait(),
    )
