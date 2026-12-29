import logging 
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.exceptions import TelegramBadRequest


from locales import ru as t
from keyboards.inline import search_results_kb, cancel_kb

from data.database import Database


rt = Router()
logger = logging.getLogger()


# Состояние поиска
class SearchState(StatesGroup):
	query = State()


# Обработчик кнопки "🔍 Найти" из главного меню
@rt.callback_query(F.data == "search")
async def search_start(cl: CallbackQuery, state: FSMContext):
	ms = await cl.message.edit_text(t.search_prompt, reply_markup= cancel_kb())
	await state.set_state(SearchState.query)
	await state.update_data(ms_id=ms.message_id)
	await cl.answer()


# Обработчик получения поискового запроса
@rt.message(SearchState.query)
async def search_query(ms: Message, state: FSMContext, repo: Database):
	data = await state.get_data()
	query = ms.text

	if query is None: 
		return await ms.answer(t.error_type_data, reply_markup=cancel_kb())

	try:
		await ms.bot.delete_message(ms.from_user.id, ms.message_id)
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить введённое сообщение {ms.message_id}: {e}")

	try:
		await ms.bot.delete_message(ms.from_user.id, data["ms_id"])
	except TelegramBadRequest as e: 
		logger.warning(f"Не удалось удалить введённое сообщение {ms.message_id}: {e}")
	
	results = await repo.search_notes(ms.from_user.id, query)

	if not results:
		text = t.search_empty.format(query=query)
	else:
		text = t.search_results.format(query=query, number=len(results))

	sent = await ms.answer(text, reply_markup=search_results_kb(results or []))

	# Сохраняем запрос для постраничной навигации, но выходим из режима ввода
	await state.set_state(None)
	await state.update_data(query=query, ms_id=sent.message_id)


# Обработчик страниц результатов поиска
@rt.callback_query(F.data.startswith("search_page:"))
async def search_page_handler(cl: CallbackQuery, state: FSMContext, repo: Database):
	page = int(cl.data.split(":")[1])

	data = await state.get_data()
	query = data.get("query", "")

	results = await repo.search_notes(cl.from_user.id, query)

	await cl.message.edit_reply_markup(
		reply_markup=search_results_kb(results or [], page=page)
	)
	await cl.answer()
