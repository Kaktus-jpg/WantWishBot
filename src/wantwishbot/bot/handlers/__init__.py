"""Routers for user and admin handlers."""

from aiogram import Router

from wantwishbot.bot.handlers.admin import router as admin_router
from wantwishbot.bot.handlers.user import router as user_router

router = Router(name="root")
router.include_router(admin_router)
router.include_router(user_router)
