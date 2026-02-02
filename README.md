# Заявка в ринг

Telegram-бот для работы с положениями о соревнованиях по боксу и заявками на участие: суммаризация положений (PDF/Word) и создание заявок по спортсменам.

## Функциональность

1. **Суммаризация положений о соревнованиях**
   - Загрузка PDF и Word (.docx) с положениями
   - Извлечение текста (в т.ч. OCR по сканам при установленном Tesseract)
   - Краткая выжимка через OpenAI API, сохранение в `data/summaries/` и метаданных в `data/regulations/`

2. **Создание заявок на участие**
   - Интерактивный ввод организации и данных по спортсменам (ФИО, год рождения, вес, разряд, тренеры)
   - Подстановка названия, места и дат из последнего загруженного положения
   - Генерация Word-документа по шаблону из `data/templates/` и отправка в чат

## Требования

- Python 3.10+
- Токен бота от [@BotFather](https://t.me/BotFather)
- Для суммаризации — ключ OpenAI; для OCR по сканам — Tesseract (опционально)

## Быстрый старт

1. Клонируйте репозиторий и перейдите в каталог бота.
2. Создайте виртуальное окружение и установите зависимости:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # macOS/Linux
   pip install -r requirements.txt
   ```
3. Настройте окружение:
   ```bash
   cp .env.example .env
   # Заполните TELEGRAM_BOT_TOKEN (обязательно), при необходимости OPENAI_API_KEY и OPENAI_MODEL
   ```
4. Положите шаблон заявки в `data/templates/zayavka_template.docx` (см. `data/templates/README.md`).
5. Запуск:
   ```bash
   python -m bot.main
   ```

Подробная пошаговая инструкция: [RUN_BOT.md](RUN_BOT.md).

## Конфигурация

| Переменная | Обязательно | Описание |
|------------|--------------|----------|
| `TELEGRAM_BOT_TOKEN` | Да | Токен от @BotFather |
| `OPENAI_API_KEY` | Нет | Ключ OpenAI для суммаризации положений |
| `OPENAI_MODEL` | Нет | Модель (по умолчанию `gpt-4o-mini`) |
| `LOG_LEVEL` | Нет | `DEBUG`, `INFO`, `WARNING`, `ERROR` (по умолчанию `INFO`) |

Подробнее: [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Команды бота

- `/start` — приветствие и инструкции
- `/create_application`, `/new_application` — создание заявки на соревнование
- `/help` — справка
- Отправка PDF или .docx — суммаризация положения (при настроенном OpenAI)

## Документация

- [RUN_BOT.md](RUN_BOT.md) — пошаговый запуск и настройка (в т.ч. Tesseract)
- [docs/SETUP_SERVER.md](docs/SETUP_SERVER.md) — **установка на сервер с нуля** (код, venv, .env, systemd)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — архитектура и компоненты
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md) — переменные окружения и файлы
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — деплой в production (systemd и др.)
- [data/templates/README.md](data/templates/README.md) — формат шаблона заявки

## Структура проекта

```
telegram_boxing_bot/
├── bot/
│   ├── handlers/       # Обработчики: команды, документы, заявка
│   ├── services/       # PDF, Word, суммаризация, генерация заявок
│   ├── utils/          # Логирование
│   ├── config.py       # Пути и ensure_data_dirs
│   ├── main.py         # Точка входа
│   └── messages.py     # Тексты бота
├── data/               # Документы, заявки, суммаризации, шаблоны (создаются при работе)
├── docs/               # Документация
├── .env.example        # Пример переменных окружения
├── requirements.txt
└── README.md
```

## Production

- При старте создаются рабочие директории в `data/` при необходимости.
- Секреты задаются только через переменные окружения (`.env` не коммитится).
- Рекомендуется запускать под systemd или аналогом с автоперезапуском. Пример unit-файла: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Лицензия

См. репозиторий.
