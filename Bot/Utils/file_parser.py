import os
import pandas as pd
import re
from typing import List


def parse_emails_from_file(filepath: str) -> List[str]:
    """
    Извлекает email-адреса из файла.

    Поддерживаемые форматы:
    - TXT (.txt): один email на строку
    - Excel (.xls, .xlsx): первый столбец
    - CSV (.csv): первый столбец

    Args:
        filepath: Путь к файлу

    Returns:
        Список email-адресов
    """
    ext = os.path.splitext(filepath)[1].lower()
    emails = []

    try:
        if ext == '.txt':
            # Текстовый файл
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    email = line.strip()
                    if email and '@' in email:
                        emails.append(email)

        elif ext in ['.xls', '.xlsx']:
            # Excel файл
            df = pd.read_excel(filepath, header=None)
            # Берем первый столбец
            if not df.empty:
                for value in df.iloc[:, 0]:
                    if pd.notna(value):
                        email = str(value).strip()
                        if '@' in email:
                            emails.append(email)

        elif ext == '.csv':
            # CSV файл
            df = pd.read_csv(filepath, header=None, encoding='utf-8')
            if not df.empty:
                for value in df.iloc[:, 0]:
                    if pd.notna(value):
                        email = str(value).strip()
                        if '@' in email:
                            emails.append(email)

        else:
            raise ValueError(f"Неподдерживаемый формат файла: {ext}")

    except Exception as e:
        raise ValueError(f"Ошибка при чтении файла: {str(e)}")

    # Убираем дубликаты и пустые значения
    emails = list(set(filter(None, emails)))

    return emails