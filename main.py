import os 
import logging
import asyncio 
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.utils.token import TokenValidationError
from aiogram.client.default import DefaultBotProperties

from data.database import Database
from services.middleware import UserMid
from services.logger import setup_logger

from handlers import router

load_dotenv()

dp = Dispatcher()
token = os.getenv("BOT_TOKEN")
logger = logging.getLogger("Main")
default = DefaultBotProperties(parse_mode=ParseMode.HTML)
if not token: 
	raise SystemExit("❌ Не найден BOT_TOKEN. Добавь токен в файл .env")

try:
	bot = Bot(token=token)
except TokenValidationError: 
	raise SystemExit("❌ Неверный формат BOT_TOKEN. Проверь токен")


async def main(): 
	repo = Database()
	await repo.connection()
	dp["repo"] = repo
	dp.include_router(router)
	dp.message.middleware(UserMid())
	dp.callback_query.middleware(UserMid())
	try:
		await dp.start_polling(bot)
	finally: 
		await repo.close()
		logger.info("❌ Бот завершил свою работу")

if __name__ == "__main__": 
	setup_logger()
	logger.info("✅ Бот запустился")
	try:
		asyncio.run(main())
	except KeyboardInterrupt: 
		logger.info("❌ Бот завершил свою работу")