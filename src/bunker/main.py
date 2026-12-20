import asyncio
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiohttp import web

from .config import check_content, BOT_TOKEN, ADMIN_ID
from .handlers import router

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()
dp.include_router(router)


# ============ HEALTH-CHECK ============

async def health(request: web.Request) -> web.Response:
    return web.Response(text="ok")


def create_web_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    return app


async def start_web() -> web.AppRunner:
    """Запускает HTTP-сервер на PORT (Render задаёт его сам)."""
    app = create_web_app()
    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    print(f"Health-check server on http://0.0.0.0:{port}")
    return runner


# ============ ЗАПУСК ============

async def main():
    check_content()
    await bot.send_message(ADMIN_ID, "Бот запущен!")

    runner = await start_web()

    try:
        await dp.start_polling(bot)
    except (KeyboardInterrupt, SystemExit):
        print("Завершение работы...")
    finally:
        await runner.cleanup()
        await bot.session.close()


def cli():
    asyncio.run(main())


if __name__ == "__main__":
    cli()