# Конфигурация

Все настройки задаются через переменные окружения. Рекомендуется использовать файл `.env` в корне проекта (копия `.env.example`).

## Переменные

| Переменная | Обязательность | Описание |
|------------|-----------------|----------|
| `TELEGRAM_BOT_TOKEN` | **Обязательно** | Токен бота от [@BotFather](https://t.me/BotFather). Без него приложение не запускается. |
| `OPENAI_API_KEY` | Опционально | Ключ API OpenAI. Нужен для суммаризации положений (PDF/Word). Без ключа суммаризация недоступна, бот выведет предупреждение при старте. |
| `OPENAI_MODEL` | Опционально | Модель OpenAI (по умолчанию `gpt-4o-mini`). Например: `gpt-4o`, `gpt-4o-mini`. |
| `LOG_LEVEL` | Опционально | Уровень логирования: `DEBUG`, `INFO`, `WARNING`, `ERROR`. По умолчанию `INFO`. Для отладки — `DEBUG`. |

## Файлы и директории

- **`.env`** — создаётся вручную на основе `.env.example`; в репозиторий не попадает.
- **`data/templates/`** — шаблон заявки `.docx` (рекомендуется `zayavka_template.docx`). Подробнее: `data/templates/README.md`.
- **`data/documents/`**, **`data/summaries/`**, **`data/regulations/`**, **`data/applications/`** — создаются при первом запуске при необходимости; содержимое в `.gitignore` (кроме .gitkeep).

## Пример .env

```env
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
```

В production рекомендуется задавать переменные через механизмы платформы (systemd, Docker, CI/CD), а не хранить `.env` в одном месте с кодом.
