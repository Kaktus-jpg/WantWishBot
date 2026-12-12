import logging
import re

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, ErrorEvent, Message

from ..misc import texts as t
from ..misc.settings import ADMIN_IDS
from ..states.forms import Flow
from ..utils.ui import UI
from .admin import broadcast, panel
from .user import friends, menu, profile, wishes, wishlists

router=Router()
router.message.filter(F.chat.type==ChatType.PRIVATE, F.from_user)
router.callback_query.filter(F.message.chat.type==ChatType.PRIVATE)
ADMIN={'panel': panel.panel, 'stats': panel.stats, 'debug': panel.toggle, 'broadcast': broadcast.begin, 'castyes': broadcast.confirm}
ACTIONS={
    'menu': menu.home, 'cancel': menu.home, 'help': menu.help_screen,
    'lists':lambda ui,owner=0,index=0: wishlists.lists(ui, index, owner),
    'wishes': wishes.gallery, 'list': wishlists.show_list, 'wish': wishes.card,
    'friends': friends.friends, 'profile': profile.profile, 'newlist': wishlists.new_list,
    'addwish': wishes.new, 'pick':lambda ui, lid, index=0: wishes.gallery(ui, 0, index, lid),
    'target': wishes.targets, 'link': wishes.attach, 'detach': wishes.detach,
    'share': wishlists.share, 'revoke': wishlists.revoke,
    'revokeyes':lambda ui,lid: wishlists.revoke(ui, lid, True), 'addfriend': friends.add_friend,
    'book':lambda ui,lid,wid: wishes.reserve(ui, lid, wid, False),
    'unbook':lambda ui,lid,wid: wishes.reserve(ui, lid, wid, True),
    'done':lambda ui,wid,lid: wishes.status(ui, wid, lid, True),
    'active':lambda ui,wid,lid: wishes.status(ui, wid, lid, False),
    'skip':lambda ui,step=None: wishes.input_wish(ui, True, step), **ADMIN,
}


async def dispatch(ui,action,args=()):
    if action=='noop':
        return
    if action not in ACTIONS or (action in ADMIN and ui.uid not in ADMIN_IDS):
        return await ui.denied()
    panel.record(action)
    await ACTIONS[action](ui,*args)


@router.callback_query()
async def callback(event: CallbackQuery,bot,state,db):
    await event.answer()
    ui=UI(event,bot,state,db)
    db.user(event.from_user)
    if not event.data or not re.fullmatch(r'[a-z]+(?::[0-9]{1,19}){0,4}',event.data):
        return await ui.denied()
    action,*raw=event.data.split(':')
    args=tuple(int(x) for x in raw)
    if any(x>2**63-1 for x in args):
        return await ui.denied()
    await dispatch(ui,action,args)


@router.message(Command(*t.COMMANDS,ignore_case=True))
async def commands(event: Message,command: CommandObject,bot,state,db):
    ui=UI(event,bot,state,db)
    db.user(event.from_user)
    action=command.command.lower()
    if action=='start':
        await ui.browse()
        if command.args:
            if not re.fullmatch(r'[A-Za-z0-9_-]{32}',command.args):
                return await ui.denied()
            return await friends.start(ui, command.args)
        return await menu.home(ui)
    data=await state.get_data()
    lid,wid=data.get('lid',0),data.get('wid',0)
    if action=='fulfilled':
        return await dispatch(ui,'wishes',(2,0))
    if action=='addwish':
        lid=lid if lid and wishes.owns_list(ui, lid) else 0
        return await dispatch(ui,'addwish',(lid,))
    contextual={
        'share':(lid,), 'revoke':(lid,), 'addfriend':(lid,), 'book':(lid,wid),
        'unbook':(lid,wid), 'done':(wid,lid), 'active':(wid,lid), 'detach':(lid,wid),
    }
    if action=='attach':
        if wid:
            return await dispatch(ui,'target',(wid,0))
        if lid:
            return await dispatch(ui,'pick',(lid,0))
        return await ui.denied()
    if action in contextual:
        args=contextual[action]
        if not args[0] or (action in ('book','unbook','detach') and not wid):
            return await ui.denied()
        return await dispatch(ui,action,args)
    await dispatch(ui,action)


@router.message(Flow.wishlist)
@router.message(Flow.wish)
@router.message(Flow.broadcast)
async def form(event: Message,bot,state,db):
    ui=UI(event,bot,state,db)
    if (event.text or '').startswith('/'):
        return await ui.show(t.UNKNOWN)
    current=await state.get_state()
    panel.record('form_input')
    if current==Flow.wishlist.state:
        await wishlists.save_list(ui)
    elif current==Flow.wish.state:
        await wishes.input_wish(ui)
    elif ui.uid in ADMIN_IDS:
        await broadcast.preview(ui)


@router.message()
async def fallback(event: Message,bot,state,db):
    ui=UI(event,bot,state,db)
    db.user(event.from_user)
    await ui.show(t.UNKNOWN)


@router.error()
async def error(event: ErrorEvent, bot):
    logging.getLogger(__name__).error('Update failed: %s',type(event.exception).__name__)
    update=event.update
    msg=update.message or (update.callback_query and update.callback_query.message)
    if msg and msg.chat.type==ChatType.PRIVATE:
        from aiogram.exceptions import TelegramAPIError

        try:
            await bot.send_message(msg.chat.id,t.ERROR)
        except TelegramAPIError:
            pass
    return True
