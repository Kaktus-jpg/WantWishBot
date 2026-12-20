from __future__ import annotations

EMOJI_IDS: dict[str, tuple[str | None, str]] = {
    "wishlist": ("5199749070830197566", "🎁"),
    "wish": ("5472164874886846699", "✨"),
    "friends": ("5372926953978341366", "👥"),
    "profile": ("5373012449597335010", "👤"),
    "add": ("5226945370684140473", "➕"),
    "back": (None, "⬅️"),
    "home": ("5465226866321268133", "🏠"),
    "share": ("5433614747381538714", "📤"),
    "link": ("5375129357373165375", "🔗"),
    "delete": ("5388886227816559049", "🗑"),
    "reserve": ("5350460637182993292", "🎯"),
    "done": ("5427009714745517609", "✅"),
    "active": ("5339112148175959615", "🟢"),
    "locked": (None, "🔒"),
    "public": ("5399898266265475100", "🌍"),
    "private": (None, "🔒"),
    "reorder": (None, "↕️"),
    "up": (None, "⬆️"),
    "down": (None, "⬇️"),
    "photo": ("5260623291583831521", "📷"),
    "cancel": ("5226660202035554522", "✖️"),
    "remove": ("5229113891081956317", "➖"),
    "list": ("5433653135799228968", "📂"),
    "group": ("5431721976769027887", "📁"),
    "refresh": ("5264727218734524899", "🔄"),
    "handshake": ("5357080225463149588", "🤝"),
    "cross": ("5465665476971471368", "❌"),
    "settings": ("5341715473882955310", "⚙️"),
    "fields": ("5341715473882955310", "⚙️"),
    "admin": (None, "🛠"),
    "stats": ("5231200819986047254", "📊"),
    "debug": ("5368487491097601104", "🐞"),
    "broadcast": (None, "📢"),
    "wave": ("5472055112702629499", "👋"),
    "edit": ("5334882760735598374", "📝"),
    "party": ("5436040291507247633", "🎉"),
    "bolt": ("5431449001532594346", "⚡"),
    "deny": ("5260293700088511294", "⛔️"),
    "sad": ("5373272140499918095", "😕"),
    "blocked": ("5240241223632954241", "🚫"),
    "selected": ("5454096630372379732", "☑️"),
    "unselected": (None, "⬜"),
    "help": ("5436113877181941026", "❓"),
}

# True — на обычных inline-кнопках показываются премиум-иконки, False — обычные эмодзи.
# Кнопки статуса желания всегда с премиум-иконками, а остальные кнопки-статусы (выбор доступа и т. п.) — с обычными эмодзи.
# В текстах сообщений премиум-эмодзи работают независимо от этого флага.
BUTTON_PREMIUM_ICONS = True


def em(key: str) -> str:
    custom_id, fallback = EMOJI_IDS.get(key, (None, ""))
    if custom_id:
        return f'<tg-emoji emoji-id="{custom_id}">{fallback}</tg-emoji>'
    return fallback


def btn_emoji(key: str) -> tuple[str | None, str]:
    custom_id, fallback = EMOJI_IDS.get(key, (None, ""))
    if custom_id and BUTTON_PREMIUM_ICONS:
        return custom_id, ""
    return None, f"{fallback} " if fallback else ""


def raw_em(key: str) -> str:
    _, fallback = EMOJI_IDS.get(key, (None, ""))
    return fallback


COMMANDS_USER: list[tuple[str, str]] = [
    ("start", f"{raw_em('home')} Главное меню"),
    ("wishlists", f"{raw_em('wishlist')} Мои вишлисты"),
    ("newwishlist", f"{raw_em('add')} Создать вишлист"),
    ("reorder", f"{raw_em('reorder')} Порядок вишлистов"),
    ("reorderwishes", f"{raw_em('reorder')} Порядок желаний и папок"),
    ("sections", f"{raw_em('group')} Папки в вишлисте"),
    ("wishes", f"{raw_em('wish')} Мои желания"),
    ("folders", f"{raw_em('list')} Папки желаний"),
    ("selectall", f"{raw_em('selected')} Выбрать все желания"),
    ("addwish", f"{raw_em('edit')} Добавить желание"),
    ("pickwishes", f"{raw_em('list')} Добавить в вишлист несколько желаний"),
    ("share", f"{raw_em('share')} Получить ссылку на вишлист"),
    ("access", f"{raw_em('blocked')} Кто видит мой вишлист"),
    ("sharebot", f"{raw_em('share')} Поделиться ботом"),
    ("friends", f"{raw_em('friends')} Мои друзья"),
    ("following", f"{raw_em('active')} Мои подписки"),
    ("followers", f"{raw_em('party')} Мои подписчики"),
    ("addfriend", f"{raw_em('handshake')} Добавить друга"),
    ("profile", f"{raw_em('profile')} Мой профиль"),
    ("help", f"{raw_em('help')} Справка по боту"),
    ("cancel", f"{raw_em('cancel')} Отменить текущее действие"),
]

