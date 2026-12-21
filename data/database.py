import aiosqlite
import logging

DB_NAME = "base.db"

logger = logging.getLogger()


# Загрузка бд
async def init_db():
	async with aiosqlite.connect(DB_NAME) as db: 

		# Таблица заметок 
		await db.execute("""
			CREATE TABLE IF NOT EXISTS notes(
				id			INTEGER PRIMARY KEY AUTOINCREMENT,
				user_id		INTEGER NOT NULL,
				text		TEXT	NOT NULL, 
				category	TEXT	NOT NULL DEFAULT "общее", 
				done		INTEGER NOT NULL DEFAULT 0,
				created_at 	TEXT NOT NULL DEFAULT (datetime('now'))
			);""")

		await db.execute("CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id)")

		await db.commit()


# Создание новой заметки 
async def create_notes(user_id: int, text: str, category: str): 
	async with aiosqlite.connect(DB_NAME) as db: 
		cur = await db.execute(
			"SELECT COUNT(*) FROM notes WHERE user_id = ?",
			(user_id, )
		)
		(count, ) = await cur.fetchone()
		user_note_number = count + 1

		cur = await db.execute(
			"INSERT INTO notes(user_id, text, category) VALUES(?, ?, ?)", 
			(user_id, text, category)
		)

		notes_id = cur.lastrowid
		logger.info(f"Пользователь({user_id}) создал новую заметку!")
		await db.commit()

		return {
			"notes_id": notes_id,
			"user_note_number": user_note_number
		}


# Изменение статуса заметки: 0 - еще в работе, 1 - выполнено 
async def edit_status_notes(id: int, status: int):
	async with aiosqlite.connect(DB_NAME) as db: 
		
		await db.execute(
			"UPDATE notes SET done = ? WHERE id = ?",
			(status, id)
		)

		await db.commit()


# Удаление заметки
async def delete_notes(id: int): 
	async with aiosqlite.connect(DB_NAME) as db:
		await db.execute(
			"DELETE FROM notes WHERE id = ?",
			(id, )
		)

		await db.commit()


# Поиск заметок по тексту или категории 
async def search_notes(user_id: int, query: str): 
	async with aiosqlite.connect(DB_NAME) as db: 
		db.row_factory = aiosqlite.Row
		like = f"%{query}%"

		cur = await db.execute(
			"SELECT * FROM notes WHERE user_id = ? AND (text LIKE ? OR category LIKE ?) ORDER BY id DESC",
			(user_id, like, like)
		)

		row = await cur.fetchall()
		logger.info(f"Пользователь({user_id}) искал заметки по запросу: {query}")

		return row if row else None


# Статистика пользователя 
async def get_stats(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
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
async def get_notes(user_id: str): 
	async with aiosqlite.connect(DB_NAME) as db: 
		db.row_factory = aiosqlite.Row
		cur = await db.execute(
			"SELECT * FROM notes WHERE user_id = ?",
			(user_id, )
		)

		row = await cur.fetchall()

		return row if row else None


# Получение информации о заметке 
async def get_note(id: int): 
	async with aiosqlite.connect(DB_NAME) as db: 
		db.row_factory = aiosqlite.Row
		cur = await db.execute(
			"SELECT * FROM notes WHERE id = ?",
			(id, )
		)

		row = await cur.fetchone()

		return row if row else None