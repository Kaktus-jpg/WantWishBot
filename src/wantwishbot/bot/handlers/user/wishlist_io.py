from __future__ import annotations

from contextlib import suppress
import html
import io

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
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
    parse_wishlist_zip,
)

router = Router(name="user_wishlist_io")

_MAX_IMPORT_BYTES = 5 * 1024 * 1024

_IMPORT_ASK_TEXT = (
    f"{texts.em('add')} <b>Импорт вишлиста</b>\n\n"
    "Отправьте файл в формате <code>.md</code>, <code>.html</code>, "
    "<code>.json</code>, <code>.txt</code> или <code>.zip</code>-архив "
    "с несколькими файлами разных форматов.\n"
    "Бот создаст новые вишлисты с желаниями, характеристиками и папками."
)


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


async def _open_export_pick(
    target: Message | CallbackQuery,
    db_user: User,
    page: int = 1,
) -> bool:
    wls = await get_user_wishlists(db_user.id)
    if not wls:
        if isinstance(target, CallbackQuery):
            await target.answer("У вас пока нет вишлистов.", show_alert=True)
        else:
            await target.answer("У вас пока нет вишлистов.")
        return False
    page_items, safe_page, total_pages = paginate(wls, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = (
        f"{texts.em('share')} <b>Экспорт вишлиста</b>\n\n"
        "Выберите вишлист, который хотите выгрузить в файл:"
    )
    await smart_edit_or_send(
        target,
        text,
        reply_markup=kb_export_choose_wishlist(
            page_items, safe_page, total_pages, offset
        ),
    )
    return True


@router.message(Command("export"))
async def cmd_export(message: Message, db_user: User) -> None:
    await _open_export_pick(message, db_user, page=1)


@router.message(Command("import"))
async def cmd_import(message: Message, state: FSMContext) -> None:
    await state.set_state(ImportWishlistState.waiting_file)
    await message.answer(_IMPORT_ASK_TEXT, reply_markup=kb_import_wait())


@router.callback_query(IoCD.filter(F.action == "exp_pick"))
async def cb_export_pick(
    callback: CallbackQuery,
    callback_data: IoCD,
    db_user: User,
) -> None:
    if await _open_export_pick(callback, db_user, page=callback_data.page):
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
    await smart_edit_or_send(callback, _IMPORT_ASK_TEXT, reply_markup=kb_import_wait())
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
            "Файл слишком большой (максимум 5 МБ).",
            reply_markup=kb_import_wait(),
        )
        return

    buf = io.BytesIO()
    await bot.download(doc, destination=buf)
    filename = doc.file_name or "wishlist.md"
    raw = buf.getvalue()

    try:
        if filename.lower().endswith(".zip"):
            parsed_list = parse_wishlist_zip(raw)
        else:
            single = parse_wishlist_file(filename, raw)
            has_items = bool(single.wishes) or any(
                s.wishes for s in single.sections
            )
            parsed_list = [single] if has_items else []
    except Exception as exc:
        await message.answer(
            f"Не удалось прочитать файл: {html.escape(str(exc))}",
            reply_markup=kb_import_wait(),
        )
        return

    if not parsed_list:
        await message.answer(
            "В файле не найдено ни одного желания.",
            reply_markup=kb_import_wait(),
        )
        return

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

    total_wishes = 0
    total_sections = 0
    reused_count = 0
    created_wls = []

    for parsed in parsed_list:
        wl = await create_wishlist(db_user.id, parsed.title)
        created_wls.append(wl)

        async def _save_wish(item: ExportedWish, wl_id: int = wl.id) -> int:
            nonlocal reused_count, total_wishes
            total_wishes += 1
            flds = [(f.name, f.value) for f in item.fields]
            sig = _wish_signature(item.title, item.is_fulfilled, flds)
            existing_id = existing_map.get(sig)
            if existing_id is not None:
                await add_wish_to_wishlist(wl_id, existing_id)
                reused_count += 1
                return existing_id

            wish = await create_wish(db_user.id, item.title, wishlist_id=wl_id)
            if flds:
                await add_wish_fields_bulk(wish.id, db_user.id, flds)
            if item.is_fulfilled:
                await toggle_wish_fulfilled(wish.id, db_user.id)
            existing_map[sig] = wish.id
            return wish.id

        for sec in parsed.sections:
            created_sec = await create_section(wl.id, db_user.id, sec.title)
            total_sections += 1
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
    if len(created_wls) == 1:
        wl = created_wls[0]
        await message.answer(
            f"{texts.em('done')} Вишлист <b>{html.escape(wl.title)}</b> импортирован!\n"
            f"Желаний: <b>{total_wishes}</b>{reused_note}, "
            f"папок: <b>{total_sections}</b>."
        )
        await render_wishlist_view(message, db_user, state, wl.id, page=1)
    else:
        await message.answer(
            f"{texts.em('done')} Импортировано вишлистов: <b>{len(created_wls)}</b>!\n"
            f"Желаний: <b>{total_wishes}</b>{reused_note}, "
            f"папок: <b>{total_sections}</b>."
        )
        await render_wishlists_list(message, db_user, state, page=1)


@router.message(ImportWishlistState.waiting_file)
async def process_import_invalid(message: Message) -> None:
    await message.answer(
        "Пожалуйста, отправьте файл документом (.md, .html, .json, .txt или .zip).",
        reply_markup=kb_import_wait(),
    )