COMMANDS_ADMIN: list[tuple[str, str]] = [
    ("panel", f"{raw_em('admin')} Админ-панель"),
    ("stats", f"{raw_em('stats')} Статистика БД"),
    ("debug", f"{raw_em('debug')} Переключить режим дебага"),
    ("broadcast", f"{raw_em('broadcast')} Рассылка пользователям"),
]

HELP_TEXT = (
    f"{em('wishlist')} <b>Справка по боту «ХочуВот»</b>\n\n"
    f"{em('bolt')} <b>Быстрый старт</b>\n"
    "• В главном меню можно просто отправить текст: список желаний, одно желание или название вишлиста.\n"
    "• Бот уточнит, что именно вы отправили, сам создаст вишлист или добавит желания в существующий и сразу откроет меню «Поделиться».\n\n"
    f"{em('list')} <b>Вишлисты, желания и папки</b>\n"
    "• /wishlists — ваши вишлисты, /newwishlist — создать новый.\n"
    "• /wishes — все ваши желания, /addwish — добавить желание, /folders — папки желаний.\n"
    "• Можно отправить сразу несколько желаний: они добавятся в том порядке, в котором вы их написали.\n"
    "• Ссылки в желаниях можно вшивать в Telegram или писать в Markdown ([текст](ссылка)) и HTML.\n"
    "• /selectall (или кнопка «Выбрать» в разделе «Желания») — массовые действия: удалить, отметить исполненными, сгруппировать в папку или добавить характеристики сразу нескольким желаниям.\n"
    "• /pickwishes — добавить в вишлист сразу несколько уже созданных желаний (в том числе из папок).\n"
    "• В изменении порядка вишлистов или желаний можно нажимать стрелки или отправить два числа через пробел (например, <code>5 1</code>).\n"
    "• /reorder — порядок вишлистов, /reorderwishes — порядок желаний и папок внутри вишлиста, /sections — папки в вишлисте.\n"
    "• Папку переставляют так же, как желание, но с буквой «п»: <code>п2 1</code> — папка №2 на 1-е место.\n"
    "• Папки можно показывать в начале или в конце вишлиста и повторять на каждой странице — это настраивается на экране «Изменить порядок». Друзья видят папки так же, как вы.\n"
    "• Новые вишлисты по умолчанию <b>публичные</b> (видны взаимным друзьям), а приватность можно переключить прямо на странице вишлиста.\n\n"
    f"{em('link')} <b>Ссылки и доступ</b>\n"
    "• /share — получить ссылку на вишлист, чтобы отправить её друзьям.\n"
    "• /access — посмотреть, кто видит вишлист (друзья и те, кто открыл его по ссылке), "
    "и закрыть доступ конкретному человеку, даже если у него есть ссылка.\n\n"
    f"{em('reserve')} <b>Анонимная бронь</b>\n"
    "• Друзья могут бронировать подарки в ваших вишлистах, чтобы не подарить одно и то же.\n"
    "• Автор вишлиста не видит, кто и что забронировал — сюрприз сохраняется!\n\n"
    f"{em('friends')} <b>Друзья, подписки и подписчики</b>\n"
    "• /friends — взаимные друзья (видят публичные вишлисты друг друга).\n"
    "• /following — люди, на которых вы подписаны, но они ещё не подписались на вас.\n"
    "• /followers — люди, подписавшиеся на вас (нажмите «Подписаться в ответ», чтобы стать друзьями).\n"
    "• /addfriend — получить ссылку-приглашение для друга.\n"
    "• /sharebot — отправить друзьям ссылку на самого бота.\n"
    "• В настройках любого контакта можно задать удобный ник, видимый только вам.\n\n"
    "Если что-то пошло не так, отправьте /cancel — бот вернёт вас в главное меню."
)

BTN_MY_WISHLISTS = "Мои вишлисты"
BTN_WISHES = "Желания"
BTN_FRIENDS = "Друзья"
BTN_PROFILE = "Профиль"

BTN_NEW_WISHLIST = "Новый вишлист"
BTN_ADD_WISH = "Добавить желание"
BTN_NEW_WISH = "Новое желание"
BTN_ADD_EXISTING_WISH = "Добавить из созданных"
BTN_SHARE_WISHLIST = "Поделиться"
BTN_SHARE_FRIEND_LINK = "Поделиться"
BTN_WISHLIST_SETTINGS = "Настройки"
BTN_RENAME_WISHLIST = "Изменить название"
BTN_REORDER_WISHLIST = "Изменить порядок"
BTN_REORDER_WISHLISTS = "Изменить порядок"
BTN_DELETE_WISHLIST = "Удалить вишлист"
BTN_REMOVE_FROM_WISHLIST = "Убрать из вишлиста"
BTN_DONE_REORDER = "Готово"
BTN_MAKE_PRIVATE = "Доступ: Публичный"
BTN_MAKE_PUBLIC = "Доступ: Приватный"
BTN_WHO_HAS_ACCESS = "Кто имеет доступ"

