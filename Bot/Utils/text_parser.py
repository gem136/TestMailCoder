import re
from typing import List


def extract_emails_from_text(text: str) -> List[str]:
    """
    Извлекает email-адреса из текста.

    Args:
        text: Текст для анализа

    Returns:
        Список email-адресов
    """
    # Паттерн для поиска email
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'

    # Находим все email в тексте
    emails = re.findall(email_pattern, text)

    # Также проверяем построчно для случаев, когда email разделены переносами строк
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        if '@' in line and line not in emails:
            # Если строка содержит @, но не найдена паттерном, добавляем ее
            emails.append(line)

    # Убираем дубликаты
    emails = list(set(emails))

    return emails