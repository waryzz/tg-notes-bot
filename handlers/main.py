from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import State

from locales import ru as t
from keyboards.inline import main_kb


rt = Router()


# Обработчик команды /start 
@rt.message(CommandStart())
async def start_command(ms: Message, state: FSMContext):
	await state.clear() 
	await ms.answer(t.main_text, reply_markup=main_kb())


# Обработчик кнопки главного меню 
@rt.callback_query(F.data == "main")
async def main(cl: CallbackQuery):
	await cl.message.edit_text(t.main_text, reply_markup=main_kb())
	await cl.answer()


# Обработчик кнопки отмены действия 
@rt.callback_query(F.data == "cancel")
async def cancel_k(cl: CallbackQuery, state: FSMContext): 
	await state.clear()
	await cl.message.edit_text(t.main_text, reply_markup=main_kb())
