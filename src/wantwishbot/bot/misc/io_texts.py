from __future__ import annotations

from wantwishbot.bot.misc import texts

IO_COMMANDS_USER: list[tuple[str, str]] = [
    ("import", f"{texts.raw_em('add')} Импорт вишлиста из файла или ZIP"),
    ("export", f"{texts.raw_em('share')} Экспорт вишлиста в файл"),
    ("selectwishlists", f"{texts.raw_em('selected')} Массовый выбор вишлистов"),
]

IO_HELP_SECTION = (
    f"\n\n{texts.em('share')} <b>Импорт, экспорт и массовый выбор вишлистов</b>\n"
    "• /import — импортировать вишлист из файла (<code>.md</code>, <code>.html</code>, "
    "<code>.json</code>, <code>.txt</code>) или сразу несколько вишлистов из <code>.zip</code>-архива "
    "(совпадающие желания переиспользуются без дублей).\n"
    "• /export — выгрузить вишлист в файл (<code>.md</code>, <code>.html</code>, "
    "<code>.txt</code> или <code>.json</code>).\n"
    "• /selectwishlists (или кнопка «Выбрать» в «Мои вишлисты») — массовый экспорт в файл или ZIP, "
    "смена видимости (публичные/приватные) и удаление выбранных вишлистов."
)