BTN_PICK_ALL = "Выбрать все ({count})"
BTN_PICK_CLEAR = "Сбросить выбор"
BTN_PICK_CONFIRM = "Добавить выбранные ({count})"

BTN_SELECT_ALL_WISHES = "Выбрать все"
BTN_BULK_DELETE = "Удалить все"
BTN_BULK_MARK_DONE = "Отметить все исполненными"
BTN_BULK_MARK_ACTIVE = "Вернуть все в активные"
BTN_BULK_CONFIRM_DELETE = "Да, удалить все ({count})"

BTN_WISH_FIELDS = "Характеристики"
BTN_RENAME_WISH = "Изменить название"
BTN_ADD_FIELD = "Добавить характеристику"
BTN_REORDER_FIELDS = "Изменить порядок"
BTN_MANAGE_FIELDS = "Удалить характеристику"
BTN_ADD_PHOTO = "Добавить фото"
BTN_CHANGE_PHOTO = "Изменить фото"
BTN_REMOVE_PHOTO = "Удалить фото"
BTN_MARK_FULFILLED = "Отметить исполненным"
BTN_MARK_ACTIVE = "Вернуть в активные"
BTN_DELETE_WISH = "Удалить желание"

BTN_RESERVE_WISH = "Забронировать подарок"
BTN_UNRESERVE_WISH = "Снять бронь"
BTN_ALREADY_RESERVED = "Уже забронировано"
BTN_RESERVED_BY_YOU = "Забронировано вами"

BTN_ADD_FRIEND = "Добавить друга"
BTN_ADD_OWNER_AS_FRIEND = "Добавить автора в друзья"
BTN_ALREADY_FRIENDS = "Уже в друзьях"
BTN_REMOVE_FRIEND = "Удалить из друзей"
BTN_UNFOLLOW = "Отписаться"
BTN_FOLLOW_BACK = "Подписаться в ответ"
BTN_TAB_FRIENDS = "Друзья"
BTN_TAB_FOLLOWING = "Подписки"
BTN_TAB_FOLLOWERS = "Подписчики"
BTN_SET_NICK = "Задать ник"
BTN_CHANGE_NICK = "Изменить ник"
BTN_CLEAR_NICK = "Удалить ник"

BTN_BACK = "Назад"
BTN_BACK_TO_WISHLIST = "К вишлисту"
BTN_BACK_TO_WISH = "К желанию"
BTN_MAIN_MENU = "В главное меню"
BTN_PREV_PAGE = "<- Прош. стр"
BTN_NEXT_PAGE = "След. стр ->"
BTN_CANCEL = "Отмена"

BTN_ADMIN_STATS = "Статистика БД"
BTN_ADMIN_DEBUG_ON = "Режим дебага: ВКЛ"
BTN_ADMIN_DEBUG_OFF = "Режим дебага: ВЫКЛ"
BTN_ADMIN_BROADCAST = "Рассылка пользователям"
BTN_ADMIN_CONFIRM_BROADCAST = "Отправить рассылку"

MAIN_MENU_TEXT = (
    f"{em('wave')} <b>Привет, {{name}}!</b>\n\n"
    "Добро пожаловать в <b>ХочуВот</b> — бот для удобных вишлистов.\n"
    "Создавай списки желаний, делись ссылкой с друзьями и не переживай, "
    "что кто-то подарит два одинаковых подарка!\n\n"
    f"{em('bolt')} <b>Быстрый старт:</b> можешь прямо сейчас отправить сюда "
    "список желаний, одно желание или название вишлиста — бот сам всё оформит.\n\n"
    "Если нужна подсказка — загляни в /help.\n"
    "Выбери раздел ниже:"
)

BOT_SHARE_TEXT = (
    f"{em('share')} <b>Поделиться ботом</b>\n\n"
    "Отправьте эту ссылку друзьям, чтобы они тоже могли вести вишлисты:\n\n"
    f"{em('link')} "
    "<code>{link}</code>\n\n"
    "Или нажмите кнопку ниже и сразу выберите, кому отправить приглашение."
)
BOT_SHARE_INVITE_TEXT = (
    "Присоединяйся к ХочуВот — боту для вишлистов! "
    "Собирай желания, делись ссылкой с друзьями и анонимно бронируй подарки:\n"
    "{link}"
)

ACTION_CANCELLED = "Действие отменено. Возвращаю в главное меню."
UNKNOWN_ERROR = "Произошла ошибка. Попробуйте вернуться в главное меню."
ACCESS_DENIED = f"{em('deny')} У вас нет доступа к этому разделу."
WISHLIST_ACCESS_DENIED = f"{em('deny')} Владелец ограничил вам доступ к этому вишлисту."
NOT_FOUND_TEXT = f"{em('sad')} Запись не найдена или была удалена."

