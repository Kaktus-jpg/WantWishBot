from dataclasses import dataclass
from html import escape

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..database.requests import Database
from ..keyboards.inline import keyboard, menu
from ..misc import texts as t
from ..states.forms import Flow


def e(value):
    return escape(str(value), quote=False)


def name(row):
    return t.USER.format(row['first'], row['last'] or '').strip()


@dataclass
class UI:
    event: Message | CallbackQuery
    bot: Bot
    state: FSMContext
    db: Database

    @property
    def uid(self):
        return self.event.from_user.id

    async def show(self, text, rows=None, photo=None):
        markup = keyboard(rows if rows is not None else menu())
        if isinstance(self.event, CallbackQuery) and isinstance(self.event.message, Message):
            previous = self.event.message
            try:
                if previous.photo and photo and previous.photo[-1].file_id == photo:
                    await previous.edit_caption(caption=text, reply_markup=markup)
                    return
                if previous.text and not photo:
                    await previous.edit_text(text, reply_markup=markup)
                    return
            except TelegramBadRequest as ex:
                if 'message is not modified' in ex.message.lower():
                    return
            try:
                await previous.edit_reply_markup(reply_markup=None)
            except TelegramBadRequest:
                pass
        if photo:
            await self.bot.send_photo(self.uid, photo, caption=text, reply_markup=markup)
        else:
            await self.bot.send_message(self.uid, text, reply_markup=markup)

    async def browse(self, **data):
        await self.state.set_data(data)
        await self.state.set_state(Flow.browse)

    async def denied(self):
        await self.show(t.DENIED)


def slice_page(rows, index):
    index = min(max(0, index), max(0, (len(rows) - 1) // 5))
    return rows[index * 5 : index * 5 + 5], index
