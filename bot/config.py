"""Paths and app constants. All paths are relative to project root (telegram_boxing_bot)."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Корень проекта (папка telegram_boxing_bot)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
REGULATIONS_DIR = DATA_DIR / "regulations"
SUMMARIES_DIR = DATA_DIR / "summaries"
DOCUMENTS_DIR = DATA_DIR / "documents"
TEMPLATES_DIR = DATA_DIR / "templates"
APPLICATIONS_DIR = DATA_DIR / "applications"

# Директории, которые должны существовать при работе бота
DATA_SUBDIRS = (REGULATIONS_DIR, SUMMARIES_DIR, DOCUMENTS_DIR, TEMPLATES_DIR, APPLICATIONS_DIR)


def ensure_data_dirs() -> None:
    """Создать рабочие директории, если их нет. Вызывать при старте приложения."""
    for d in DATA_SUBDIRS:
        d.mkdir(parents=True, exist_ok=True)
    logger.debug("Data dirs ensured: %s", [str(d) for d in DATA_SUBDIRS])
