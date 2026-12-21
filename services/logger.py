import logging 
import sys 
from pathlib import Path

# Загрузка логера
def setup_logger(): 
    Path("logs").mkdir(exist_ok=True)

    logging.basicConfig(
        level=logging.INFO, 
        format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("logs/bot.log", encoding="utf-8")
        ]
    )

    # Глушилка для логгов aiogram
    for name in ("aiogram.event", "aiogram.dispatcher", "aiogram.middlewares"):
        logging.getLogger(name).setLevel(logging.WARNING)

