"""Admin handlers router."""

from aiogram import Router

from wantwishbot.bot.handlers.admin.broadcast import router as broadcast_router
from wantwishbot.bot.handlers.admin.debug import router as debug_router
from wantwishbot.bot.handlers.admin.panel import router as panel_router
from wantwishbot.bot.handlers.admin.stats import router as stats_router
from wantwishbot.bot.utils.filters import IsAdminFilter

router = Router(name="admin")
router.message.filter(IsAdminFilter())
router.callback_query.filter(IsAdminFilter())

router.include_router(panel_router)
router.include_router(stats_router)
router.include_router(debug_router)
router.include_router(broadcast_router)
