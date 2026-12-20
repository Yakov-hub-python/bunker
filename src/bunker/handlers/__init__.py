from aiogram import Router

from .start import router as start_router
from .lobby import router as lobby_router
from .gameplay import router as gameplay_router
from .callbacks import router as callbacks_router

router = Router()
router.include_routers(
    start_router,
    lobby_router,
    gameplay_router,
    callbacks_router,
)