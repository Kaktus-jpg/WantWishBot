from __future__ import annotations

import html
import io
import zipfile

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from wantwishbot.bot.database.models import User
from wantwishbot.bot.database.requests import (
    delete_wishlist,
    get_user_wishlists,
    get_wishlist_wishes,
    toggle_wishlist_public,
)
from wantwishbot.bot.handlers.user.wishlists import render_wishlists_list
from wantwishbot.bot.keyboards.wishlist_io import kb_export_file_nav
from wantwishbot.bot.keyboards.wishlist_selection import (
    WlSelCD,
    kb_wishlists_bulk_delete_confirm,
    kb_wishlists_bulk_export_fmt,
    kb_wishlists_select,
)
from wantwishbot.bot.misc import texts
from wantwishbot.bot.misc.settings import ITEMS_PER_PAGE
from wantwishbot.bot.states.user_states import MenuState
from wantwishbot.bot.utils.helpers import paginate, smart_edit_or_send
from wantwishbot.db.repositories.wishlist_sections import get_sections_with_wishes
from wantwishbot.services.wishlist_io import (
    ExportedField,
    ExportedSection,
    ExportedWish,
    ExportedWishlist,
    export_wishlist,
)

router = Router(name="user_wishlist_selection")


async def _render_selection(
    target: Message | CallbackQuery,
    db_user: User,
    state: FSMContext,
    page: int = 1,
    reset: bool = False,
) -> None:
    all_wls = await get_user_wishlists(db_user.id)
    if not all_wls:
        await state.update_data(wl_selected=[])
        await render_wishlists_list(target, db_user, state, page=1)
        return

    data = await state.get_data()
    valid_ids = {wl.id for wl in all_wls}
    stored: list[int] = [] if reset else list(data.get("wl_selected", []))
    selected = [wid for wid in stored if wid in valid_ids]
    await state.set_state(MenuState.wishlists)
    await state.update_data(wl_selected=selected)

    page_items, safe_page, total_pages = paginate(all_wls, page, ITEMS_PER_PAGE)
    offset = (safe_page - 1) * ITEMS_PER_PAGE
    text = (
        f"{texts.em('selected')} <b>Выбор вишлистов</b>\n\n"
        f"Выбрано: <b>{len(selected)}</b> из <b>{len(all_wls)}</b>.\n"
        "Отметьте нужные вишлисты и выберите действие:"
    )
    kb = kb_wishlists_select(
        page_items, set(selected), len(all_wls), safe_page, total_pages, offset
    )
    await smart_edit_or_send(target, text, reply_markup=kb)


@router.message(Command("selectwishlists"))
async def cmd_selectwishlists(
    message: Message, db_user: User, state: FSMContext
) -> None:
    await _render_selection(message, db_user, state, page=1, reset=True)


@router.callback_query(WlSelCD.filter(F.action == "open"))
async def cb_wlsel_open(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await _render_selection(
        callback, db_user, state, page=callback_data.page, reset=True
    )
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action == "pg"))
async def cb_wlsel_page(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await _render_selection(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action == "tg"))
async def cb_wlsel_toggle(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected: list[int] = list(data.get("wl_selected", []))
    if callback_data.wishlist_id in selected:
        selected.remove(callback_data.wishlist_id)
    else:
        selected.append(callback_data.wishlist_id)
    await state.update_data(wl_selected=selected)
    await _render_selection(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action == "all"))
async def cb_wlsel_all(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    all_wls = await get_user_wishlists(db_user.id)
    await state.update_data(wl_selected=[wl.id for wl in all_wls])
    await _render_selection(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action == "clear"))
