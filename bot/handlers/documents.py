"""Handler for incoming PDF and Word documents (regulation summaries)."""

import asyncio
import json
import logging
from datetime import datetime
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

from telegram import Update
from telegram.ext import ContextTypes

from bot.config import DOCUMENTS_DIR, REGULATIONS_DIR, SUMMARIES_DIR
from bot.messages import (
    COMMANDS_QUICK_HELP,
    DOC_DOWNLOAD_FAILED,
    DOC_FILE_TOO_LARGE,
    DOC_NO_TEXT,
    DOC_OPENAI_ERROR,
    DOC_OPENAI_KEY_INVALID,
    DOC_ONLY_PDF_DOCX,
    DOC_PARSE_ERROR,
    DOC_PDF_NO_TEXT,
    DOC_PROCESS_ERROR,
    DOC_PROCESSING,
    DOC_SUMMARY_ERROR,
    SUMMARY_HEADER,
)
from bot.services.pdf_processor import PDFProcessor
from bot.services.summarizer import Summarizer
from bot.services.word_processor import WordProcessor

logger = logging.getLogger(__name__)

MAX_FILE_SIZE_MB = 15.0
MAX_FILE_SIZE_BYTES = int(MAX_FILE_SIZE_MB * 1024 * 1024)
TELEGRAM_MAX_MESSAGE_LENGTH = 4096
# Лимит символов для OpenAI (gpt-4o-mini ~128k токенов, ~4 симв/токен — оставляем запас)
MAX_TEXT_FOR_SUMMARY_CHARS = 100_000


def _process_document_sync(file_data: bytes, filename: str, suffix: str) -> str:
    """Синхронная обработка PDF/Word: сохранение и извлечение текста. Возвращает текст или поднимает исключение."""
    doc = SimpleNamespace(file_name=filename, file_id="")
    if suffix == ".pdf":
        processor = PDFProcessor(documents_dir=str(DOCUMENTS_DIR))
        _, text = processor.process_pdf(doc, file_data, filename)
    else:
        processor = WordProcessor(documents_dir=str(DOCUMENTS_DIR))
        _, text = processor.process_document(doc, file_data, filename)
    return text


def _split_message(text: str, max_len: int = TELEGRAM_MAX_MESSAGE_LENGTH) -> list[str]:
    """Split long text into chunks under max_len, breaking at newlines when possible."""
    if len(text) <= max_len:
        return [text] if text else []
    chunks = []
    rest = text
    while rest:
        if len(rest) <= max_len:
            chunks.append(rest)
            break
        chunk = rest[:max_len]
        last_nl = chunk.rfind("\n")
        if last_nl > max_len // 2:
            chunk = chunk[: last_nl + 1]
            rest = rest[last_nl + 1 :]
        else:
            rest = rest[max_len:]
        chunks.append(chunk)
    return chunks


async def handle_regulation_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Download PDF or Word doc, extract text, summarize via OpenAI, send summary and save to data/summaries."""
    if not update.message or not update.message.document:
        return

    user_id = update.effective_user.id if update.effective_user else None
    document = update.message.document
    filename = document.file_name or f"document_{document.file_id}"
    suffix = Path(filename).suffix.lower()

    if suffix not in (".pdf", ".docx"):
        logger.info("User %s sent unsupported file: %s (suffix %s)", user_id, filename, suffix)
        await update.message.reply_text(DOC_ONLY_PDF_DOCX)
        return

    logger.info("User %s sent document: %s (size %s bytes)", user_id, document.file_name, document.file_size)
    if document.file_size and document.file_size > MAX_FILE_SIZE_BYTES:
        logger.warning("User %s: document rejected (too large: %s bytes)", user_id, document.file_size)
        await update.message.reply_text(DOC_FILE_TOO_LARGE.format(max_mb=MAX_FILE_SIZE_MB))
        return

    await update.message.reply_text(DOC_PROCESSING)

    try:
        tg_file = await context.bot.get_file(document.file_id)
        buf = BytesIO()
        await tg_file.download_to_memory(out=buf)
        file_data = buf.getvalue()
    except Exception as e:
        logger.exception("Не удалось скачать файл из Telegram")
        await update.message.reply_text(DOC_DOWNLOAD_FAILED.format(error=e))
        return

    try:
        text = await asyncio.to_thread(_process_document_sync, file_data, filename, suffix)
    except ValueError as e:
        logger.exception("Ошибка разбора документа")
        await update.message.reply_text(DOC_PARSE_ERROR.format(error=e))
        return
    except Exception as e:
        logger.exception("Ошибка при обработке файла")
        await update.message.reply_text(DOC_PROCESS_ERROR)
        return

    if not text.strip():
        logger.warning("User %s: no text extracted from %s", user_id, filename)
        if suffix == ".pdf":
            await update.message.reply_text(DOC_PDF_NO_TEXT)
        else:
            await update.message.reply_text(DOC_NO_TEXT)
        return

    if len(text) > MAX_TEXT_FOR_SUMMARY_CHARS:
        text = text[:MAX_TEXT_FOR_SUMMARY_CHARS] + "\n\n[... текст обрезан из-за ограничения длины ...]"

    summarizer = Summarizer()
    try:
        summary, competition_info = await asyncio.gather(
            asyncio.to_thread(summarizer.summarize, text),
            asyncio.to_thread(summarizer.extract_competition_info, text),
        )
        if user_id is not None:
            REGULATIONS_DIR.mkdir(parents=True, exist_ok=True)
            reg_path = REGULATIONS_DIR / f"user_{user_id}.json"
            data = {}
            if reg_path.exists():
                try:
                    data = json.loads(reg_path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    pass
            data["event_name"] = competition_info.get("event_name", "")
            data["event_name_v"] = competition_info.get("event_name_v", "")
            data["place"] = competition_info.get("place", "")
            data["dates"] = competition_info.get("dates", "")
            reg_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
    except ValueError as e:
        logger.exception("Ошибка суммаризации (OpenAI)")
        await update.message.reply_text(DOC_SUMMARY_ERROR.format(error=e))
        return
    except Exception as e:
        logger.exception("Ошибка при обращении к OpenAI")
        if "invalid_api_key" in str(e).lower() or "401" in str(e) or "authentication" in str(e).lower():
            await update.message.reply_text(DOC_OPENAI_KEY_INVALID)
        else:
            msg = DOC_OPENAI_ERROR.format(error=e)
            if len(msg) > 4000:
                msg = msg[:4000] + "..."
            await update.message.reply_text(msg)
        return

    SUMMARIES_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).stem or "document"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    summary_path = SUMMARIES_DIR / f"{safe_name}_{timestamp}.txt"
    summary_path.write_text(summary, encoding="utf-8")
    logger.info("User %s: summary saved to %s, reply sent", user_id, summary_path.name)

    full_reply = SUMMARY_HEADER.format(summary=summary)
    for chunk in _split_message(full_reply):
        await update.message.reply_text(chunk)
    await update.message.reply_text(COMMANDS_QUICK_HELP)
