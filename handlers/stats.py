from aiogram import Router, F 
from aiogram.types import CallbackQuery

from locales import ru as t
from data.database import Database
from keyboards.inline import stats_nav_kb


rt = Router()


# Обработчик статистики
@rt.callback_query(F.data.startswith("stats:"))
async def stats(cl: CallbackQuery, repo: Database): 
	action = cl.data.split(":")[1]
	data = await repo.get_stats(cl.from_user.id)

	if action == "main": 
		text = t.stats.format(
			count_notes = data["count_notes"],
			completed = data["completed"],
			completed_percent = data["completed_percent"],
			category_count = data["category_count"]
		)

		await cl.message.edit_text(text, reply_markup=stats_nav_kb())
	await cl.answer()
