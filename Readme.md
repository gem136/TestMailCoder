1. Асинхронный валидатор email-доменов по MX-записям.
Для использования в Telegram/Discord ботах и других асинхронных приложениях.

ПРЕДВАРИТЕЛЬНАЯ УСТАНОВКА:
pip install dnspython

Использование:
1. Как модуль: from Bot.services.mail_validator import validate_emails_batch
2. Отдельно: python -m Bot.services.mail_validator email1@example.com email2@test.com
3. Через файл: python -m Bot.services.mail_validator -f emails.txt

2. Для телеграм бота следуйте инструкции в QUICK_START.md

3. Эта архитектура выдержит обслуживания аутрича 1200 email-адресов  

