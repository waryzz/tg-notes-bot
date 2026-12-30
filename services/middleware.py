import logging 
from aiogram import BaseMiddleware

logger = logging.getLogger("Middleware")


# Пользовательский Middleware
class UserMid(BaseMiddleware):
	async def __call__(self, handler, event, data):
		user = getattr(event, "from_user", 0)
		repo = data["repo"]
		if not user: 
			return await handler(event, data)

		user_info = await repo.get_info_user(user.id)
		if user_info is None: 
			await repo.create_user(user.id)

		user_info = await repo.get_info_user(user.id)

		if user_info["storage_limit"] is None:
			settings_value = await repo.get_settings("note_storage_limit")
			storage_limit = settings_value["note_storage_limit"]
		else: 
			storage_limit = user_info["storage_limit"]

		data["user"] = user_info
		data["limit"] = storage_limit

		return await handler(event, data)