WISHLISTS_HEADER = (
    f"{em('wishlist')} <b>Ваши вишлисты</b> (всего: {{total}}):\n\n"
    "Выберите вишлист или создайте новый:"
)
WISHLISTS_EMPTY = (
    f"{em('wishlist')} <b>Ваши вишлисты</b>\n\n"
    "У вас пока нет ни одного вишлиста. Нажмите кнопку ниже, чтобы создать первый!"
)
WISHLISTS_REORDER_HEADER = (
    f"{em('reorder')} <b>Порядок ваших вишлистов</b>\n\n"
    "Используйте стрелки или отправьте два числа через пробел — например, "
    "<code>3 1</code>, чтобы поставить вишлист №3 на 1-е место:"
)

CHOOSE_WISHLIST_ACCESS = (
    f"{em('friends')} <b>Доступ к вишлисту</b>\n\n"
    "Выберите вишлист, чтобы посмотреть, кто его видит, и при необходимости закрыть доступ:"
)
CHOOSE_WISHLIST_SHARE = (
    f"{em('share')} <b>Поделиться вишлистом</b>\n\n"
    "Выберите вишлист, ссылку на который хотите получить:"
)
CHOOSE_WISHLIST_PICK = (
    f"{em('list')} <b>Добавить желания в вишлист</b>\n\n"
    "Выберите вишлист, в который хотите сразу добавить несколько уже созданных желаний:"
)
CHOOSE_WISHLIST_EMPTY = (
    f"{em('wishlist')} <b>Пока нет вишлистов</b>\n\n"
    "Сначала создайте вишлист командой /newwishlist."
)

WISHLIST_VISIBILITY_PUBLIC = f"Публичный {em('public')} (виден всем друзьям)"
WISHLIST_VISIBILITY_PRIVATE = f"Приватный {em('private')} (только по ссылке)"
WISHLIST_VISIBILITY_CHANGED_PUBLIC = (
    "Вишлист стал публичным — его увидят все ваши друзья!"
)
WISHLIST_VISIBILITY_CHANGED_PRIVATE = (
    "Вишлист стал приватным — его увидят только те, кому вы скинули ссылку."
)

WISHLIST_ACCESS_INTRO_PUBLIC = (
    "Вишлист <b>публичный</b>: его видят все ваши взаимные друзья "
    "и те, кто открыл его по ссылке."
)
WISHLIST_ACCESS_INTRO_PRIVATE = (
    "Вишлист <b>приватный</b>: его видят только те, кто открыл его по ссылке. "
    "Друзья без ссылки доступа не имеют."
)
WISHLIST_ACCESS_EMPTY_PUBLIC = (
    "Пока никто не имеет доступа. Здесь появятся ваши взаимные друзья "
    "и люди, открывшие вишлист по ссылке."
)
WISHLIST_ACCESS_EMPTY_PRIVATE = (
    "Пока никто не открывал этот вишлист по ссылке. "
    "Здесь появятся люди, которым вы отправите ссылку."
)
WISHLIST_ACCESS_HEADER = (
    f"{em('friends')} <b>Доступ к вишлисту «{{title}}»</b>\n\n{{intro}}\n\n"
)
WISHLIST_ACCESS_LEGEND = (
    f"{em('done')} — может просматривать вишлист\n"
    f"{em('blocked')} — доступ ограничен (даже по ссылке)\n\n"
    "Нажмите на человека, чтобы закрыть или вернуть ему доступ:"
)
WISHLIST_ACCESS_RESTRICTED_ALERT = "Доступ для пользователя закрыт."
WISHLIST_ACCESS_RESTORED_ALERT = "Доступ для пользователя восстановлен."

WISHLIST_VIEW_HEADER = (
    f"{em('wishlist')} <b>Вишлист: {{title}}</b>\n"
    "Доступ: {visibility}\n"
    "Желаний в списке: {count}\n\n"
    "Выберите желание, чтобы посмотреть подробности, или поделитесь ссылкой с друзьями:"
)
WISHLIST_VIEW_EMPTY = (
    f"{em('wishlist')} <b>Вишлист: {{title}}</b>\n"
    "Доступ: {visibility}\n\n"
    "В этом вишлисте пока нет желаний. Добавьте уже созданное или создайте новое!"
)
WISHLIST_SETTINGS_HEADER = (
    f"{em('settings')} <b>Настройки вишлиста «{{title}}»</b>\n\n"
    "Текущий доступ: {visibility}\n\n"
    "Выберите действие:"
)

WISHLIST_REORDER_HEADER = (
    f"{em('reorder')} <b>Порядок желаний в «{{title}}»</b>\n\n"
    "Используйте стрелки или отправьте два числа через пробел — например, "
    "<code>5 1</code>, чтобы поставить желание №5 на 1-е место:"
)

