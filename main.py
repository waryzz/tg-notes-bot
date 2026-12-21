import os 
import logging
import asyncio 
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from data.database import Database
from services.logger import setup_logger

from handlers.main import rt as main_rt
from handlers.search import rt as search_rt

load_dotenv()

dp = Dispatcher()
bot = Bot(token=os.getenv("BOT_TOKEN"))
default = DefaultBotProperties(parse_mode=ParseMode.HTML)

logger = logging.getLogger()

async def main(): 
	repo = Database()
	await repo.connection()

	dp["repo"] = repo

	dp.include_router(main_rt)
	dp.include_router(search_rt)

	try:
		await dp.start_polling(bot)
	finally: 
		await repo.close()

if __name__ == "__main__": 
	setup_logger()
	logger.info("✅ Бот запустился")
	try:
		asyncio.run(main())
	except KeyboardInterrupt: 
		logger.info("❌ Бот завершил свою работу")