from ...keyboards.inline import button
from ...misc import texts as t
from ...misc.settings import ADMIN_IDS


async def home(ui):
    await ui.browse()
    await ui.show(t.HOME,[[button(t.LISTS,'lists',0,0),button(t.WISHES,'wishes',0,0)],
        [button(t.FRIENDS,'friends',0),button(t.PROFILE,'profile')]])


async def help_screen(ui):
    commands=t.SEP.join(t.COMMAND_LINE.format(k,v) for k,v in t.COMMANDS.items()
        if ui.uid in ADMIN_IDS or k not in ('panel','stats','debug','broadcast'))
    await ui.show(t.HELP.format(commands))
