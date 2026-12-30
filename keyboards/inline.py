from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

NOTES_PER_PAGE = 5

ARROW_LEFT  = "◀️"
ARROW_RIGHT = "▶️"

# клавиатура главного меню 
def main_kb(): 
	builder = InlineKeyboardBuilder()

	names = ["📝 Добавить заметку", "📋 Мои заметки", "🔍 Найти", "📊 Статистика"]
	data = ["notes:add", "notes:list", "search", "stats:main"]

	for name, dat in zip(names, data): 
		builder.button(
			text=name,
			callback_data=dat
		)

	builder.adjust(2)

	return builder.as_markup()


# кнопки навигации статистики 
def stats_nav_kb(): 
	builder = InlineKeyboardBuilder()

	builder.button(
		text="⬅️ Назад",
		callback_data="main"
	)

	return builder.as_markup()


# Список заметок пользователя 
def notes_list_kb(data: dict, data_storage: dict, page: int = 0):
    builder = InlineKeyboardBuilder()

    # --- пустой список ---
    if not data:
        builder.button(text="❌ Заметок нету", callback_data="pusto")

        if data_storage != 0:
            builder.row(
                InlineKeyboardButton(
                    text="📁 Архив",
                    callback_data="archive:main"
                )
            )

        builder.row(
            InlineKeyboardButton(text="⬅️ Назад", callback_data="main")
        )
        return builder.as_markup()

    # --- сколько всего страниц ---
    total_pages = (len(data) + NOTES_PER_PAGE - 1) // NOTES_PER_PAGE
    page = max(0, min(page, total_pages - 1))  # защита от выхода за границы

    # --- срез заметок для текущей страницы ---
    start = page * NOTES_PER_PAGE
    end   = start + NOTES_PER_PAGE
    page_notes = data[start:end]

    for i in range(0, len(page_notes), 2):
        row = []
        for note in page_notes[i:i + 2]:
            row.append(InlineKeyboardButton(
                text=f"{'⬜️' if note['done'] == 0 else '✅'} {note['text']}",
                callback_data=f"note:{note['id']}"
            ))
        builder.row(*row)

    # --- пагинация ---
    nav = []

    # кнопка «назад» есть, если не первая страница
    if page > 0:
        nav.append(InlineKeyboardButton(
            text=ARROW_LEFT,
            callback_data=f"notes_page:{page - 1}"
        ))

    # индикатор текущей страницы: (1/3)
    nav.append(InlineKeyboardButton(
        text=f"{page + 1}/{total_pages}",
        callback_data="noop"
    ))

    # кнопка «вперёд» есть, если не последняя страница
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(
            text=ARROW_RIGHT,
            callback_data=f"notes_page:{page + 1}"
        ))

    builder.row(*nav)

    if data_storage != 0:
        builder.row(
            InlineKeyboardButton(
                text="📁 Архив",
                callback_data="archive:main"
            )
        )

    builder.row(
        InlineKeyboardButton(text="⬅️ Назад", callback_data="main")
    )

    return builder.as_markup()


# Список результатов поиска (с пагинацией, как у notes_list_kb)
def search_results_kb(data: list, page: int = 0):
    builder = InlineKeyboardBuilder()

    # --- ничего не найдено ---
    if not data:
        builder.row(
            InlineKeyboardButton(text="⬅️ Назад", callback_data="main")
        )
        return builder.as_markup()

    # --- сколько всего страниц ---
    total_pages = (len(data) + NOTES_PER_PAGE - 1) // NOTES_PER_PAGE
    page = max(0, min(page, total_pages - 1))  # защита от выхода за границы

    # --- срез заметок для текущей страницы ---
    start = page * NOTES_PER_PAGE
    end   = start + NOTES_PER_PAGE
    page_notes = data[start:end]

    for note in page_notes:
        builder.button(
            text=f"{'⬜️' if note["done"] == 0 else "✅"} {note["text"]}",
            callback_data=f"note:{note['id']}"
        )

    builder.adjust(1)

    # --- пагинация ---
    nav = []

    if page > 0:
        nav.append(InlineKeyboardButton(
            text=ARROW_LEFT,
            callback_data=f"search_page:{page - 1}"
        ))

    nav.append(InlineKeyboardButton(
        text=f"{page + 1}/{total_pages}",
        callback_data="noop"
    ))

    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(
            text=ARROW_RIGHT,
            callback_data=f"search_page:{page + 1}"
        ))

    builder.row(*nav)

    builder.row(
        InlineKeyboardButton(text="⬅️ Назад", callback_data="main")
    )

    return builder.as_markup()


# Кнопки навигации заметок
def notes_kb(info: dict): 
    builder = InlineKeyboardBuilder()

    if info["done"] == 0: 
        builder.button(
            text="✅ Выполнено",
            callback_data=f"nots:completed:{info['id']}"
        )

    else: 
        builder.button(
            text="↩️ Вернуть в работу",
            callback_data=f"nots:back:{info['id']}"
        )


    builder.button(
        text="🗑️ Удалить",
        callback_data=f"nots:delete:{info['id']}"
    )

    builder.button(
        text="⬅️ К списку",
        callback_data="notes:list"
    )

    builder.button(
        text="✍️ Изменить",
        callback_data="notes:edit"
    )

    builder.adjust(2)

    return builder.as_markup()


# Кнопки изменения заметки
def edit_kb(id: int):
    builder = InlineKeyboardBuilder()

    builder.button(
        text="📝 Текст",
        callback_data=f"notes_edit:text:{id}"
    )

    builder.button(
        text="📂 Категорию",
        callback_data=f"notes_edit:category:{id}"
    )

    builder.adjust(2)

    builder.row(
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=f"note:{id}"
        )
    )

    return builder.as_markup()


# Кнопка отмены 
def cancel_kb():
    builder = InlineKeyboardBuilder()

    builder.button(
        text="❌ Отменить",
        callback_data="cancel"
    )

    return builder.as_markup()


# 
def archive_list_kb(data: dict):
    builder = InlineKeyboardBuilder()

    if data != 0:
        for button in data: 
            builder.button(
                text=f"{'⬜️' if int(button["done"]) == 0 else "✅"} {button["text"]}",
                callback_data=f"archive:note:{button['id']}"
            )

    else: 
        builder.button(
            text="📭 Заметки не найдены",
            callback_data="pusto"
        )

    builder.row(
        InlineKeyboardButton(text="⬅️ Назад",
        callback_data="notes:list")
    )

    return builder.as_markup()


# 
def archive_note_nav_kb(note_id: int): 
    builder = InlineKeyboardBuilder()

    builder.button(
        text="♻️ Восстановить",
        callback_data=f"archive:reset:{note_id}"
    )

    builder.button(
        text="🗑️ Удалить",
        callback_data=f"archive:delete:{note_id}"
    )

    builder.row(
        InlineKeyboardButton(text="⬅️ Назад",
        callback_data="archive:main")
    )

    builder.adjust(2)

    return builder.as_markup()
