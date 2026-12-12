from ...misc import texts as t
from ...utils.ui import e, name


async def profile(ui):
    r=ui.db.one("SELECT * FROM users WHERE id=?",ui.uid)
    counts=[ui.db.one(f"SELECT COUNT(*) FROM {table} WHERE {column}=?",ui.uid)[0] for table,column in (
        ('lists','owner'),('wishes','owner'),('friends','viewer'))]
    await ui.browse()
    await ui.show(t.PROFILE_TEXT.format(e(name(r)),e(t.AT.format(r['username'])) if r['username'] else '',e(r['joined']),*counts))