WISHLIST_ASK_TITLE = (
    f"{em('edit')} <b>Создание нового вишлиста</b>\n\n"
    "Как назвать новый вишлист? Отправьте название текстом:"
)
WISHLIST_ASK_NEW_TITLE = (
    f"{em('edit')} <b>Новое название для вишлиста «{{title}}»</b>\n\n"
    "Отправьте новое название текстом:"
)
WISHLIST_RENAMED = f"{em('done')} Вишлист переименован в <b>{{title}}</b>!"
WISHLIST_TITLE_TOO_LONG = (
    "Название слишком длинное (максимум 100 символов). Попробуйте короче:"
)
WISHLIST_CREATED_EMPTY = (
    f"{em('party')} Создан новый вишлист <b>{{title}}</b>!\n\n"
    "Но в нём пока нет никаких желаний. Добавить старое или создать новое?"
)
WISHLIST_DELETED = f"{raw_em('delete')} Вишлист {{title}} удалён."

WISHLIST_SHARE_TEXT = (
    f"{em('share')} <b>Ссылка на вишлист «{{title}}»</b>\n\n"
    f"Отправьте эту ссылку друзьям:\n\n{em('link')} "
    "<code>{link}</code>\n\n"
    "Друзья смогут открыть вишлист и анонимно бронировать подарки. "
    "Вы не увидите, что именно забронировано, чтобы сохранить сюрприз!"
)
WISHLIST_SHARE_INVITE_TEXT = (
    "Посмотри мой вишлист «{title}» в ХочуВот! Там можно анонимно забронировать подарок:\n"
    "👉 {link}"
)

WISHLIST_PICK_EXISTING_HEADER = (
    f"{em('list')} <b>Ваши желания</b>\n"
    "Нажмите на желание, чтобы добавить его в вишлист «{title}»:"
)
WISHLIST_PICK_MULTI_HEADER = (
    f"{em('list')} <b>Ваши желания</b>\n"
    "Отметьте несколько желаний и нажмите «Добавить выбранные», "
    "чтобы добавить их в вишлист «{title}».\n"
    "Выбрано: <b>{selected}</b> из {total}"
)
WISHLIST_PICK_EXISTING_EMPTY = (
    "У вас нет других желаний, которых ещё нет в вишлисте «{title}».\n"
    "Создайте новое желание!"
)
WISHLIST_PICK_NOTHING_SELECTED = "Сначала отметьте хотя бы одно желание."
WISHLIST_PICK_ADDED = (
    f"{raw_em('done')} Добавлено желаний в вишлист «{{title}}»: {{count}}"
)
WISH_ADDED_TO_WISHLIST = (
    f"{raw_em('done')} Желание {{wish_title}} добавлено в вишлист {{wl_title}}!"
)
WISH_REMOVED_FROM_WISHLIST = f"{raw_em('remove')} Желание убрано из этого вишлиста (оно осталось в разделе «Желания»)."

WISHES_HEADER = (
    f"{em('wish')} <b>Ваши желания</b> (всего: {{total}})\n"
    "Выполнено: {fulfilled} | Активных: {active}\n\n"
    "Нажмите на желание, чтобы открыть его или добавить характеристики:"
)
WISHES_EMPTY = (
    f"{em('wish')} <b>Ваши желания</b>\n\n"
    "Список желаний пока пуст. Нажмите «Новое желание» или используйте /addwish!"
)

WISHES_SELECT_TEXT = (
    f"{em('selected')} <b>Выбор желаний</b>\n\n"
    "Нажимайте на желания, чтобы отметить или снять отметку. "
    "Затем можно отметить их исполненными, вернуть в активные или удалить.\n\n"
    "Выбрано: <b>{count}</b> из <b>{total}</b>"
)
WISHES_ALL_SELECTED = (
    f"{em('selected')} <b>Выбраны все желания</b> (всего: {{count}})\n\n"
    "Что сделать со всеми выбранными желаниями?"
)
WISHES_BULK_DELETE_WARNING = (
    f"{em('deny')} <b>Удалить все желания?</b>\n\n"
    "Будет удалено желаний: <b>{count}</b>. Они также пропадут из всех ваших вишлистов, "
    "и друзья больше не смогут их увидеть.\n\n"
    "Это действие нельзя отменить."
)
WISHES_BULK_DELETED = f"{raw_em('delete')} Удалено желаний: {{count}}"
WISHES_BULK_MARKED_DONE = f"{raw_em('done')} Отмечено исполненными: {{count}}"
WISHES_BULK_MARKED_ACTIVE = f"{raw_em('active')} Возвращено в активные: {{count}}"
WISHES_BULK_NOTHING = "У вас пока нет желаний."

WISH_STATUS_ACTIVE = f"Активно {em('active')}"
WISH_STATUS_FULFILLED = f"Исполнено {em('done')}"

WISH_DETAIL_TEXT = (
    f"{em('wish')} <b>{{title}}</b>\nСтатус: {{status}}\n\n{{details_block}}"
)
WISH_FIELD_LINE = "• <b>{name}:</b> {value}\n"
WISH_DETAILS_NONE = (
    "<i>Характеристики пока не добавлены. Нажмите «Характеристики» ниже.</i>\n"
)

