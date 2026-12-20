from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
import asyncio

from .config import check_content, BOT_TOKEN, ADMIN_ID
from .handlers import router

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp  = Dispatcher()

dp.include_router(router)

async def main():
    check_content()
    await bot.send_message(ADMIN_ID, 'Бот запущен!')
    
    try:
        await dp.start_polling(bot)
    except (KeyboardInterrupt, SystemExit):
        print("Завершение работы...")
    finally:
        await bot.session.close()

def cli():
    asyncio.run(main())

if __name__ == '__main__':
    cli()