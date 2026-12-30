from aiogram import Router, F 
from aiogram.types import CallbackQuery

from locales import ru as t 
from data.database import Database
from keyboards.inline import archive_list_kb, archive_note_nav_kb, notes_kb


rt = Router()


# Обработчик раздела архив
@rt.callback_query(F.data.startswith("archive:"))
async def archive_hand(cl: CallbackQuery, repo: Database, user):
	action = cl.data.split(":")[1]

	if len(cl.data.split(":")) == 2: 

		# Главное меню архива
		if action == "main":
			data = await repo.get_archive_note(user["user_id"])

			await cl.message.edit_text(t.archive, reply_markup=archive_list_kb(data))

	elif len(cl.data.split(":")) == 3: 
		note_id = cl.data.split(":")[2]

		# Отображение информации о заметке 
		if action == "note": 
			data = await repo.get_archive_note_info(note_id, user['user_id'])

			text = t.note_info.format(
					text = data["text"],
					category = data["category"],
					status = "⬜️ в работе" if int(data["done"]) == 0 else "✅ выполнено",
					date=data["created_at"]
				)

			await cl.message.edit_text(text, reply_markup=archive_note_nav_kb(note_id))

		# Удаление заметки
		elif action == "delete":
			await repo.delete_archive_note(note_id, user["user_id"])
			data = await repo.get_archive_note(user["user_id"])

			await cl.message.edit_text(t.archive, reply_markup=archive_list_kb(data))

		# 
		elif action == "reset": 
			note_id = await repo.reset_note(note_id, user["user_id"])

			info = await repo.get_note(note_id, user["user_id"])

			text = t.note_info.format(
				text = info["text"],
				category = info["category"],
				status = "⬜️ в работе" if int(info["done"]) == 0 else "✅ выполнено",
				date=info["created_at"]
			)

			await cl.message.edit_text(text, reply_markup=notes_kb(info))

	await cl.answer()