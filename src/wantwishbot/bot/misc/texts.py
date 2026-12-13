from __future__ import annotations

EMOJI_IDS: dict[str, tuple[str | None, str]] = {
    "wishlist": (None, "🎁"),
    "wish": (None, "✨"),
    "friends": (None, "👥"),
    "profile": (None, "👤"),
    "add": (None, "➕"),
    "back": (None, "⬅️"),
    "home": (None, "🏠"),
    "share": ("6012579195035587396", "📤"),
    "link": (None, "🔗"),
    "delete": (None, "🗑"),
    "reserve": (None, "🎯"),
    "done": (None, "✅"),
    "active": (None, "🟢"),
    "locked": (None, "🔒"),
    "public": (None, "🌍"),
    "private": (None, "🔒"),
    "reorder": (None, "↕️"),
    "up": (None, "⬆️"),
    "down": (None, "⬇️"),
    "photo": (None, "📷"),
    "cancel": (None, "✖️"),
    "remove": (None, "➖"),
    "list": (None, "📋"),
    "refresh": (None, "🔄"),
    "handshake": (None, "🤝"),
    "cross": (None, "❌"),
    "settings": (None, "⚙️"),
    "fields": (None, "⚙️"),
    "admin": (None, "🛠"),
    "stats": (None, "📊"),
    "debug": (None, "🐞"),
    "broadcast": (None, "📢"),
    "wave": (None, "👋"),
    "edit": (None, "📝"),
    "party": (None, "🎉"),
    "bolt": (None, "⚡"),
    "deny": (None, "⛔️"),
    "sad": (None, "😕"),
}


def em(key: str) -> str:
    custom_id, fallback = EMOJI_IDS.get(key, (None, ""))
    if custom_id:
        return f'<tg-emoji emoji-id="{custom_id}">{fallback}</tg-emoji>'
    return fallback


def btn_emoji(key: str) -> tuple[str | None, str]:
    custom_id, fallback = EMOJI_IDS.get(key, (None, ""))
    if custom_id:
        return custom_id, ""
    return None, f"{fallback} " if fallback else ""


def raw_em(key: str) -> str:
    _, fallback = EMOJI_IDS.get(key, (None, ""))
    return fallback


COMMANDS_USER: list[tuple[str, str]] = [
    ("start", "Главное меню"),
    ("wishlists", "Мои вишлисты"),
    ("newwishlist", "Создать вишлист"),
    ("wishes", "Мои желания"),
    ("addwish", "Добавить желание"),
    ("friends", "Мои друзья"),
    ("following", "Мои подписки"),
    ("followers", "Мои подписчики"),
    ("addfriend", "Добавить друга"),
    ("profile", "Мой профиль"),
    ("help", "Справка по боту"),
    ("cancel", "Отменить текущее действие"),
]

COMMANDS_ADMIN: list[tuple[str, str]] = [
    ("panel", "Админ-панель"),
    ("stats", "Статистика БД"),
    ("debug", "Переключить режим дебага"),
    ("broadcast", "Рассылка пользователям"),
]

HELP_TEXT = (
    f"{em('wishlist')} <b>Справка по боту «ХочуВот»</b>\n\n"
    f"{em('list')} <b>Вишлисты и желания</b>\n"
    "• Создавайте вишлисты (/newwishlist) и наполняйте их желаниями (/addwish).\n"
    "• У каждого желания можно добавить фото и любые характеристики (цена, ссылка, размер).\n"
    "• Вишлист может быть <b>приватным</b> (доступен только по ссылке) или <b>публичным</b> (виден всем взаимным друзьям).\n\n"
    f"{em('reserve')} <b>Анонимная бронь</b>\n"
    "• Друзья могут бронировать подарки в ваших вишлистах, чтобы не подарить одно и то же.\n"
    "• Автор вишлиста не видит, кто и что забронировал — сюрприз сохраняется!\n\n"
    f"{em('friends')} <b>Друзья, подписки и подписчики</b>\n"
    "• /friends — взаимные друзья (видят публичные вишлисты друг друга).\n"
    "• /following — люди, на которых вы подписаны.\n"
    "• /followers — люди, подписавшиеся на вас (нажмите «Подписаться в ответ», чтобы стать друзьями).\n"
    "• В настройках любого контакта можно задать удобный ник, видимый только вам."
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
    "Если нужна подсказка — загляни в /help.\n"
    "Выбери раздел ниже:"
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
    "Используйте стрелки напротив нужного вишлиста, чтобы переместить его:"
)

WISHLIST_VISIBILITY_PUBLIC = f"Публичный {em('public')} (виден всем друзьям)"
WISHLIST_VISIBILITY_PRIVATE = f"Приватный {em('private')} (только по ссылке)"
WISHLIST_VISIBILITY_CHANGED_PUBLIC = (
    "Вишлист стал публичным — его увидят все ваши друзья!"
)
WISHLIST_VISIBILITY_CHANGED_PRIVATE = (
    "Вишлист стал приватным — его увидят только те, кому вы скинули ссылку."
)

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
    "Используйте стрелки напротив нужного желания, чтобы переместить его:"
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
WISHLIST_PICK_EXISTING_EMPTY = (
    "У вас нет других желаний, которых ещё нет в вишлисте «{title}».\n"
    "Создайте новое желание!"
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
    "📍 Где найти: Тридевятое царство\n\n"
    "Наушники\n"
    "💰 Цена - 5000</code>"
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
    "🔗 Ссылка - «ссылка»</code>\n"
    "<i>(поддерживаются вшитые ссылки и форматирование!)</i>"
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
    f"{em('friends')} <b>Ваши друзья</b> (всего: {{total}}):\n\n"
    "Выберите друга, чтобы посмотреть его публичные и доступные вам вишлисты:"
)
FRIENDS_EMPTY = (
    f"{em('friends')} <b>Ваши друзья</b>\n\n"
    "У вас пока нет друзей. Добавьте друга по ссылке или откройте чужой вишлист!"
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
FRIEND_REMOVED = "Пользователь удалён из списка друзей."

FRIEND_WISHLISTS_HEADER = (
    f"{em('profile')} <b>Вишлисты друга: {{name}}</b>\n\n"
    "Здесь показаны публичные вишлисты друга и те, которыми он с вами поделился:"
)
FRIEND_WISHLISTS_EMPTY = f"{em('profile')} <b>{{name}}</b>\n\nЭтот друг пока не делился с вами вишлистами (или они пусты)."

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
