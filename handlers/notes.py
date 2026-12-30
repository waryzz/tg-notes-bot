import logging
from aiogram import Router, F 
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup 
from aiogram.exceptions import TelegramBadRequest

from locales import ru as t 
from data.database import Database
from keyboards.inline import stats_nav_kb, notes_list_kb, notes_kb, edit_kb, cancel_kb, archive_list_kb


rt = Router()
logger = logging.getLogger()


# Состояния
class NotesState(StatesGroup):
	text = State()
	category = State()
	edit_text = State()
	edit_category = State()
	awaitt = State()


# Обработчик функций заметок  
@rt.callback_query(F.data.startswith("notes:"))
async def notes(cl: CallbackQuery, state: FSMContext, repo: Database): 
	action = cl.data.split(":")[1]

	# Создание заметки
	if action == "add": 
		ms = await cl.message.edit_text(t.add_notes, reply_markup=cancel_kb())
		await state.set_state(NotesState.text)
		await state.update_data(ms_id = ms.message_id)

	# Отображение списка заметок
	elif action == "list": 
		stats = await repo.get_stats(cl.from_user.id)
		text = t.notes_list.format(number=stats["count_notes"])
		data = await repo.get_notes(cl.from_user.id)
		data_storage = await repo.get_archive_note(cl.from_user.id)
		await cl.message.edit_text(text, reply_markup=notes_list_kb(data, data_storage))
		await state.clear()

	# Изменение параметров заметки 
	elif action == "edit": 
		data = await state.get_data()

		await cl.message.edit_text(t.edit_text, reply_markup=edit_kb(data["id"]))


# Обработчик кнопок изменения заметки 
@rt.callback_query(F.data.startswith("notes_edit:"))
async def edit_notes(cl: CallbackQuery, state: FSMContext, repo: Database): 
	action = cl.data.split(":")[1]

	# Изменение текста заметки
	if action == "text": 
		await state.set_state(NotesState.edit_text)
		ms = await cl.message.edit_text(t.edit_note_text, reply_markup= cancel_kb())
		await state.update_data(ms_id = ms.message_id)

	# Изменение категории заметки
	elif action == "category": 
		await state.set_state(NotesState.edit_category)
		ms = await cl.message.edit_text(t.edit_note_category,  reply_markup= cancel_kb())
		await state.update_data(ms_id = ms.message_id)


# Обработчик данных о заметки 
@rt.callback_query(F.data.startswith("note:"))
async def note_info(cl: CallbackQuery, repo: Database, state: FSMContext): 
	id = cl.data.split(":")[1]
	info = await repo.get_note(id, cl.from_user.id)

	if info is None: 
		return await cl.message.edit_text(t.error_none_data, reply_markup=cancel_kb())

	text = t.note_info.format(
		text = info["text"],
		category = info["category"],
		status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
		date=info["created_at"]
	)

	await state.update_data(id = id)
	await cl.message.edit_text(text, reply_markup=notes_kb(info))


# Обработчик команд навигации заметок 
@rt.callback_query(F.data.startswith("nots:"))
async def nots_nav(cl: CallbackQuery, repo: Database, limit):
	action = cl.data.split(":")[1]
	id = cl.data.split(":")[2]
	info = await repo.get_note(id, cl.from_user.id)

	if info is None: 
		await cl.answer()
		return await cl.message.edit_text(t.error_none_data, reply_markup=cancel_kb())


	# Перевод статуса в "выполнил"
	if action == "completed": 
		await repo.edit_status_notes(id, 1, cl.from_user.id)
		info = await repo.get_note(id, cl.from_user.id)
		
		if info is None: 
			await cl.answer()
			return await cl.message.edit_text(t.error_none_data, reply_markup=cancel_kb())

		text = t.note_info.format(
				text = info["text"],
				category = info["category"],
				status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
				date=info["created_at"]
			)
		await cl.message.edit_text(text, reply_markup=notes_kb(info))

	# Перевод в статус "вернуть в работу"
	elif action == "back": 
		await repo.edit_status_notes(id, 0, cl.from_user.id)
		info = await repo.get_note(id, cl.from_user.id)

		if info is None: 
			await cl.answer()
			return await cl.message.edit_text(t.error_none_data, reply_markup=cancel_kb())
		
		text = t.note_info.format(
						text = info["text"],
						category = info["category"],
						status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
						date=info["created_at"]
					)
		await cl.message.edit_text(text, reply_markup=notes_kb(info))

	# Удаление заметки 
	elif action == "delete": 
		await repo.delete_notes(id, cl.from_user.id, "delete", limit)
		data = await repo.get_notes(cl.from_user.id)
		data_storage = await repo.get_archive_note(cl.from_user.id)
		text = t.notes_list.format(number = len(data))
		await cl.message.edit_text(text, reply_markup=notes_list_kb(data, data_storage))
		await cl.answer("🗑 Заметка удалена!")

	await cl.answer()


