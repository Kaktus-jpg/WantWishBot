import logging

from ...keyboards.inline import button, menu
from ...misc import texts as t

log = logging.getLogger('wantwishbot.actions')
debug = False


async def panel(ui):
    await ui.browse()
    await ui.show(t.PANEL,menu([button(t.STATS,'stats')],[button(t.DEBUG,'debug')],[button(t.CAST,'broadcast')]))


async def stats(ui):
    with ui.db.connect() as con:
        row=con.execute("""SELECT (SELECT COUNT(*) FROM users),(SELECT COUNT(*) FROM lists),
            (SELECT COUNT(*) FROM wishes),(SELECT COUNT(*) FROM friends)""").fetchone()
    await ui.show(t.STATS_TEXT.format(*row),menu([button(t.BACK,'panel')]))


async def toggle(ui):
    global debug
    debug=not debug
    await ui.show(t.DEBUG_STATUS.format(t.ON if debug else t.OFF),menu([button(t.BACK,'panel')]))


def record(action):
    if debug:
        log.info('action=%s','private_action' if action in ('book','unbook') else action)
