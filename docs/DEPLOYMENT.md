# Деплой в production

## Требования

- Python 3.10+
- Доступ в интернет (Telegram API, при использовании суммаризации — OpenAI API).
- Для OCR по отсканированным PDF — установленный Tesseract и языковые данные (например, `rus`).

## Подготовка

1. Клонировать репозиторий и перейти в каталог бота.
2. Создать виртуальное окружение и установить зависимости:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Linux/macOS
   pip install -r requirements.txt
   ```
3. Настроить переменные окружения (см. [CONFIGURATION.md](CONFIGURATION.md)):
   - Обязательно: `TELEGRAM_BOT_TOKEN`.
   - Для суммаризации: `OPENAI_API_KEY`, при необходимости `OPENAI_MODEL`.
   - По желанию: `LOG_LEVEL`.
4. Положить шаблон заявки в `data/templates/zayavka_template.docx` (см. `data/templates/README.md`).
5. Убедиться, что рабочие директории создаются при старте (вызов `ensure_data_dirs()` в `main.py`); при первом запуске они создадутся автоматически.

## Запуск

- Локально / на сервере:
  ```bash
  python -m bot.main
  ```
- Рекомендуется запускать под процесс-менеджером (systemd, supervisord и т.п.), чтобы бот перезапускался при падении и при перезагрузке сервера.

## Пример systemd

Файл `/etc/systemd/system/zayavka-v-ring.service` (пути и пользователь — под себя):

```ini
[Unit]
Description=Telegram bot «Заявка в ринг»
After=network.target

[Service]
Type=simple
User=bot
WorkingDirectory=/opt/telegram_boxing_bot
EnvironmentFile=/opt/telegram_boxing_bot/.env
ExecStart=/opt/telegram_boxing_bot/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

После правок:

```bash
sudo systemctl daemon-reload
sudo systemctl enable zayavka-v-ring
sudo systemctl start zayavka-v-ring
sudo systemctl status zayavka-v-ring
```

## Логи

- Вывод идёт в stdout/stderr; при использовании systemd логи доступны через `journalctl -u zayavka-v-ring -f`.
- Уровень детализации задаётся переменной `LOG_LEVEL` (по умолчанию `INFO`).

## Безопасность

- Не коммитить `.env` и токены в репозиторий.
- Ограничить доступ к каталогу `data/` (файлы пользователей и сгенерированные заявки).
- В production использовать отдельного пользователя ОС для процесса бота и минимально необходимые права.

## Обновление

1. Остановить сервис.
2. Обновить код (git pull и т.п.), при необходимости обновить зависимости: `pip install -r requirements.txt`.
3. Запустить сервис снова.
