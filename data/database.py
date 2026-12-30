import aiosqlite
import logging

DB_NAME = "base.db"

logger = logging.getLogger("Database")

class Database:
	ALLOWED_FIELDS = {"text", "category"}
	ALLOWED_SETTINGS = {"note_storage_limit"}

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
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				user_id INTEGER NOT NULL,
				text TEXT NOT NULL,
				category TEXT NOT NULL DEFAULT 'общее',
				done INTEGER NOT NULL DEFAULT 0,
				created_at TEXT NOT NULL DEFAULT (datetime('now'))
			)
		""")

		# Таблица пользователей
		await self._conn.execute("""
			CREATE TABLE IF NOT EXISTS users(
				id INTEGER PRIMARY KEY AUTOINCREMENT, 
				user_id 		INTEGER NOT NULL, 
				storage_limit 	INTEGER DEFAULT NULL,
				created_at 		TEXT 	NOT NULL DEFAULT (datetime('now'))
				);""")
		await self._conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_user_id ON users(user_id)")


		# Таблица памяти 
		await self._conn.execute("""
			CREATE TABLE IF NOT EXISTS notes_storage(
				id 			INTEGER PRIMARY KEY AUTOINCREMENT,
				note_id 	INTEGER,
				user_id 	INTEGER,
				text 		TEXT 	NOT NULL,
				category 	TEXT	NOT NULL,
				done 		TEXT 	NOT NULL,
				type_notes 	TEXT	NOT NULL,
				created_at 	TEXT 	NOT NULL DEFAULT (datetime('now'))
				);""")
		cur = await self._conn.execute("PRAGMA table_info(notes_storage)")
		storage_columns = {row[1] for row in await cur.fetchall()}
		if "user_id" not in storage_columns:
			await self._conn.execute("ALTER TABLE notes_storage ADD COLUMN user_id INTEGER")

		# Таблица настроек
		await self._conn.execute("""
			CREATE TABLE IF NOT EXISTS settings(
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				note_storage_limit INTEGER DEFAULT 3);""")

		await self._conn.execute(
			"INSERT INTO settings(note_storage_limit) SELECT 3 WHERE NOT EXISTS (SELECT 1 FROM settings)"
		)

		await self._conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_user_id_id ON notes(user_id, id DESC)")
		await self._conn.execute(
			"CREATE INDEX IF NOT EXISTS idx_notes_storage_user_note ON notes_storage(user_id, note_id, id)"
		)
		await self._conn.commit()


	# Создание новой заметки 
	async def create_notes(self, user_id: int, text: str, category: str): 
		cur = await self._conn.execute(
			"SELECT COUNT(*) FROM notes WHERE user_id = (SELECT id FROM users WHERE user_id = ?)",
			(user_id, )
		)
		(count, ) = await cur.fetchone()
		user_note_number = count + 1

		cur = await self._conn.execute(
			"""INSERT INTO notes(user_id, text, category) 
			SELECT users.id, ?, ?
			FROM users 
			WHERE users.user_id = ?
			""", 
			(text, category, user_id)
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
			"UPDATE notes SET done = ? WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)",
			(status, id, user_id)
		)

		await self._conn.commit()


	# Сохранение копии заметки перед удалением; в истории остаются максимум который указан в лимитах
	async def _archive_note_before_delete(self, note_id: int, telegram_user_id: int, type_notes: str, storage_limit: int):
		cur = await self._conn.execute(
			"""
			SELECT n.id, n.user_id, n.text, n.category, n.done, n.created_at
			FROM notes AS n
			JOIN users AS u ON u.id = n.user_id
			WHERE n.id = ? AND u.user_id = ?
			""",
			(note_id, telegram_user_id)
		)
		note = await cur.fetchone()
		if note is None:
			return False

		await self._conn.execute(
			"""
			INSERT INTO notes_storage(note_id, user_id, text, category, done, type_notes, created_at)
			VALUES (?, ?, ?, ?, ?, ?, ?)
			""",
			(note["id"], note["user_id"], note["text"], note["category"], note["done"], type_notes, note["created_at"])
		)

		# Сохраняем новую копию, затем удаляем ровно одну самую старую, если больше лимита
		await self._conn.execute(
			"""
			DELETE FROM notes_storage
			WHERE id = (
				SELECT id
				FROM notes_storage
				WHERE user_id = ?
				ORDER BY created_at ASC, id ASC
				LIMIT 1
			)
			AND (
				SELECT COUNT(*)
				FROM notes_storage
				WHERE user_id = ?
			) > ?
			""",
			(note["user_id"], note["user_id"], storage_limit)
		)
		return True

	# Удаление заметки
	async def delete_notes(self, id: int, user_id: int, type_notes: str, storage_limit: int): 
		await self._archive_note_before_delete(id, user_id, type_notes, storage_limit)
		await self._conn.execute(
			"DELETE FROM notes WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)",
			(id, user_id)
		)

		logger.info(f"Пользователь({user_id}) удалил заметку №{id}")
		await self._conn.commit()


	# Поиск заметок по тексту или категории 
	async def search_notes(self, user_id: int, query: str): 
		like = f"%{query}%"

		cur = await self._conn.execute(
			"SELECT * FROM notes WHERE user_id = (SELECT id FROM users WHERE user_id = ?) AND (text LIKE ? OR category LIKE ?) ORDER BY id DESC",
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
					WHERE user_id = (SELECT id FROM users WHERE user_id = ?)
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
			"SELECT * FROM notes WHERE user_id = (SELECT id FROM users WHERE user_id = ?)",
			(user_id, )
		)

		row = await cur.fetchall()

		return row 


	# Получение информации о заметке 
	async def get_note(self, note_id: int, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM notes WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)",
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

		await self._conn.execute(f"UPDATE notes SET {fields} WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)", (*values, id, user_id))

		logger.info(f"Пользователь({user_id}) изменил параметры заметки ({id})")
		await self._conn.commit()


	# Создание пользователя
	async def create_user(self, user_id: int): 
		await self._conn.execute(
			"INSERT OR IGNORE INTO users(user_id) VALUES (?)", (user_id,)
		)
		logger.info(f"Пользователь({user_id}) был создан")
		await self._conn.commit()


	# Получение информации о пользователе 
	async def get_info_user(self, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM users WHERE user_id = ?", (user_id,)
		)

		row = await cur.fetchone()

		if not row: 
			return None 

		return row


	# Получение настроек
	async def get_settings(self, *fields): 
		if not fields: 
			return 

		unknown = set(fields) - self.ALLOWED_SETTINGS
		if unknown: 
			raise ValueError(f"Переданы неизвестные параметры: {', '.join(unknown)}")

		columns = ", ".join(fields)
		cur = await self._conn.execute(
			f"SELECT {columns} FROM settings LIMIT 1"
		)

		row = await cur.fetchone()

		return dict(row) if row else None


	# Получение всех заметок архива
	async def get_archive_note(self, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM notes_storage WHERE user_id = (SELECT id FROM users WHERE user_id = ?)", (user_id, )
		)

		row = await cur.fetchall()

		return row if row else 0


	# Получение информации о заметке архива
	async def get_archive_note_info(self, note_id: int, user_id: int): 	
		cur = await self._conn.execute(
			"SELECT * FROM notes_storage WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)", (note_id, user_id)
		)

		row = await cur.fetchone()

		return row if row else None 


	# Удаление заметки с архива
	async def delete_archive_note(self, note_id: int, user_id: int):
		await self._conn.execute(
			"DELETE FROM notes_storage WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)", (note_id, user_id)
		)

		logger.info(f"Пользователь({user_id}) удалил заметку №{note_id} из архива")
		await self._conn.commit()


	# Восстановление заметки 
	async def reset_note(self, note_id: int, user_id: int): 
		cur = await self._conn.execute(
			"SELECT * FROM notes_storage WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)", (note_id, user_id)
		)

		data = await cur.fetchone()

		cur = await self._conn.execute(
			"INSERT INTO notes(user_id, text, category, done, created_at) VALUES (?, ?, ?, ?, ?)", (data["user_id"], data["text"], data["category"], data["done"], data["created_at"])
		)

		await self._conn.execute(
			"DELETE FROM notes_storage WHERE id = ? AND user_id = (SELECT id FROM users WHERE user_id = ?)", (note_id, user_id)
		)

		logger.info(f"Пользователь({user_id}) восстановил заметку №{note_id}")
		await self._conn.commit()

		return cur.lastrowid