WISH_FIELDS_MENU_TEXT = (
    f"{em('fields')} <b>Характеристики желания «{{title}}»</b>\n\n"
    "{details_block}\n"
    "Выберите действие:"
)
WISH_FIELDS_REORDER_TEXT = (
    f"{em('reorder')} <b>Порядок характеристик «{{title}}»</b>\n\n"
    "Используйте стрелки, чтобы поменять порядок:"
)

WISH_ASK_TITLE = (
    f"{em('wish')} <b>Новое желание</b>\n\n"
    "Введите <b>название желания</b>.\n\n"
    f"{em('bolt')} <b>Быстрый способ</b> — можно сразу отправить одно или несколько желаний с характеристиками "
    "(разделяйте желания пустой строкой):\n"
    "<code>Лего\n"
    "💎 Цена - 2000\n"
    "📍 Где найти: Тридевятое царство\n"
    "🔗 Ссылка - [Озон](https://ozon.ru)\n\n"
    "Наушники\n"
    "💰 Цена - 5000</code>\n\n"
    f"{em('link')} <b>Ссылки</b> можно вставлять любым способом:\n"
    "• вшитой ссылкой Telegram (выделите текст и нажмите «Ссылка»);\n"
    "• в Markdown: <code>[Озон](https://ozon.ru)</code>;\n"
    '• в HTML: <code>&lt;a href="https://ozon.ru"&gt;Озон&lt;/a&gt;</code>'
)
WISH_ASK_NEW_TITLE = (
    f"{em('edit')} <b>Новое название для желания «{{title}}»</b>\n\n"
    "Отправьте новое название текстом:"
)
WISH_RENAMED = f"{em('done')} Желание переименовано в <b>{{title}}</b>!"
WISH_TITLE_TOO_LONG = (
    "Название слишком длинное (максимум 150 символов). Попробуйте короче:"
)
WISH_CREATED = f"{em('party')} Желание <b>{{title}}</b> создано! Теперь можете добавить фото или любые характеристики."
WISH_CREATED_AND_LINKED = f"{em('party')} Желание <b>{{title}}</b> создано и добавлено в вишлист <b>{{wl_title}}</b>!"
WISHES_BULK_CREATED = f"{em('party')} Создано желаний: <b>{{count}}</b>!"
WISHES_BULK_CREATED_AND_LINKED = f"{em('party')} Создано и добавлено в вишлист <b>{{wl_title}}</b> желаний: <b>{{count}}</b>!"

WISH_ASK_FIELD_NAME = (
    f"{em('add')} <b>Новая характеристика для «{{title}}»</b>\n\n"
    "Отправьте <b>название поля</b> (например: <i>Цена</i>), и я спрошу значение.\n\n"
    f"{em('bolt')} <b>Быстрый способ</b> — отправьте сразу одну или несколько строк по шаблону:\n"
    "<code>Цена - 120\n"
    "📍 Где найти: Тридесятое государство\n"
    "🔗 Ссылка - [Озон](https://ozon.ru)</code>\n"
    "<i>Ссылки можно вшивать в Telegram, писать в Markdown "
    "(<code>[текст](ссылка)</code>) или в HTML (<code>&lt;a href=...&gt;</code>).</i>"
)
WISH_FIELD_NAME_TOO_LONG = "Название характеристики слишком длинное (максимум 100 символов). Попробуйте короче:"
WISH_ASK_FIELD_VALUE = (
    f"{em('edit')} Введите значение для характеристики <b>{{field_name}}</b>:"
)
WISH_FIELD_ADDED = f"{em('done')} Характеристика «{{field_name}}» добавлена!"
WISH_FIELDS_BULK_ADDED = f"{em('done')} Добавлено характеристик: <b>{{count}}</b>!"
WISH_MANAGE_FIELDS_TEXT = (
    f"{em('delete')} <b>Удаление характеристик желания «{{title}}»</b>\n\n"
    "Нажмите на характеристику, которую хотите удалить:"
)
WISH_FIELD_DELETED = f"{raw_em('delete')} Характеристика удалена."

WISH_ASK_PHOTO = f"{em('photo')} Отправьте <b>фото</b> для желания «{{title}}»:"
WISH_PHOTO_INVALID = "Пожалуйста, отправьте именно фотографию."
WISH_PHOTO_UPDATED = f"{em('done')} Фото обновлено!"
WISH_PHOTO_REMOVED = f"{raw_em('delete')} Фото удалено."

WISH_STATUS_UPDATED = "Статус желания обновлён: {status}"
WISH_DELETED = f"{raw_em('delete')} Желание {{title}} удалено."

