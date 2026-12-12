from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ..misc import texts as t


def button(label, action, *args, **kwargs):
    return InlineKeyboardButton(text=str(label), callback_data=":".join(map(str, (action, *args))), **kwargs)


def keyboard(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def menu(*rows):
    return [*rows, [button(t.MENU, "menu")]]


def page(rows, total, index, action, *args, extra=()):
    pages = max(1, (total + 4) // 5)
    nav = []
    if index:
        nav.append(button(t.PREV, action, *args, index - 1))
    if pages > 1:
        nav.append(button(t.PAGE.format(index + 1, pages), "noop"))
    if index + 1 < pages:
        nav.append(button(t.NEXT, action, *args, index + 1))
    return menu(*rows, *extra) + ([nav] if nav else [])
