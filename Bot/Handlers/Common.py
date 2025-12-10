import os
import tempfile
from typing import List
from aiogram import Dispatcher, types
from aiogram.dispatcher.filters import Command
from aiogram.types import Message, InputFile

from Bot.Services import validate_emails_batch
from Bot.Utils.excel_generator import generate_excel_report
from Bot.Utils.file_parser import parse_emails_from_file
from Bot.Utils.text_parser import extract_emails_from_text
from Bot.config import MAX_EMAILS_PER_REQUEST
# Временная папка для файлов
TEMP_DIR = tempfile.gettempdir()
BOT_TEMP_DIR = os.path.join(TEMP_DIR, "email_validator_bot")
os.makedirs(BOT_TEMP_DIR, exist_ok=True)


async def cmd_start(message: Message):
    """Обработчик команды /start"""
    welcome_text = """
    📧 *Email Validator Bot*
    
    *Что умеет бот:*
    • Проверять валидность email-адресов по MX-записям
    • Анализировать домены на наличие почтовых серверов
    • Обрабатывать списки email-адресов
    
    *Как отправить данные для проверки:*
    
    1️⃣ *Текстовым списком* (до 1000 email):
    2️⃣ *Файлами* (поддерживаемые форматы):
    • 📄 TXT (.txt) - один email на строку
    • 📊 Excel (.xls, .xlsx) - email в первом столбце
    • 📋 CSV (.csv) - email в первом столбце

    *Результаты проверки:*
    ✅ *домен валиден* - MX-записи найдены
    ❌ *домен отсутствует* - домен не существует
    ⚠️ *MX-записи отсутствуют или некорректны* - домен есть, но почты нет

    *Просто отправьте файл или список email!*
        """

    await message.answer(welcome_text, parse_mode="Markdown")


async def handle_text_list(message: Message):
    """Обработчик текстового списка email"""
    text = message.text.strip()

    if not text or len(text.split('\n')) > MAX_EMAILS_PER_REQUEST:
        await message.answer(
            f"❌ Пожалуйста, отправьте список email (не более {MAX_EMAILS_PER_REQUEST} адресов). "
            "Каждый email должен быть на новой строке."
        )
        return

    # Извлекаем email из текста
    emails = extract_emails_from_text(text)

    if not emails:
        await message.answer(
            "❌ Не найдено email-адресов в тексте. "
            "Убедитесь, что email указаны правильно, каждый с новой строки."
        )
        return

    if len(emails) > MAX_EMAILS_PER_REQUEST:
        await message.answer(
            f"❌ Слишком много email-адресов ({len(emails)}). "
            f"Максимально допустимое количество: {MAX_EMAILS_PER_REQUEST}"
        )
        return

    # Отправляем сообщение о начале обработки
    status_msg = await message.answer(f"🔍 Начинаю проверку {len(emails)} email-адресов...")

    try:
        # Проверяем email
        results = await validate_emails_batch(emails)

        # Генерируем Excel отчет
        excel_path = generate_excel_report(results, BOT_TEMP_DIR)

        # Отправляем файл пользователю
        with open(excel_path, 'rb') as file:
            await message.answer_document(
                InputFile(file, filename="email_validation_results.xlsx"),
                caption=f"✅ Проверка завершена!\nОбработано: {len(results)} email"
            )

        # Удаляем временный файл
        os.remove(excel_path)

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка при обработке: {str(e)}")
    finally:
        # Удаляем сообщение о статусе
        await status_msg.delete()


async def handle_file(message: Message):
    """Обработчик загруженных файлов"""
    # Отправляем сообщение о начале обработки
    status_msg = await message.answer("📥 Загружаю и анализирую файл...")

    try:
        # Скачиваем файл
        file_info = await message.bot.get_file(message.document.file_id)
        downloaded_file = await message.bot.download_file(file_info.file_path)

        # Создаем временный файл
        temp_file_path = os.path.join(BOT_TEMP_DIR, message.document.file_name)
        with open(temp_file_path, 'wb') as f:
            f.write(downloaded_file.getvalue())

        # Парсим email из файла
        emails = parse_emails_from_file(temp_file_path)

        if not emails:
            await message.answer("❌ Не удалось найти email-адреса в файле.")
            return

        if len(emails) > MAX_EMAILS_PER_REQUEST:
            await message.answer(
                f"❌ Слишком много email-адресов в файле ({len(emails)}). "
                f"Максимально допустимое количество: {MAX_EMAILS_PER_REQUEST}"
            )
            return

        # Обновляем статус
        await status_msg.edit_text(f"🔍 Начинаю проверку {len(emails)} email-адресов...")

        # Проверяем email
        results = await validate_emails_batch(emails)

        # Генерируем Excel отчет
        excel_path = generate_excel_report(results, BOT_TEMP_DIR)

        # Отправляем файл пользователю
        with open(excel_path, 'rb') as file:
            await message.answer_document(
                InputFile(file, filename="email_validation_results.xlsx"),
                caption=f"✅ Файл обработан!\nНайдено email: {len(emails)}\nПроверено: {len(results)}"
            )

        # Удаляем временные файлы
        os.remove(temp_file_path)
        os.remove(excel_path)

    except Exception as e:
        await message.answer(f"❌ Ошибка при обработке файла: {str(e)}")
    finally:
        # Удаляем сообщение о статусе
        await status_msg.delete()


def register_common_handlers(dp: Dispatcher):
    """Регистрация обработчиков"""
    dp.register_message_handler(cmd_start, Command("start"))
    dp.register_message_handler(cmd_start, commands=["help"])
    dp.register_message_handler(handle_text_list, content_types=types.ContentType.TEXT)
    dp.register_message_handler(
        handle_file,
        content_types=types.ContentType.DOCUMENT,
        state="*"
    )