SHARED_WISHLIST_HEADER = (
    f"{em('wishlist')} <b>Вишлист «{{title}}»</b>\n"
    "Автор: {owner_name}\n"
    "Желаний: {count}\n\n"
    f"{em('locked')} — уже забронировано кем-то\n"
    f"{em('done')} — забронировано вами\n\n"
    "Выберите желание, чтобы посмотреть детали или забронировать подарок:"
)
SHARED_WISHLIST_EMPTY = (
    f"{em('wishlist')} <b>Вишлист «{{title}}»</b>\n"
    "Автор: {owner_name}\n\n"
    "В этом вишлисте пока нет активных желаний."
)
SHARED_WISH_DETAIL_TEXT = f"{em('wishlist')} <b>{{title}}</b>\nАвтор: {{owner_name}}\nБронь: {{reserve_status}}\n\n{{details_block}}"
RESERVE_STATUS_FREE = f"Свободно {em('active')}"
RESERVE_STATUS_BY_YOU = f"Забронировано вами {em('done')}"
RESERVE_STATUS_BY_OTHER = f"Забронировано другим пользователем {em('locked')}"

WISH_RESERVED_ALERT = f"{raw_em('reserve')} Вы забронировали «{{title}}»! Автор вишлиста об этом не узнает."
WISH_UNRESERVED_ALERT = f"{raw_em('cross')} Бронь с «{{title}}» снята."
WISH_ALREADY_RESERVED_ALERT = (
    f"{raw_em('locked')} Это желание уже успел забронировать кто-то другой."
)
CANNOT_RESERVE_OWN_WISH = "Вы не можете бронировать собственные желания."
SHARED_OWN_WISHLIST_HINT = (
    "Это ваш собственный вишлист! Открываю его в режиме владельца."
)

FRIENDS_HEADER = (
    f"{em('friends')} <b>Друзья</b> (всего: {{total}})\n\n"
    "Это взаимные подписки: вы видите публичные вишлисты друг друга. "
    "Выберите человека, чтобы открыть его вишлисты:"
)
FRIENDS_EMPTY = (
    f"{em('friends')} <b>Друзья</b>\n\n"
    "Взаимных друзей пока нет. Отправьте ссылку из раздела «Добавить друга» "
    "или нажмите «Добавить автора в друзья» на странице чужого вишлиста. "
    "Когда человек подпишется в ответ, вы станете друзьями."
)
FOLLOWING_HEADER = (
    f"{em('wish')} <b>Подписки</b> (всего: {{total}})\n\n"
    "Люди, на которых вы подписаны, но они пока не подписались на вас в ответ. "
    "Вам видны только вишлисты, которыми они поделились по ссылке:"
)
FOLLOWING_EMPTY = (
    f"{em('wish')} <b>Подписки</b>\n\n"
    "Вы пока ни на кого не подписаны, либо все, на кого вы подписались, уже ответили взаимностью "
    "и находятся во вкладке «Друзья»."
)
FOLLOWERS_HEADER = (
    f"{em('party')} <b>Подписчики</b> (всего: {{total}})\n\n"
    "Эти люди подписались на вас. Откройте профиль и нажмите «Подписаться в ответ», "
    "чтобы стать друзьями:"
)
FOLLOWERS_EMPTY = (
    f"{em('party')} <b>Подписчики</b>\n\n"
    "Пока нет людей, которые подписались на вас и ждут ответа. "
    "Поделитесь ссылкой из раздела «Добавить друга», чтобы вас нашли."
)
ADD_FRIEND_TEXT = (
    f"{em('handshake')} <b>Добавить друга</b>\n\n"
    f"Отправьте эту ссылку другу, чтобы вы добавились друг к другу:\n\n{em('link')} "
    "<code>{link}</code>\n\n"
    "Также вы можете добавить автора любого вишлиста в друзья прямо на странице его вишлиста."
)
FRIEND_SHARE_INVITE_TEXT = (
    "Добавляйся ко мне в друзья в ХочуВот, чтобы видеть мои вишлисты и бронировать подарки!\n"
    "👉 {link}"
)
FRIEND_ADDED_ALERT = f"{raw_em('handshake')} Пользователь {{name}} добавлен в друзья!"
FRIEND_ADDED_VIA_LINK = (
    f"{em('handshake')} Вы и <b>{{name}}</b> теперь друзья! "
    "Теперь вы видите общие и публичные вишлисты в разделе «Друзья»."
)
FRIEND_ALREADY_EXISTS = "Вы уже дружите с {name}."
FRIEND_CANNOT_ADD_SELF = "Нельзя добавить самого себя в друзья 😉"
FRIEND_REMOVED = "Пользователь удалён из вашего списка."
NOW_MUTUAL_FRIENDS = f"{raw_em('handshake')} Вы и {{name}} теперь друзья!"
NOW_FOLLOWING = (
    f"{raw_em('add')} Вы подписались на {{name}}. "
    "Когда человек подпишется в ответ, вы станете друзьями."
)

