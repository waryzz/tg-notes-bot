import aiosqlite
import logging

DB_NAME = "base.db"

logger = logging.getLogger()

class Database:
	ALLOWED_FIELDS = {"text", "category"}

	def __init__(self, db_path: str = "base.db"):
		self._db_path = db_path
		self._conn: aiosqlite.Connection | None = None 

	# Подключение к бд
	async def connection(self): 
		self._conn = await aiosqlite.connect(self._db_path)
		self._conn.row_factory = aiosqlite.Row
		await self._init_schema()

	# Закрытие подключения к бд 
	async def close(self):
		if self._conn:
			await self._conn.close()

	# Загрузка схемы бд
	async def _init_schema(self):
		await self._conn.execute("""
			CREATE TABLE IF NOT EXISTS notes(
				id			INTEGER PRIMARY KEY AUTOINCREMENT,
				user_id		INTEGER NOT NULL,
				text		TEXT	NOT NULL, 
				category	TEXT	NOT NULL DEFAULT "общее", 
				done		INTEGER NOT NULL DEFAULT 0,
				created_at 	TEXT NOT NULL DEFAULT (datetime('now'))
			);""")

		await self._conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id)")

		await self._conn.commit()


	# Создание новой заметки 
	async def create_notes(self, user_id: int, text: str, category: str): 
		cur = await self._conn.execute(
			"SELECT COUNT(*) FROM notes WHERE user_id = ?",
			(user_id, )
		)
		(count, ) = await cur.fetchone()
		user_note_number = count + 1

		cur = await self._conn.execute(
			"INSERT INTO notes(user_id, text, category) VALUES(?, ?, ?)", 
			(user_id, text, category)
		)

		notes_id = cur.lastrowid
		logger.info(f"Пользователь({user_id}) создал новую заметку!")
		await self._conn.commit()

		return {
			"notes_id": notes_id,
			"user_note_number": user_note_number
		}


	# Изменение статуса заметки: 0 - еще в работе, 1 - выполнено 
	async def edit_status_notes(self, id: int, status: int, user_id: int):
		await self._conn.execute(
			"UPDATE notes SET done = ? WHERE id = ? AND user_id = ?",
			(status, id, user_id)
		)

		await self._conn.commit()


	# Удаление заметки
	async def delete_notes(self, id: int, user_id: int): 
		await self._conn.execute(
			"DELETE FROM notes WHERE id = ? AND user_id = ?",
			(id, user_id)
		)

		logger.info(f"Пользователь({user_id}) удалил заметку №{id}")
		await self._conn.commit()


	# Поиск заметок по тексту или категории 
	async def search_notes(self, user_id: int, query: str): 
		like = f"%{query}%"

		cur = await self._conn.execute(
			"SELECT * FROM notes WHERE user_id = ? AND (text LIKE ? OR category LIKE ?) ORDER BY id DESC",
			(user_id, like, like)
		)

		row = await cur.fetchall()
		logger.info(f"Пользователь({user_id}) искал заметки по запросу: {query}")

		return row if row else None


	# Статистика пользователя 
	async def get_stats(self, user_id: int):
		cur = await self._conn.execute(
					"""
					SELECT
						COUNT(*)                                            AS count_notes,
						COALESCE(SUM(CASE WHEN done = 1 THEN 1 ELSE 0 END), 0) AS completed,
						COUNT(DISTINCT category)                            AS category_count
					FROM notes
					WHERE user_id = ?
					""",
					(user_id,)
				)
		row = await cur.fetchone()

		count_notes    = row["count_notes"] if row else 0
		completed      = row["completed"] if row else 0 
		category_count = row["category_count"] if row else 0 

		# чтобы не делить на ноль
		completed_percent = round(completed * 100 / count_notes) if count_notes else 0

		return {
				"count_notes": count_notes,
				"completed": completed,
				"completed_percent": completed_percent,
				"category_count": category_count
			}


	# Получение всех заметок
	async def get_notes(self, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM notes WHERE user_id = ?",
			(user_id, )
		)

		row = await cur.fetchall()

		return row 


	# Получение информации о заметке 
	async def get_note(self, note_id: int, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM notes WHERE id = ? AND user_id = ?",
			(note_id, user_id)
		)

		row = await cur.fetchone()

		return row if row else None


	# Изменение информации о заметке 
	async def note_edit(self, id: int, user_id: int, **kwargs): 	
		kwargs = {k: v for k, v in kwargs.items() if k in self.ALLOWED_FIELDS}	
		if not kwargs: 
			return 
		
		fields = ", ".join(f"{key} = ?" for key in kwargs)
		values = list(kwargs.values())

		await self._conn.execute(f"UPDATE notes SET {fields} 	WHERE id = ? AND user_id = ?", (*values, id, user_id))

		logger.info(f"Пользователь({user_id}) изменил параметры заметки ({id})")
		await self._conn.commit()