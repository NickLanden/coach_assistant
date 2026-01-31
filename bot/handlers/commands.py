"""Command handlers: /start, /help."""

import logging

from telegram import Update
from telegram.ext import ContextTypes

from bot.messages import HELP_FULL, START_GREETING

logger = logging.getLogger(__name__)


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start — greeting and short instructions."""
    user_id = update.effective_user.id if update.effective_user else None
    logger.info("User %s sent /start", user_id)
    await update.message.reply_text(START_GREETING)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help — usage help."""
    user_id = update.effective_user.id if update.effective_user else None
    logger.info("User %s sent /help", user_id)
    await update.message.reply_text(HELP_FULL)