# Обработчик страниц заметок
@rt.callback_query(F.data.startswith("notes_page:"))
async def notes_page_handler(cl: CallbackQuery, repo: Database):
    page = int(cl.data.split(":")[1])

    data = await repo.get_notes(cl.from_user.id)
    data_storage = await repo.get_archive_note(cl.from_user.id)

    await cl.message.edit_reply_markup(
        reply_markup=notes_list_kb(data, data_storage, page=page)
    )
    await cl.answer()


# Обработчик получения текста заметки
@rt.message(NotesState.text)
async def notes_text(ms: Message, state: FSMContext): 
	data = await state.get_data()
	text = ms.text 

	if text is None: 
		return await ms.answer(t.error_type_data, reply_markup=cancel_kb())

	try:
		await ms.bot.delete_message(ms.chat.id, ms.message_id)
	except TelegramBadRequest as e:
		logger.warning(f"Не удалось удалить введённое сообщение {ms.message_id}: {e}")

	try:
		await ms.bot.delete_message(ms.chat.id, data["ms_id"])
	except TelegramBadRequest as e:
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	prompt = await ms.answer(t.category, reply_markup=cancel_kb())
	await state.update_data(text=text, ms_id=prompt.message_id)
	await state.set_state(NotesState.category)


# Обработчик получения категории заметки 
@rt.message(NotesState.category)
async def category(ms: Message, state: FSMContext, repo: Database): 
	data = await state.get_data()
	category = ms.text

	if category is None: 
		return await ms.answer(t.error_type_data, reply_markup=cancel_kb())

	create = await repo.create_notes(ms.from_user.id, data["text"], category)
	text = t.added_complete.format(
		number = create["user_note_number"],
		text = data["text"],
		category = category
	)

	try: 
		await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	try:
		await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	await ms.answer(text, reply_markup=stats_nav_kb())
	await state.clear()


# Получение измененного текста заметки
@rt.message(NotesState.edit_text)
async def state_tx_edit(ms: Message, state: FSMContext, repo: Database): 
	text = ms.text
	data = await state.get_data()

	if text is None: 
		return await ms.answer(t.error_type_data, reply_markup=cancel_kb())

	await repo.note_edit(data["id"], ms.from_user.id, text = text)

	info = await repo.get_note(data["id"], ms.from_user.id)

	if info is None: 
		return await ms.answer(t.error_none_data, reply_markup=cancel_kb())

	text = t.note_info.format(
		text = info["text"],
		category = info["category"],
		status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
		date=info["created_at"]
	)

	try:
		await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	try:	
		await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	await ms.answer(text, reply_markup = notes_kb(info))
	await state.set_state(NotesState.awaitt)


# Получение измененной категории заметки
@rt.message(NotesState.edit_category)
async def state_tx_edit(ms: Message, state: FSMContext, repo: Database): 
	category = ms.text
	data = await state.get_data()

	if category is None: 
		return await ms.answer(t.error_type_data, reply_markup=cancel_kb())

	await repo.note_edit(data["id"], ms.from_user.id, category = category)

	info = await repo.get_note(data["id"], ms.from_user.id)

	if info is None: 
		return await ms.answer(t.error_none_data, reply_markup=cancel_kb())

	text = t.note_info.format(
		text = info["text"],
		category = info["category"],
		status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
		date=info["created_at"]
	)

	try:
		await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	try:
		await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить сообщение-подсказку {data['ms_id']}: {e}")

	await ms.answer(text, reply_markup = notes_kb(info))
	await state.set_state(NotesState.awaitt)
