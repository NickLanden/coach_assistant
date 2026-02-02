# Деплой в production

**Первая установка на пустой сервер:** пошаговая инструкция — [SETUP_SERVER.md](SETUP_SERVER.md) (доставка кода, venv, .env, systemd).

## Требования

- Python 3.10+
- Доступ в интернет (Telegram API, при использовании суммаризации — OpenAI API).
- Для OCR по отсканированным PDF — установленный Tesseract и языковые данные (например, `rus`).

## Подготовка

Для первой установки на сервер — [SETUP_SERVER.md](SETUP_SERVER.md). Там же: доставка кода, venv, `.env`, шаблон заявки, пользователь и systemd. Переменные окружения — [CONFIGURATION.md](CONFIGURATION.md). Рабочие директории в `data/` создаются при старте автоматически (`ensure_data_dirs()` в `main.py`).

## Запуск

- Локально / на сервере:
  ```bash
  python -m bot.main
  ```
- Рекомендуется запускать под процесс-менеджером (systemd, supervisord и т.п.), чтобы бот перезапускался при падении и при перезагрузке сервера.

## Пример systemd

Полный unit-файл и пошаговая настройка — [SETUP_SERVER.md](SETUP_SERVER.md), раздел 7. После создания файла:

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
