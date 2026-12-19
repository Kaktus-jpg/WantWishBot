"""Тексты для папок внутри вишлиста."""

from __future__ import annotations

from wantwishbot.bot.misc import texts

BTN_GROUP = "Сгруппировать в папку"
BTN_NEW = "Новая папка"
BTN_SETTINGS = "Настройки папки"
BTN_SELECT = "Выбрать"
BTN_REMOVE_SELECTED = "Убрать из папки ({count})"
BTN_RENAME = "Изменить название"
BTN_UNLINK = "Убрать желания из папки"
BTN_DELETE = "Удалить папку"
BTN_NEXT = "Далее ({count})"
BTN_BACK_TO_SECTION = "К папке"

PICK_HEADER = (
    f"{texts.em('selected')} <b>Группировка желаний вишлиста «{{title}}»</b>\n\n"
    "Отметьте желания для папки. Желания из папки показываются только внутри неё, "
    "а папку увидят друзья.\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
PICK_EMPTY = (
    f"{texts.em('list')} <b>Вишлист «{{title}}»</b>\n\n"
    "В этом вишлисте пока нет желаний, группировать нечего."
)
CHOOSE_TEXT = (
    f"{texts.em('list')} <b>В какую папку положить?</b>\n\n"
    "Выбрано желаний: <b>{count}</b>.\n"
    "Выберите папку этого вишлиста или создайте новую. "
    "Одно желание может лежать в нескольких папках."
)
ASK_TITLE = (
    f"{texts.em('edit')} <b>Новая папка в вишлисте</b>\n\n"
    "Отправьте название папки текстом:"
)
ASK_NEW_TITLE = (
    f"{texts.em('edit')} <b>Новое название для папки «{{title}}»</b>\n\n"
    "Отправьте новое название текстом:"
)
TITLE_INVALID = (
    "Название не должно быть пустым и длиннее 100 символов. Попробуйте ещё раз:"
)
CREATED = (
    f"{texts.em('party')} Папка <b>{{title}}</b> создана! "
    "Добавлено желаний: <b>{count}</b>."
)
RENAMED = f"{texts.em('done')} Папка переименована в <b>{{title}}</b>!"
ADDED_ALERT = "Добавлено в папку «{title}»: {count}"
DELETED_ALERT = "Папка «{title}» удалена. Желания остались в вишлисте."
NOTHING_SELECTED = "Сначала отметьте хотя бы одно желание."
WISH_UNLINKED = "Желание убрано из папки."
WISHES_UNLINKED = "Убрано из папки желаний: {count}"
VIEW_HEADER = (
    f"{texts.em('list')} <b>Папка «{{title}}»</b>\n"
    "Желаний в папке: {count}\n\n"
    "Выберите желание, чтобы открыть его:"
)
VIEW_EMPTY = (
    f"{texts.em('list')} <b>Папка «{{title}}»</b>\n\n"
    "В этой папке пока нет желаний."
)
SETTINGS_HEADER = (
    f"{texts.em('settings')} <b>Настройки папки «{{title}}»</b>\n\n"
    "Желаний в папке: {count}\n\n"
    "Выберите действие:"
)
SELECT_HEADER = (
    f"{texts.em('selected')} <b>Выбор желаний в папке «{{title}}»</b>\n\n"
    "Отметьте желания, которые нужно убрать из папки. Они вернутся в общий список вишлиста.\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
UNLINK_HEADER = (
    f"{texts.em('remove')} <b>Состав папки «{{title}}»</b>\n\n"
    "Нажмите на желание, чтобы убрать его из папки. "
    "Оно вернётся в общий список вишлиста:"
)
SHARED_HEADER = (
    f"{texts.em('list')} <b>Папка «{{title}}»</b> из вишлиста «{{wl_title}}»\n"
    "Желаний: {count}\n\n"
    "Выберите желание:"
)
SHARED_EMPTY = (
    f"{texts.em('list')} <b>Папка «{{title}}»</b> из вишлиста «{{wl_title}}»\n\n"
    "В этой папке пока нет доступных желаний."
)
