# mail_validator.py
"""
Асинхронный валидатор email-доменов по MX-записям.
Для использования в Telegram/Discord ботах и других асинхронных приложениях.

Использование:
1. Как модуль: from Bot.services.mail_validator import validate_emails_batch
2. Отдельно: python -m Bot.services.mail_validator email1@example.com email2@test.com
3. Через файл: python -m Bot.services.mail_validator -f emails.txt
"""

import asyncio
import dns.asyncresolver
import re
import sys
import argparse
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class EmailValidationResult:
    """Результат проверки email."""
    email: str
    domain: Optional[str]
    status: str
    has_mx: bool = False
    error: Optional[str] = None


class AsyncMailValidator:
    """Асинхронный класс для проверки MX-записей email-доменов."""

    @staticmethod
    def extract_domain(email: str) -> Optional[str]:
        """Извлекает домен из email-адреса."""
        match = re.search(r'@([^@>\s]+)$', email.strip().lower())
        return match.group(1) if match else None

    async def check_mx_records(self, domain: str) -> Tuple[bool, Optional[str]]:
        """Асинхронно проверяет наличие MX-записей для домена."""
        try:
            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = 5.0
            resolver.lifetime = 10.0

            mx_records = await resolver.resolve(domain, 'MX')
            return True, None

        except dns.resolver.NXDOMAIN:
            return False, "домен не существует"
        except dns.resolver.NoAnswer:
            return False, "MX-записи отсутствуют"
        except dns.resolver.Timeout:
            return False, "таймаут DNS-запроса"
        except Exception as e:
            return False, f"ошибка: {str(e)}"

    async def validate_single(self, email: str) -> EmailValidationResult:
        """Проверяет один email асинхронно."""
        domain = self.extract_domain(email)

        if not domain:
            return EmailValidationResult(
                email=email,
                domain=None,
                status="домен отсутствует",
                has_mx=False
            )

        has_mx, error = await self.check_mx_records(domain)

        if has_mx:
            status = "домен валиден"
        else:
            status = "MX-записи отсутствуют или некорректны"

        return EmailValidationResult(
            email=email,
            domain=domain,
            status=status,
            has_mx=has_mx,
            error=error
        )

    async def validate_batch(self, emails: List[str]) -> List[EmailValidationResult]:
        """Проверяет список email параллельно."""
        tasks = [self.validate_single(email) for email in emails]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Обрабатываем исключения
        validated_results = []
        for result in results:
            if isinstance(result, Exception):
                # Создаем объект с ошибкой
                validated_results.append(EmailValidationResult(
                    email="unknown",
                    domain=None,
                    status="ошибка валидации",
                    has_mx=False,
                    error=str(result)
                ))
            else:
                validated_results.append(result)

        return validated_results


# Глобальный экземпляр для удобства
validator = AsyncMailValidator()


async def validate_emails_batch(emails: List[str]) -> List[EmailValidationResult]:
    """Удобная функция для быстрого использования."""
    return await validator.validate_batch(emails)


def print_results(results: List[EmailValidationResult]):
    """Красиво печатает результаты."""
    print(f"\n{'=' * 60}")
    print(f"ПРОВЕРКА EMAIL АДРЕСОВ")
    print(f"{'=' * 60}")

    valid_count = 0
    invalid_count = 0

    for result in results:
        if result.has_mx:
            valid_count += 1
            status_icon = "✅"
        else:
            invalid_count += 1
            status_icon = "❌"

        print(f"\n{status_icon} Email: {result.email}")
        if result.domain:
            print(f"   Домен: {result.domain}")
        print(f"   Статус: {result.status}")
        if result.error:
            print(f"   Ошибка: {result.error}")

    print(f"\n{'=' * 60}")
    print(f"ИТОГО: Проверено {len(results)} email")
    print(f"✅ Валидные: {valid_count}")
    print(f"❌ Невалидные: {invalid_count}")
    print(f"{'=' * 60}")


def read_emails_from_file(file_path: str) -> List[str]:
    """Читает email адреса из файла."""
    emails = []
    path = Path(file_path)

    if not path.exists():
        print(f"Ошибка: файл {file_path} не найден!")
        sys.exit(1)

    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            email = line.strip()
            # Пропускаем пустые строки и комментарии
            if email and not email.startswith('#'):
                emails.append(email)

    return emails


async def main():
    """Точка входа для запуска из командной строки."""
    parser = argparse.ArgumentParser(
        description='Асинхронный валидатор email-доменов по MX-записям',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  python -m Bot.services.mail_validator test@example.com
  python -m Bot.services.mail_validator user1@gmail.com user2@yahoo.com
  python -m Bot.services.mail_validator -f emails.txt
  python -m Bot.services.mail_validator --file emails.txt
        """
    )

    parser.add_argument(
        'emails',
        nargs='*',
        help='Email адреса для проверки'
    )

    parser.add_argument(
        '-f', '--file',
        dest='file_path',
        help='Путь к файлу со списком email адресов'
    )

    args = parser.parse_args()

    # Собираем email адреса для проверки
    emails_to_check = []

    # Добавляем email из аргументов командной строки
    if args.emails:
        emails_to_check.extend(args.emails)

    # Добавляем email из файла
    if args.file_path:
        file_emails = read_emails_from_file(args.file_path)
        emails_to_check.extend(file_emails)

    # Если нет email для проверки, показываем справку
    if not emails_to_check:
        parser.print_help()
        print("\nОшибка: не указаны email адреса для проверки!")
        sys.exit(1)

    # Убираем дубликаты
    emails_to_check = list(set(emails_to_check))

    print(f"Начинаю проверку {len(emails_to_check)} email адресов...")

    # Выполняем проверку
    results = await validate_emails_batch(emails_to_check)

    # Выводим результаты
    print_results(results)


if __name__ == "__main__":
    # Запускаем асинхронную функцию main
    asyncio.run(main())