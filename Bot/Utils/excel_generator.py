import os
import tempfile

import pandas as pd
from datetime import datetime
from typing import List

import uuid

from Bot.Services import EmailValidationResult


def generate_excel_report(results: List[EmailValidationResult], temp_dir: str) -> str:
    """
    Генерирует Excel файл с результатами проверки.

    Args:
        results: Список результатов проверки
        temp_dir: Временная директория для сохранения файла

    Returns:
        Путь к сгенерированному файлу
    """
    # Подготавливаем данные для DataFrame
    data = []
    for result in results:
        if isinstance(result, Exception):
            continue

        data.append({
            "Email": result.email,
            "Домен": result.domain or "-",
            "Статус": result.status,
            "MX найден": "Да" if result.has_mx else "Нет",
            "Ошибка": result.error or "-"
        })

    # Создаем DataFrame
    df = pd.DataFrame(data)

    # Генерируем имя файла
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"email_validation_{timestamp}_{uuid.uuid4().hex[:8]}.xlsx"
    filepath = os.path.join(temp_dir, filename)

    # Создаем Excel writer
    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        # Основной лист с результатами
        df.to_excel(writer, sheet_name='Результаты', index=False)

        # Получаем workbook и worksheet для форматирования
        workbook = writer.book
        worksheet = writer.sheets['Результаты']

        # Автоширина колонок
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width

        # Лист со статистикой
        stats_df = pd.DataFrame({
            "Статистика": [
                f"Всего проверено: {len(results)}",
                f"Валидных доменов: {sum(1 for r in results if r.has_mx)}",
                f"Доменов без MX: {sum(1 for r in results if not r.has_mx and r.domain)}",
                f"Некорректных email: {sum(1 for r in results if not r.domain)}",
                f"Дата проверки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            ]
        })
        stats_df.to_excel(writer, sheet_name='Статистика', index=False)

    return filepath


def cleanup_temp_files():
    """Очищает временные файлы"""
    import glob
    import time

    temp_dir = os.path.join(tempfile.gettempdir(), "email_validator_bot")
    if os.path.exists(temp_dir):
        # Удаляем файлы старше 1 часа
        for file in glob.glob(os.path.join(temp_dir, "*")):
            try:
                if os.path.getmtime(file) < time.time() - 3600:
                    os.remove(file)
            except:
                pass