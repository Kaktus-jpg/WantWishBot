"""Тексты для папок желаний и массового добавления характеристик."""

from __future__ import annotations

from wantwishbot.bot.misc import texts

BTN_FOLDERS = "Папки"
BTN_NEW_FOLDER = "Новая папка"
BTN_FOLDER_SETTINGS = "Настройки папки"
BTN_RENAME_FOLDER = "Изменить название"
BTN_DELETE_FOLDER = "Удалить папку"
BTN_EDIT_FOLDER_WISHES = "Убрать желания из папки"
BTN_CONFIRM_DELETE_FOLDER = "Да, удалить папку"
BTN_PICK_FOLDER = "Выбрать всю папку ({count})"
BTN_SELECT_MODE = "Выбрать"
BTN_REMOVE_SELECTED = "Убрать из папки ({count})"
BTN_BACK_TO_FOLDER = "К папке"
BTN_BACK_TO_FOLDERS = "К папкам"
BTN_TO_SELECTION = "К выбору желаний"
BTN_GROUP_SELECTED = "Сгруппировать в папку"
BTN_FIELDS_SELECTED = "Добавить характеристики"
BTN_GROUP_IN_WISHLIST = "Сгруппировать в папку"
BTN_NEXT_COUNT = "Далее ({count})"
BTN_ADD_WISHES = "Добавить желания"

FOLDERS_HEADER = (
    f"{texts.em('list')} <b>Папки желаний</b> (всего: {{total}})\n\n"
    "Выберите папку, чтобы посмотреть желания в ней:"
)
FOLDERS_EMPTY = (
    f"{texts.em('list')} <b>Папки желаний</b>\n\n"
    "Папок пока нет. Нажмите «Выбрать» в разделе «Желания», отметьте нужные желания "
    "и сгруппируйте их в папку."
)
FOLDER_VIEW_HEADER = (
    f"{texts.em('list')} <b>Папка: {{title}}</b>\n"
    "Желаний в папке: {count}\n\n"
    "Выберите желание, чтобы открыть его:"
)
FOLDER_VIEW_EMPTY = (
    f"{texts.em('list')} <b>Папка: {{title}}</b>\n\n"
    "В этой папке пока нет желаний."
)
FOLDER_SETTINGS_HEADER = (
    f"{texts.em('settings')} <b>Настройки папки «{{title}}»</b>\n\n"
    "Желаний в папке: {count}\n\n"
    "Выберите действие:"
)
FOLDER_EDIT_HEADER = (
    f"{texts.em('remove')} <b>Состав папки «{{title}}»</b>\n\n"
    "Нажмите на желание, чтобы убрать его из папки. Само желание не удалится:"
)
FOLDER_SELECT_HEADER = (
    f"{texts.em('selected')} <b>Выбор желаний в папке «{{title}}»</b>\n\n"
    "Отметьте желания, которые нужно убрать из папки. Сами желания не удалятся.\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
FOLDER_WL_SELECT_HEADER = (
    f"{texts.em('selected')} <b>Добавить в вишлист из папки «{{title}}»</b>\n\n"
    "Отметьте нужные желания и нажмите «Добавить выбранные».\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
FOLDER_ASK_TITLE = (
    f"{texts.em('edit')} <b>Новая папка</b>\n\n"
    "Желаний для добавления: <b>{count}</b>.\n"
    "Отправьте название папки текстом:"
)
FOLDER_ASK_NEW_TITLE = (
    f"{texts.em('edit')} <b>Новое название для папки «{{title}}»</b>\n\n"
    "Отправьте новое название текстом:"
)
FOLDER_TITLE_INVALID = (
    "Название не должно быть пустым и длиннее 100 символов. Попробуйте ещё раз:"
)
FOLDER_CREATED = (
    f"{texts.em('party')} Папка <b>{{title}}</b> создана! "
    "Добавлено желаний: <b>{count}</b>."
)
FOLDER_RENAMED = f"{texts.em('done')} Папка переименована в <b>{{title}}</b>!"
FOLDER_DELETE_WARNING = (
    f"{texts.em('deny')} <b>Удалить папку «{{title}}»?</b>\n\n"
    "Сами желания останутся в разделе «Желания» и во всех вишлистах."
)
FOLDER_DELETED = f"{texts.raw_em('delete')} Папка «{{title}}» удалена."
FOLDER_ADDED_ALERT = "Добавлено в папку «{title}»: {count}"
FOLDER_WISH_REMOVED = "Желание убрано из папки."
FOLDER_WISHES_REMOVED = "Убрано из папки желаний: {count}"
FOLDER_NOTHING_SELECTED = "Сначала отметьте хотя бы одно желание."
FOLDER_PICKED_ALERT = "Отмечено желаний из папки: {count}"
WISH_ALREADY_IN_WISHLIST = "Это желание уже есть в этом вишлисте."
WISHES_ADDED_MESSAGE = f"{texts.em('done')} Добавлено в папку желаний: <b>{{count}}</b>."

ADD_PICK_HEADER = (
    f"{texts.em('list')} <b>Добавить желания в папку «{{title}}»</b>\n\n"
    "Отметьте созданные желания или создайте новое.\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
ADD_PICK_EMPTY = (
    f"{texts.em('list')} <b>Добавить желания в папку «{{title}}»</b>\n\n"
    "Все ваши желания уже лежат в этой папке. Создайте новое желание:"
)

CHOOSE_FOLDER_TEXT = (
    f"{texts.em('list')} <b>Сгруппировать в папку</b>\n\n"
    "Выбрано желаний: <b>{count}</b>.\n"
    "Выберите существующую папку или создайте новую. "
    "Одно желание может лежать в нескольких папках."
)
SCOPE_PICK_HEADER = (
    f"{texts.em('selected')} <b>Группировка желаний из вишлиста «{{title}}»</b>\n\n"
    "Отметьте желания, которые нужно положить в папку.\n"
    "Выбрано: <b>{selected}</b> из <b>{total}</b>"
)
SCOPE_EMPTY = (
    f"{texts.em('list')} <b>Вишлист «{{title}}»</b>\n\n"
    "В этом вишлисте пока нет желаний, группировать нечего."
)

BULK_FIELDS_ASK = (
    f"{texts.em('fields')} <b>Характеристики для выбранных желаний</b>\n\n"
    "Желаний: <b>{count}</b>. Отправьте одну или несколько строк по шаблону — "
    "они добавятся ко всем выбранным желаниям сразу:\n"
    "<code>Цена - 120\n"
    "Магазин: Озон</code>"
)
BULK_FIELDS_INVALID = (
    "Не удалось распознать характеристики. Отправьте строки вида "
    "<code>Название - значение</code> или <code>Название: значение</code>:"
)
BULK_FIELDS_DONE = (
    f"{texts.em('done')} Добавлено характеристик: <b>{{fields}}</b>, "
    "желаний обновлено: <b>{wishes}</b>."
)
