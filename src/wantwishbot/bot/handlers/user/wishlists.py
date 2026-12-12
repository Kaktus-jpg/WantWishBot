import secrets

from aiogram.types import InlineKeyboardButton
from aiogram.utils.deep_linking import create_start_link

from ...keyboards.inline import button, menu, page
from ...misc import texts as t
from ...states.forms import Flow
from ...utils.ui import e, name, slice_page


async def lists(ui, index=0, owner=0):
    if owner:
        friend = ui.db.one("SELECT u.* FROM friends f JOIN users u ON u.id=f.owner WHERE f.viewer=? AND f.owner=?", ui.uid,owner)
        if not friend:
            return await ui.denied()
        rows = ui.db.rows("SELECT l.* FROM lists l JOIN access a ON a.list_id=l.id WHERE a.viewer=? AND l.owner=? ORDER BY l.id", ui.uid,owner)
        header = t.FRIEND_LIST.format(e(name(friend)))
        extras = ([button(t.BACK,'friends',0)],)
    else:
        rows = ui.db.rows("SELECT * FROM lists WHERE owner=? ORDER BY id", ui.uid)
        header = t.LISTS
        extras = ([button(t.NEW_LIST,'newlist')],)
    subset, index = slice_page(rows,index)
    await ui.browse()
    await ui.show(t.BLOCK.format(header) if rows else t.SEP.join((header,t.EMPTY)), page(
        [[button(r['title'],'list',r['id'],0)] for r in subset],len(rows),index,'lists',owner,extra=extras))


async def show_list(ui,lid,index=0):
    row = ui.db.wishlist(ui.uid,lid)
    if not row:
        return await ui.denied()
    owned = row['owner'] == ui.uid
    if owned:
        rows = ui.db.rows("SELECT w.id,w.title FROM wishes w JOIN items i ON i.wish_id=w.id WHERE i.list_id=? ORDER BY w.id",lid)
        extras = ([button(t.ADD,'pick',lid,0)], [button(t.SHARE,'share',lid),button(t.REVOKE,'revoke',lid)], [button(t.BACK,'lists',0,0)])
    else:
        rows = ui.db.rows("SELECT w.id,w.title,w.done,b.wish_id IS NOT NULL AS booked FROM wishes w JOIN items i ON i.wish_id=w.id LEFT JOIN bookings b ON b.wish_id=w.id WHERE i.list_id=? ORDER BY w.id",lid)
        extras = ([button(t.FOLLOW,'addfriend',lid)], [button(t.BACK,'friends',0)])
    subset,index = slice_page(rows,index)
    buttons = []
    for r in subset:
        label = r['title']
        if not owned and (r['done'] or r['booked']):
            label = t.TAG.format(label,t.DONE if r['done'] else t.BOOKED)
        buttons.append([button(label,'wish',r['id'],lid,index)])
    header = t.LIST_HEADER.format(e(row['title']),e(name(row)))
    await ui.browse(lid=lid)
    await ui.show(header if rows else t.SEP.join((header,t.EMPTY)),page(buttons,len(rows),index,'list',lid,extra=extras))


async def new_list(ui):
    await ui.state.set_data({})
    await ui.state.set_state(Flow.wishlist)
    await ui.show(t.LIST_PROMPT,menu([button(t.CANCEL,'cancel')]))


async def save_list(ui):
    title = (ui.event.text or '').strip()
    if not 1 <= len(title) <= 60:
        return await ui.show(t.INPUT,menu([button(t.CANCEL,'cancel')]))
    lid,_ = ui.db.write("INSERT INTO lists(owner,title) VALUES(?,?)",ui.uid,title)
    await show_list(ui,lid)


async def share(ui,lid):
    row = ui.db.wishlist(ui.uid,lid)
    if not row or row['owner'] != ui.uid:
        return await ui.denied()
    if not row['token']:
        ui.db.write("UPDATE lists SET token=? WHERE id=? AND owner=? AND token IS NULL",secrets.token_urlsafe(24),lid,ui.uid)
        row = ui.db.wishlist(ui.uid,lid)
    link = await create_start_link(ui.bot,row['token'])
    await ui.browse(lid=lid)
    await ui.show(t.SHARE_TEXT.format(e(link)),menu([InlineKeyboardButton(text=t.OPEN_LINK,url=link)],[button(t.BACK,'list',lid,0)]))


async def revoke(ui,lid,confirmed=False):
    row=ui.db.wishlist(ui.uid,lid)
    if not row or row['owner'] != ui.uid:
        return await ui.denied()
    if confirmed:
        ui.db.revoke(ui.uid,lid)
        return await show_list(ui,lid)
    await ui.show(t.REVOKE_CONFIRM,menu([button(t.REVOKE,'revokeyes',lid,style='danger')],[button(t.BACK,'list',lid,0)]))
