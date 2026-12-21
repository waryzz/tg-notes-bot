from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State, StatesGroup


from locales import ru as t
from keyboards.inline import main_kb, stats_nav_kb, notes_list_kb, notes_kb

from data.database import get_stats, create_notes, get_notes, get_note, edit_status_notes, delete_notes


rt = Router()

# Состояния
class NotesState(StatesGroup):
	text = State()
	category = State()


# Обработчик команды /start 
@rt.message(CommandStart())
async def start_command(ms: Message): 
	await ms.answer(t.main_text, reply_markup=main_kb())


# Обработчик кнопки главного меню 
@rt.callback_query(F.data == "main")
async def main(cl: CallbackQuery):
	await cl.message.edit_text(t.main_text, reply_markup=main_kb())
	await cl.answer()


# Обработчик статистики
@rt.callback_query(F.data.startswith("stats:"))
async def stats(cl: CallbackQuery): 
	action = cl.data.split(":")[1]
	data = await get_stats(cl.from_user.id)

	if action == "main": 
		text = t.stats.format(
			count_notes = data["count_notes"],
			completed = data["completed"],
			completed_percent = data["completed_percent"],
			category_count = data["category_count"]
		)

		await cl.message.edit_text(text, reply_markup=stats_nav_kb())
	await cl.answer()


# Обработчик функций заметок  
@rt.callback_query(F.data.startswith("notes:"))
async def notes(cl: CallbackQuery, state: FSMContext): 
	action = cl.data.split(":")[1]

	# Создание заметки
	if action == "add": 
		ms = await cl.message.edit_text(t.add_notes)
		await state.set_state(NotesState.text)
		await state.update_data(ms_id = ms.message_id)

	elif action == "list": 
		stats = await get_stats(cl.from_user.id)
		text = t.notes_list.format(number=stats["count_notes"])
		data = await get_notes(cl.from_user.id)
		await cl.message.edit_text(text, reply_markup=notes_list_kb(data))


# Обработчик данных о заметки 
@rt.callback_query(F.data.startswith("note:"))
async def note_info(cl: CallbackQuery): 
	id = cl.data.split(":")[1]
	info = await get_note(id)

	text = t.note_info.format(
		text = info["text"],
		category = info["category"],
		status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
		date=info["created_at"]
	)

	await cl.message.edit_text(text, reply_markup=notes_kb(info))


# Обработчик команд навигации заметок 
@rt.callback_query(F.data.startswith("nots:"))
async def nots_nav(cl: CallbackQuery):
	action = cl.data.split(":")[1]
	id = cl.data.split(":")[2]
	info = await get_note(id)

	# Перевод статуса в "выполнил"
	if action == "completed": 
		await edit_status_notes(id, 1)
		info = await get_note(id)
		text = t.note_info.format(
				text = info["text"],
				category = info["category"],
				status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
				date=info["created_at"]
			)
		await cl.message.edit_text(text, reply_markup=notes_kb(info))

	# Перевод в статус "вернуть в работу"
	elif action == "back": 
		await edit_status_notes(id, 0)
		info = await get_note(id)
		text = t.note_info.format(
						text = info["text"],
						category = info["category"],
						status = "⬜️ в работе" if info["done"] == 0 else "✅ выполнено",
						date=info["created_at"]
					)
		await cl.message.edit_text(text, reply_markup=notes_kb(info))

	# Удаление заметки 
	elif action == "delete": 
		await delete_notes(id)
		data = await get_notes(cl.from_user.id)
		text = t.notes_list.format(number = len(data))
		await cl.message.edit_text(text, reply_markup=notes_list_kb(data))
		await cl.answer("🗑 Заметка удалена!")

	await cl.answer()


# Обработчик страниц заметок
@rt.callback_query(F.data.startswith("notes_page:"))
async def notes_page_handler(cl: CallbackQuery):
    page = int(cl.data.split(":")[1])

    data = await get_notes(cl.from_user.id)  

    await cl.message.edit_reply_markup(
        reply_markup=notes_list_kb(data, page=page)
    )
    await cl.answer()


# Обработчик получения текста заметки
@rt.message(NotesState.text)
async def notes_text(ms: Message, state: FSMContext): 
	data = await state.get_data()
	text = ms.text 

	await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	ms = await ms.answer(t.category)
	await state.update_data(text=text, ms_id = ms.message_id)
	await state.set_state(NotesState.category)


# Обработчик получения категории заметки 
@rt.message(NotesState.category)
async def category(ms: Message, state: FSMContext): 
	data = await state.get_data()
	category = ms.text

	create = await create_notes(ms.from_user.id, data["text"], category)
	text = t.added_complete.format(
		number = create["user_note_number"],
		text = data["text"],
		category = category
	)

	await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	await ms.answer(text, reply_markup=stats_nav_kb())
	await state.clear()

