
import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

dp = Dispatcher(storage=MemoryStorage())

LINUX_COMMANDS = {
    "pwd": "показать путь к текущей папке",
    "ls": "список файлов и папок (ls -la — подробно и со скрытыми)",
    "cd": "перейти в папку (cd .. — на уровень выше, cd ~ — в домашнюю)",
    "mkdir": "создать папку (mkdir -p a/b/c — сразу вложенные)",
    "touch": "создать пустой файл",
    "cp": "скопировать файл (cp -r — скопировать папку)",
    "mv": "переместить или переименовать файл",
    "rm": "удалить файл (rm -r — папку). Корзины нет, осторожно!",
    "cat": "вывести содержимое файла",
    "grep": "найти строки по шаблону: grep 'текст' файл",
    "chmod": "изменить права: chmod +x script.sh",
    "sudo": "выполнить команду от имени администратора",
    "ps": "список запущенных процессов (ps aux)",
    "kill": "завершить процесс по PID: kill 1234",
    "df": "свободное место на дисках (df -h)",
}

class SearchForm(StatesGroup):
    query = State()


class QuestionForm(StatesGroup):
    text = State()

def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🐧 Команды Linux", callback_data="linux")],
        [InlineKeyboardButton(text="ℹ️ О боте", callback_data="about")],
    ])


def linux_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Найти команду", callback_data="search")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu")],
    ])


def about_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❓ Задать вопрос", callback_data="question")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu")],
    ])


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu")],
    ])

MENU_TEXT = "Главное меню. Выберите раздел:"

ABOUT_TEXT = (
    "Этот бот — шпаргалка по базовым командам Linux.\n\n"
    "В разделе «Команды Linux» можно посмотреть список команд "
    "или найти описание конкретной команды."
)


def linux_text() -> str:
    lines = [f"{cmd} — {desc}" for cmd, desc in LINUX_COMMANDS.items()]
    return "Полезные команды Linux:\n\n" + "\n".join(lines)

@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n"
        "Я помогу вспомнить полезные команды Linux."
    )
    await message.answer(MENU_TEXT, reply_markup=main_menu_kb())


@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    current = await state.get_state()
    if current is None:
        await message.answer("Сейчас нечего отменять.", reply_markup=main_menu_kb())
        return

    await state.clear()
    await message.answer("Действие отменено.")
    await message.answer(MENU_TEXT, reply_markup=main_menu_kb())


@dp.callback_query(F.data == "menu")
async def open_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(MENU_TEXT, reply_markup=main_menu_kb())
    await callback.answer()


@dp.callback_query(F.data == "linux")
async def open_linux(callback: CallbackQuery):
    await callback.message.edit_text(linux_text(), reply_markup=linux_kb())
    await callback.answer()


@dp.callback_query(F.data == "about")
async def open_about(callback: CallbackQuery):
    await callback.message.edit_text(ABOUT_TEXT, reply_markup=about_kb())
    await callback.answer()


@dp.callback_query(F.data == "search")
async def start_search(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SearchForm.query)
    await callback.message.edit_text(
        "Введите название команды, например: ls\n"
        "Для отмены отправьте /cancel."
    )
    await callback.answer()


@dp.callback_query(F.data == "question")
async def start_question(callback: CallbackQuery, state: FSMContext):
    await state.set_state(QuestionForm.text)
    await callback.message.edit_text(
        "Напишите ваш вопрос одним сообщением.\n"
        "Для отмены отправьте /cancel."
    )
    await callback.answer()


@dp.message(SearchForm.query, F.text)
async def process_search(message: Message, state: FSMContext):
    query = message.text.strip().lower()
    description = LINUX_COMMANDS.get(query)

    if description is None:
        await message.answer(
            f"Команда «{query}» не найдена. Попробуйте другую или отправьте /cancel."
        )
        return

    await state.clear()
    await message.answer(f"{query} — {description}", reply_markup=back_kb())


@dp.message(QuestionForm.text, F.text)
async def process_question(message: Message, state: FSMContext):
    if len(message.text.strip()) < 3:
        await message.answer("Вопрос слишком короткий. Напишите подробнее или /cancel.")
        return

    await state.clear()
    await message.answer("Спасибо! Вопрос принят. 🙌", reply_markup=back_kb())

async def main():
    if not TOKEN:
        raise RuntimeError("Не найден BOT_TOKEN в файле .env")

    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())