async def cb_wlsel_clear(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    await state.update_data(wl_selected=[])
    await _render_selection(callback, db_user, state, page=callback_data.page)
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action.in_({"pub", "priv"})))
async def cb_wlsel_visibility(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    target_public = callback_data.action == "pub"
    data = await state.get_data()
    selected = set(data.get("wl_selected", []))
    all_wls = await get_user_wishlists(db_user.id)
    changed = 0
    for wl in all_wls:
        if wl.id not in selected or wl.is_public == target_public:
            continue
        if await toggle_wishlist_public(wl.id, db_user.id) is not None:
            changed += 1
    label = "публичными" if target_public else "приватными"
    await callback.answer(
        f"Сделано {label}: {changed}", show_alert=True
    )
    await _render_selection(callback, db_user, state, page=callback_data.page)


@router.callback_query(WlSelCD.filter(F.action == "exp"))
async def cb_wlsel_export_fmt(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected = list(data.get("wl_selected", []))
    if not selected:
        await callback.answer("Сначала выберите вишлисты.", show_alert=True)
        return
    text = (
        f"{texts.em('share')} <b>Массовый экспорт ({len(selected)})</b>\n\n"
        "Выберите формат файлов:"
    )
    await smart_edit_or_send(
        callback,
        text,
        reply_markup=kb_wishlists_bulk_export_fmt(callback_data.page),
    )
    await callback.answer()


async def _export_one_wl(wl, fmt: str) -> tuple[str, bytes]:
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
            title=sec.title, wishes=[_to_exported(w) for w in sw]
        )
        for sec, sw in raw_sections
    ]
    unsectioned = [
        _to_exported(w) for w in all_wishes if w.id not in in_sections
    ]
    return export_wishlist(
        ExportedWishlist(title=wl.title, wishes=unsectioned, sections=sections),
        fmt,
    )


@router.callback_query(WlSelCD.filter(F.action == "exp_go"))
async def cb_wlsel_export_go(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected = set(data.get("wl_selected", []))
    all_wls = await get_user_wishlists(db_user.id)
    chosen = [wl for wl in all_wls if wl.id in selected]
    if not chosen:
        await callback.answer("Не выбрано ни одного вишлиста.", show_alert=True)
        return

    if callback.message is None:
        await callback.answer()
        return

    if len(chosen) == 1:
        wl = chosen[0]
        filename, payload = await _export_one_wl(wl, callback_data.fmt)
        await callback.message.answer_document(
            BufferedInputFile(payload, filename=filename),
            caption=f"{texts.em('done')} Экспорт вишлиста <b>{html.escape(wl.title)}</b>",
            reply_markup=kb_export_file_nav(wl.id),
        )
    else:
        buf = io.BytesIO()
        used_names: dict[str, int] = {}
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for wl in chosen:
                fname, payload = await _export_one_wl(wl, callback_data.fmt)
                count = used_names.get(fname, 0)
                used_names[fname] = count + 1
                if count > 0:
                    stem, dot, ext = fname.rpartition(".")
                    fname = f"{stem}_{count + 1}{dot}{ext}" if dot else f"{fname}_{count + 1}"
                zf.writestr(fname, payload)
        archive_name = f"wishlists_{callback_data.fmt}.zip"
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename=archive_name),
            caption=(
                f"{texts.em('done')} Экспорт вишлистов: <b>{len(chosen)}</b> "
                f"(формат <code>.{callback_data.fmt}</code>)"
            ),
            reply_markup=kb_export_file_nav(0),
        )
    await callback.answer("Файл отправлен!")


@router.callback_query(WlSelCD.filter(F.action == "del"))
async def cb_wlsel_delete_ask(
    callback: CallbackQuery,
    callback_data: WlSelCD,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected = list(data.get("wl_selected", []))
    if not selected:
        await callback.answer("Сначала выберите вишлисты.", show_alert=True)
        return
    text = (
        f"{texts.em('delete')} <b>Удалить выбранные вишлисты ({len(selected)})?</b>\n\n"
        "Вишлисты будут удалены безвозвратно. Сами желания останутся в разделе «Мои желания»."
    )
    await smart_edit_or_send(
        callback,
        text,
        reply_markup=kb_wishlists_bulk_delete_confirm(
            len(selected), callback_data.page
        ),
    )
    await callback.answer()


@router.callback_query(WlSelCD.filter(F.action == "del_yes"))
async def cb_wlsel_delete_yes(
    callback: CallbackQuery,
    db_user: User,
    state: FSMContext,
) -> None:
    data = await state.get_data()
    selected = list(data.get("wl_selected", []))
    deleted = 0
    for wid in selected:
        if await delete_wishlist(wid, db_user.id) is not None:
            deleted += 1
    await state.update_data(wl_selected=[])
    await callback.answer(f"Удалено вишлистов: {deleted}", show_alert=True)
    await render_wishlists_list(callback, db_user, state, page=1)