FRIEND_WISHLISTS_HEADER = (
    f"{em('profile')} <b>Вишлисты: {{name}}</b>\n\n"
    "Здесь показаны вишлисты, к которым у вас есть доступ: публичные (для взаимных друзей) "
    "и те, которыми человек поделился с вами по ссылке:"
)
FRIEND_WISHLISTS_EMPTY_FRIEND = (
    f"{em('profile')} <b>{{name}}</b>\n\n"
    "Для вас здесь пока ничего нет: у человека нет публичных вишлистов "
    "или доступ к ним для вас ограничен."
)
FRIEND_WISHLISTS_EMPTY_OTHER = (
    f"{em('profile')} <b>{{name}}</b>\n\n"
    "Вы пока не видите вишлистов этого человека: вы не взаимные друзья, "
    "поэтому доступны только вишлисты, которыми он поделился с вами по ссылке."
)
FRIEND_SETTINGS_TEXT = (
    f"{em('settings')} <b>Настройки контакта</b>\n\n"
    "Имя: <b>{full_name}</b>\n"
    "Юзернейм: {username}\n"
    "Ваш ник для контакта: {nickname}\n"
    "Статус: <i>{status}</i>\n\n"
    "Ник видите только вы."
)
CONTACT_NO_USERNAME = "<i>не указан</i>"
CONTACT_NO_NICK = "<i>не задан</i>"
CONTACT_ASK_NICK = (
    f"{em('edit')} <b>Ник для «{{name}}»</b>\n\n"
    "Отправьте ник текстом (до 64 символов). Его увидите только вы:"
)
CONTACT_NICK_INVALID = (
    "Ник не должен быть пустым и длиннее 64 символов. Попробуйте ещё раз:"
)
CONTACT_NICK_SAVED = f"{em('done')} Ник сохранён: <b>{{nick}}</b>"
CONTACT_NICK_CLEARED = f"{raw_em('delete')} Ник удалён."

PROFILE_TEXT = (
    f"{em('profile')} <b>Ваш профиль</b>\n\n"
    "Имя: <b>{full_name}</b>\n"
    "Юзернейм: {username}\n"
    "Telegram ID: <code>{tg_id}</code>\n"
    "С нами с: {joined_at}\n\n"
    f"{em('stats')} <b>Статистика:</b>\n"
    f"{em('wishlist')} Вишлистов: <b>{{wishlists_count}}</b>\n"
    f"{em('wish')} Желаний: <b>{{wishes_count}}</b> (исполнено: <b>{{fulfilled_count}}</b>)\n"
    f"{em('friends')} Друзей: <b>{{friends_count}}</b>\n"
    f"{em('reserve')} Забронировано вами подарков: <b>{{reserved_count}}</b>"
)
PROFILE_NO_USERNAME = "<i>не указан</i>"

PAGE_INDICATOR = "{current}/{total}"

ADMIN_PANEL_TEXT = (
    f"{em('admin')} <b>Админ-панель ХочуВот</b>\n\n"
    "Режим дебага: <b>{debug_status}</b>\n\n"
    "Выберите действие:"
)
ADMIN_DEBUG_STATUS_ON = f"ВКЛЮЧЁН {em('active')}"
ADMIN_DEBUG_STATUS_OFF = "ВЫКЛЮЧЕН ⚪️"

ADMIN_STATS_TEXT = (
    f"{em('stats')} <b>Статистика базы данных</b>\n\n"
    f"{em('profile')} Пользователей: <b>{{users}}</b>\n"
    f"{em('wishlist')} Вишлистов: <b>{{wishlists}}</b>\n"
    f"{em('wish')} Желаний: <b>{{wishes}}</b> (исполнено: <b>{{fulfilled}}</b>)\n"
    f"{em('reserve')} Активных броней: <b>{{reservations}}</b>\n"
    f"{em('handshake')} Дружеских связей: <b>{{friendships}}</b>\n"
    f"{em('share')} Просмотров чужих вишлистов: <b>{{shared_views}}</b>"
)

ADMIN_DEBUG_TOGGLED = "Режим дебага теперь: {debug_status}"
ADMIN_DEBUG_LOG_MESSAGE = (
    f"{em('debug')} <b>[DEBUG]</b>\n"
    "Пользователь: {user_label} (<code>{tg_id}</code>)\n"
    "Тип: <code>{event_type}</code>\n"
    "Состояние: <code>{state}</code>\n"
    "Данные: <code>{payload}</code>"
)

ADMIN_BROADCAST_ASK = (
    f"{em('broadcast')} <b>Рассылка всем пользователям</b>\n\n"
    "Отправьте сообщение (текст или фото с подписью), которое нужно разослать всем пользователям:"
)
ADMIN_BROADCAST_PREVIEW = (
    f"{em('broadcast')} <b>Предпросмотр рассылки</b>\n\n"
    "Получателей: <b>{count}</b>.\n"
    "Подтвердите отправку:"
)
ADMIN_BROADCAST_DONE = (
    f"{em('broadcast')} <b>Рассылка завершена!</b>\n\n"
    f"{em('done')} Доставлено: <b>{{sent}}</b>\n"
    f"{em('cross')} Ошибок (заблокировали бота): <b>{{failed}}</b>"
)
