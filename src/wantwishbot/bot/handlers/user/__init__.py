"""User handlers router."""

from aiogram import Router

from wantwishbot.bot.handlers.user.friends import router as friends_router
from wantwishbot.bot.handlers.user.profile import router as profile_router
from wantwishbot.bot.handlers.user.quick_start import router as quick_start_router
from wantwishbot.bot.handlers.user.shared import router as shared_router
from wantwishbot.bot.handlers.user.start import router as start_router
from wantwishbot.bot.handlers.user.wish_folders import router as wish_folders_router
from wantwishbot.bot.handlers.user.wish_selection import router as wish_selection_router
from wantwishbot.bot.handlers.user.wishes import router as wishes_router
from wantwishbot.bot.handlers.user.wishes_bulk import router as wishes_bulk_router
from wantwishbot.bot.handlers.user.wishlist_io import router as wishlist_io_router
from wantwishbot.bot.handlers.user.wishlist_sections import (
    router as wishlist_sections_router,
)
from wantwishbot.bot.handlers.user.wishlist_selection import (
    router as wishlist_selection_router,
)
from wantwishbot.bot.handlers.user.wishlists import router as wishlists_router

router = Router(name="user")
router.include_router(start_router)
router.include_router(wishes_bulk_router)
router.include_router(wish_folders_router)
router.include_router(wish_selection_router)
router.include_router(wishlist_sections_router)
router.include_router(wishlist_selection_router)
router.include_router(wishlist_io_router)
router.include_router(wishlists_router)
router.include_router(wishes_router)
router.include_router(shared_router)
router.include_router(friends_router)
router.include_router(profile_router)
router.include_router(quick_start_router)
