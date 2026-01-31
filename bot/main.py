"""Entry point for the Telegram bot «Заявка в ринг» — положения и заявки по боксу."""

import logging
import os

from dotenv import load_dotenv

from bot.utils.logging_config import setup_logging

load_dotenv()

setup_logging()
logger = logging.getLogger(__name__)

from telegram import BotCommand, Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.config import ensure_data_dirs
from bot.handlers.application_flow import build_application_conversation_handler
from bot.handlers.commands import cmd_help, cmd_start
from bot.handlers.documents import handle_regulation_document

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is not set in environment or .env")

# Предупреждение при отсутствии опциональных настроек
if not os.getenv("OPENAI_API_KEY"):
    logger.warning("OPENAI_API_KEY not set — суммаризация положений (PDF/Word) будет недоступна")

# Меню команд (отображается при нажатии на кнопку меню в чате с ботом)
BOT_COMMANDS = [
    BotCommand("start", "Приветствие и инструкции"),
    BotCommand("help", "Справка по командам"),
    BotCommand("create_application", "Создать заявку на соревнование"),
]


async def post_init(application: Application) -> None:
    """Устанавливает меню команд бота в Telegram."""
    await application.bot.set_my_commands(BOT_COMMANDS)
    logger.info("Bot menu commands set: start, help, create_application")


def main() -> None:
    logger.info("Starting «Заявка в ринг»...")
    ensure_data_dirs()
    from bot.services.word_generator import _get_template_path
    if _get_template_path() is None:
        logger.warning("Шаблон заявки не найден в data/templates/ — /create_application будет выдавать ошибку")
    application = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(build_application_conversation_handler())
    application.add_handler(
        MessageHandler(
            filters.Document.PDF | filters.Document.DOCX,
            handle_regulation_document,
        )
    )
    logger.info("Handlers registered: /start, /help, application flow, PDF and Word documents")

    logger.info("Starting polling...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
