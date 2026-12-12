from ...keyboards.inline import button, menu, page
from ...misc import texts as t
from ...utils.ui import name, slice_page
from .wishlists import show_list


async def friends(ui,index=0):
    rows=ui.db.rows("SELECT u.* FROM users u JOIN friends f ON f.owner=u.id WHERE f.viewer=? ORDER BY u.id",ui.uid)
    subset,index=slice_page(rows,index)
    await ui.browse()
    await ui.show(t.SEP.join((t.BLOCK.format(t.FRIENDS),t.FRIEND_HINT)),page(
        [[button(t.AT.format(r['username']) if r['username'] else name(r),'lists',r['id'],0)] for r in subset],len(rows),index,'friends'))


async def add_friend(ui,lid):
    row=ui.db.wishlist(ui.uid,lid)
    if not row or row['owner']==ui.uid:
        return await ui.denied()
    ui.db.write("INSERT OR IGNORE INTO friends VALUES(?,?)",ui.uid,row['owner'])
    await ui.browse(lid=lid)
    await ui.show(t.FOLLOWED,menu([button(t.BACK,'list',lid,0)],[button(t.FRIENDS,'friends',0)]))


async def start(ui,token):
    row=ui.db.open_token(ui.uid,token)
    if not row:
        return await ui.denied()
    await show_list(ui,row['id'])
