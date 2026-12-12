import asyncio
import time

from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter

from ...keyboards.inline import button, menu
from ...misc import texts as t
from ...states.forms import Flow
from ...utils.ui import e

jobs = set()


async def begin(ui):
    await ui.state.set_data({})
    await ui.state.set_state(Flow.broadcast)
    await ui.show(t.CAST_INPUT,menu([button(t.CANCEL,'cancel')]))


async def preview(ui):
    text=(ui.event.text or '').strip()
    if not 1 <= len(text.encode('utf-16-le'))//2 <= 3500:
        return await ui.show(t.CAST_INPUT,menu([button(t.CANCEL,'cancel')]))
    nonce=time.time_ns()
    await ui.state.set_data({'text':text,'nonce':nonce})
    await ui.state.set_state(Flow.confirm_broadcast)
    await ui.show(t.CAST_PREVIEW.format(e(text)),menu([button(t.CAST_CONFIRM,'castyes',nonce,style='danger')],[button(t.CANCEL,'cancel')]))


async def confirm(ui,nonce):
    data=await ui.state.get_data()
    if await ui.state.get_state()!=Flow.confirm_broadcast.state or data.get('nonce')!=nonce:
        return await ui.denied()
    await ui.browse()
    task=asyncio.create_task(deliver(ui,data['text']))
    jobs.add(task)
    task.add_done_callback(jobs.discard)
    await ui.show(t.CAST_STARTED)


async def deliver(ui,text):
    sent=failed=0
    for row in ui.db.rows("SELECT id FROM users ORDER BY id"):
        try:
            try:
                await ui.bot.send_message(row['id'],text,parse_mode=None)
            except TelegramRetryAfter as ex:
                await asyncio.sleep(ex.retry_after+1)
                await ui.bot.send_message(row['id'],text,parse_mode=None)
            sent+=1
        except TelegramAPIError:
            failed+=1
        await asyncio.sleep(0.06)
    try:
        await ui.bot.send_message(ui.uid,t.CAST_RESULT.format(sent,failed))
    except TelegramAPIError:
        return
