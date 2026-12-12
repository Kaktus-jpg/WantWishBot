from ...keyboards.inline import button, menu, page
from ...misc import texts as t
from ...states.forms import Flow
from ...utils.ui import e, slice_page
from .wishlists import show_list


FIELDS = {'title':60,'photo':None,'description':240,'price':40,'source':120}


def owns_list(ui,lid):
    return ui.db.one("SELECT 1 FROM lists WHERE id=? AND owner=?",lid,ui.uid)


async def gallery(ui, mode=0,index=0,lid=0):
    if lid and not owns_list(ui,lid):
        return await ui.denied()
    rows=ui.db.rows("""SELECT * FROM wishes w WHERE owner=? AND (?=0 OR done=?-1)
        AND NOT EXISTS(SELECT 1 FROM items WHERE list_id=? AND wish_id=w.id) ORDER BY id""",ui.uid,mode,mode,lid)
    subset,index=slice_page(rows,index)
    if lid:
        buttons=[[button(r['title'],'link',lid,r['id'])] for r in subset]
        extras=([button(t.NEW_WISH,'addwish',lid)],[button(t.BACK,'list',lid,0)])
        nav=('pick',lid)
    else:
        buttons=[[button(t.TAG.format(r['title'],t.DONE) if r['done'] else r['title'],'wish',r['id'],0,index,mode)] for r in subset]
        extras=([button(t.ALL,'wishes',0,0),button(t.ACTIVE_ONLY,'wishes',1,0),button(t.DONE,'wishes',2,0)],[button(t.NEW_WISH,'addwish',0)])
        nav=('wishes',mode)
    await ui.browse(lid=lid)
    title=t.PICK if lid else t.WISHES
    await ui.show(title if rows else t.SEP.join((title,t.EMPTY)),page(buttons,len(rows),index,*nav,extra=extras))


async def card(ui,wid,lid=0,index=0,mode=0):
    if lid:
        l=ui.db.wishlist(ui.uid,lid)
        if not l or not ui.db.one("SELECT 1 FROM items WHERE list_id=? AND wish_id=?",lid,wid):
            return await ui.denied()
        r=ui.db.one("SELECT * FROM wishes WHERE id=? AND owner=?",wid,l['owner'])
    else:
        r=ui.db.one("SELECT * FROM wishes WHERE id=? AND owner=?",wid,ui.uid)
    if not r:
        return await ui.denied()
    owned=r['owner']==ui.uid
    parts=[t.BLOCK.format(e(r['title']))]
    for key,template in [('description',t.DESCRIPTION),('price',t.PRICE),('source',t.SOURCE)]:
        if r[key]:
            parts.append(template.format(e(r[key])))
    rows=[]
    if owned:
        parts.append(t.DONE if r['done'] else t.ACTIVE)
        rows.append([button(t.ACTIVE_SET if r['done'] else t.DONE_SET,'active' if r['done'] else 'done',wid,lid)])
        rows.append([button(t.ATTACH,'target',wid,0)])
        if lid:
            rows.append([button(t.DETACH,'detach',lid,wid)])
    else:
        booking=ui.db.one("SELECT guest=? AS mine FROM bookings WHERE wish_id=?",ui.uid,wid)
        if r['done']:
            parts.append(t.DONE)
        elif booking:
            parts.append(t.MINE if booking['mine'] else t.BOOKED)
        else:
            parts.append(t.FREE)
        if booking and booking['mine']:
            rows.append([button(t.UNBOOK,'unbook',lid,wid)])
        elif not booking and not r['done']:
            rows.append([button(t.BOOK,'book',lid,wid,style='success')])
    rows.append([button(t.BACK,'list',lid,index) if lid else button(t.BACK,'wishes',mode,index)])
    await ui.browse(lid=lid,wid=wid)
    await ui.show(t.SEP.join(parts),menu(*rows),r['photo'])


async def targets(ui,wid,index=0):
    if not ui.db.one("SELECT 1 FROM wishes WHERE id=? AND owner=?",wid,ui.uid):
        return await ui.denied()
    rows=ui.db.rows("SELECT * FROM lists l WHERE owner=? AND NOT EXISTS(SELECT 1 FROM items WHERE list_id=l.id AND wish_id=?) ORDER BY id",ui.uid,wid)
    subset,index=slice_page(rows,index)
    await ui.show(t.TARGET if rows else t.EMPTY,page([[button(r['title'],'link',r['id'],wid)] for r in subset],len(rows),index,'target',wid,extra=([button(t.BACK,'wish',wid,0,0)],)))


async def attach(ui,lid,wid):
    if not ui.db.attach(ui.uid,lid,wid):
        return await ui.denied()
    await show_list(ui,lid)


async def detach(ui,lid,wid):
    with ui.db.connect() as con:
        con.execute("""DELETE FROM items WHERE list_id=? AND wish_id=?
            AND EXISTS(SELECT 1 FROM lists WHERE id=? AND owner=?)""",(lid,wid,lid,ui.uid))
        con.execute("""DELETE FROM bookings WHERE wish_id=? AND EXISTS(SELECT 1 FROM wishes WHERE id=? AND owner=?)
            AND NOT EXISTS(SELECT 1 FROM items i JOIN access a ON a.list_id=i.list_id
                WHERE i.wish_id=bookings.wish_id AND a.viewer=bookings.guest)""",(wid,wid,ui.uid))
    await show_list(ui,lid)


async def status(ui,wid,lid,done):
    if lid and (not owns_list(ui,lid) or not ui.db.one("SELECT 1 FROM items WHERE list_id=? AND wish_id=?",lid,wid)):
        return await ui.denied()
    if not ui.db.write("UPDATE wishes SET done=? WHERE id=? AND owner=?",int(done),wid,ui.uid)[1]:
        return await ui.denied()
    await card(ui,wid,lid)


async def reserve(ui,lid,wid,release):
    changed=ui.db.reserve(ui.uid,lid,wid,release)
    if not changed:
        await ui.bot.send_message(ui.uid,t.BUSY)
    await card(ui,wid,lid)


async def new(ui,lid=0):
    if lid and not owns_list(ui,lid):
        return await ui.denied()
    await ui.state.set_data({'lid':lid,'step':0})
    await ui.state.set_state(Flow.wish)
    await prompt(ui,0)


async def prompt(ui,step,error=False):
    rows=([button(t.SKIP,'skip',step)],) if step else ()
    text=t.PROMPTS[list(FIELDS)[step]]
    await ui.show(t.SEP.join((t.INPUT,text)) if error else text,menu(*rows,[button(t.CANCEL,'cancel')]))


async def input_wish(ui,skip=False,expected=None):
    if await ui.state.get_state() != Flow.wish.state:
        return await ui.denied()
    data=await ui.state.get_data()
    step=data['step']
    if expected is not None and step!=expected:
        return
    field=list(FIELDS)[step]
    if skip:
        if not step:
            return await prompt(ui,step,True)
        value=None
    elif field=='photo':
        if not ui.event.photo:
            return await prompt(ui,step,True)
        value=ui.event.photo[-1].file_id
    else:
        value=(ui.event.text or '').strip()
        if not 1 <= len(value.encode('utf-16-le'))//2 <= FIELDS[field]:
            return await prompt(ui,step,True)
    data[field]=value
    if step+1<len(FIELDS):
        await ui.state.set_data({**data,'step':step+1})
        return await prompt(ui,step+1)
    wid=ui.db.create_wish(ui.uid,data['lid'],data)
    if not wid:
        await ui.browse()
        return await ui.denied()
    await card(ui,wid,data['lid'])
