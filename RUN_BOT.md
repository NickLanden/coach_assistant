# Как запустить бота «Заявка в ринг»

## 1. Перейти в папку бота

```bash
cd /Users/nlopatkin/.cursor/birbir/telegram_boxing_bot
```

## 2. Создать виртуальное окружение (если ещё нет)

```bash
python3 -m venv venv
source venv/bin/activate   # macOS/Linux
```

## 3. Установить зависимости

```bash
pip install -r requirements.txt
```

**Распознавание сканов (OCR):** если бот не извлекает текст из PDF (сообщение «скан без распознавания»), установите Tesseract и языковой пакет для русского:

- **macOS:** `brew install tesseract tesseract-lang`
- **Ubuntu/Debian:** `sudo apt install tesseract-ocr tesseract-ocr-rus`
- **Windows:** [установщик Tesseract](https://github.com/UB-Mannheim/tesseract/wiki), добавьте путь к `tesseract.exe` в PATH и установите данные для `rus`.

После установки перезапустите бота — сканы будут обрабатываться автоматически.

## 4. Настроить .env

```bash
cp .env.example .env
```

Откройте `.env` и укажите:
- **TELEGRAM_BOT_TOKEN** — токен от [@BotFather](https://t.me/BotFather) (создайте бота, если ещё нет)
- **OPENAI_API_KEY** и **OPENAI_MODEL** — нужны позже для суммаризации PDF (пока можно оставить заглушки)

## 5. Шаблон заявки (для создания заявок)

Чтобы бот мог формировать заявки в нужном формате, положите в папку **data/templates/** файл **zayavka_template.docx** — образец заявки (например, «Заявка Невского» или ваш типовой бланк). Бот будет открывать этот файл как шаблон, подставлять в него данные (название соревнований, организация, место, сроки, таблица спортсменов) и сохранять результат в data/applications/. Подробнее: **data/templates/README.md**.

Если шаблона нет, команда `/create_application` завершится ошибкой «Шаблон заявки не найден».

## 6. Запустить бота

```bash
python -m bot.main
```

В консоли не должно быть ошибок. При отсутствии `OPENAI_API_KEY` или шаблона заявки бот выведет предупреждение при старте. В Telegram найдите своего бота по имени и напишите `/start` или `/help`.

### Логирование

Уровень логов задаётся переменной **LOG_LEVEL** в `.env` (по умолчанию `INFO`). Допустимые значения: `DEBUG`, `INFO`, `WARNING`, `ERROR`. Для отладки установите `LOG_LEVEL=DEBUG`.

---

**Проверка:** отправьте боту `/start` — «Заявка в ринг» ответит приветствием и списком возможностей.
