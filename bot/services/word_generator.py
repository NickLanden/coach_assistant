"""Generate Word application documents from a template.

Uses data/templates/zayavka_template.docx as template: open it, fill in
event name, org, place, dates, athletes table, and count in medical text, then save.
"""

import re
import logging
from datetime import datetime
from pathlib import Path

from docx import Document

from bot.config import APPLICATIONS_DIR, TEMPLATES_DIR

logger = logging.getLogger(__name__)


def _get_template_path() -> Path | None:
    """Путь к шаблону: zayavka_template.docx или первый .docx в data/templates/."""
    canonical = TEMPLATES_DIR / "zayavka_template.docx"
    if canonical.exists():
        return canonical
    for f in sorted(TEMPLATES_DIR.iterdir()):
        if f.suffix.lower() == ".docx":
            return f
    return None


def _human_count_word(n: int) -> str:
    """Склонение «человек»: 1 человека, 2/3/4/5... человек."""
    if n == 1:
        return "человека"
    return "человек"


def _v_or_vo(event_text: str) -> str:
    """Выбор предлога «в» или «во» перед названием соревнования (предложный падеж).
    «Во» используется перед сочетаниями «в» + согласная (вторник, Всероссийских и т.п.)."""
    t = (event_text or "").strip()
    if not t:
        return "в "
    # Первое слово (или начало после кавычки/скобки)
    first = t.lstrip("«\"'").split()[0] if t else ""
    if not first:
        return "в "
    first_lower = first.lower()
    # во + в + согласная: вторник, всероссийских, всех, многих
    if len(first_lower) > 1 and first_lower[0] == "в" and first_lower[1] in "тсзмнрклбвгджз":
        return "во "
    return "в "


def _get_run_font(run):
    """Получить шрифт из run (name, size, bold) для копирования."""
    if run is None:
        return {}
    return {
        "name": run.font.name,
        "size": run.font.size,
        "bold": run.font.bold,
    }


def _apply_font_to_run(run, font: dict) -> None:
    """Применить сохранённый шрифт к run."""
    if not run or not font:
        return
    if font.get("name") is not None:
        run.font.name = font["name"]
    if font.get("size") is not None:
        run.font.size = font["size"]
    if font.get("bold") is not None:
        run.font.bold = font["bold"]


def _set_paragraph_text(paragraph, text: str) -> None:
    """Заменить весь текст абзаца, сохраняя шрифт первого run."""
    font = {}
    if paragraph.runs:
        font = _get_run_font(paragraph.runs[0])
    paragraph.clear()
    run = paragraph.add_run(text)
    _apply_font_to_run(run, font)


def build_application_doc(user_data: dict) -> Path:
    """
    Собрать .docx заявку из шаблона, подставив данные.

    Шаблон: data/templates/zayavka_template.docx (образец заявки).
    Подставляются: название соревнований, организация, место, сроки,
    таблица спортсменов, количество в тексте про медосмотр.

    Args:
        user_data: "org_name", "athletes" (list of dicts: full_name, year_birth,
            weight_category, rank, coach). Optional: "event_name", "place", "dates".

    Returns:
        Path to the saved .docx file.
    """
    template_path = _get_template_path()
    if template_path is None:
        raise FileNotFoundError(
            "Шаблон заявки не найден. Положите в data/templates/ файл .docx "
            "(например zayavka_template.docx или образец заявки). См. data/templates/README.md."
        )

    APPLICATIONS_DIR.mkdir(parents=True, exist_ok=True)

    doc = Document(str(template_path))

    event_name = (user_data.get("event_name") or "").strip()
    event_name_v = (user_data.get("event_name_v") or "").strip() or event_name
    place = (user_data.get("place") or "").strip()
    dates = (user_data.get("dates") or "").strip()
    org_name = (user_data.get("org_name") or "").strip() or "—"
    athletes = user_data.get("athletes") or []
    athletes_count = len(athletes)
    count_word = _human_count_word(athletes_count)

    # Заголовок: «Заявка на участие в/во» + название в предложном падеже
    header_event = event_name_v or event_name
    v_vo = _v_or_vo(header_event)
    title_line = f"Заявка на участие {v_vo}{header_event}".strip() if header_event else ""

    for para in doc.paragraphs:
        t = para.text.strip()
        if t.startswith("Заявка на участие в") or t.startswith("Заявка на участие во"):
            if title_line:
                _set_paragraph_text(para, title_line)
            break

    # Замена «от команды ...», место, сроки
    for para in doc.paragraphs:
        t = para.text.strip()
        if t.startswith("от команды"):
            _set_paragraph_text(para, f"от команды {org_name}")
        elif t.startswith("Место проведение:") or t.startswith("Место проведения:"):
            label = "Место проведения:"
            _set_paragraph_text(para, f"{label} {place}" if place else t)
        elif t.startswith("Сроки проведения:"):
            _set_paragraph_text(para, f"Сроки проведения: {dates}" if dates else t)
        elif "Боксеры в количестве" in t and "прошли медицинский" in t:
            new_t = re.sub(
                r"Боксеры в количестве \d+ (?:человек|человека)",
                f"Боксеры в количестве {athletes_count} {count_word}",
                t,
                count=1,
            )
            _set_paragraph_text(para, new_t)

    # Таблица: первая таблица — таблица спортсменов; подстраивается под кол-во спортсменов
    if athletes and doc.tables:
        table = doc.tables[0]
        header_rows = 1
        needed_rows = header_rows + len(athletes)
        num_cols = 7

        # Сохраняем шрифт из шаблона: первая строка данных или заголовок
        row_fonts = []
        ref_row = header_rows if len(table.rows) > header_rows else 0
        for c in range(min(num_cols, len(table.rows[ref_row].cells))):
            cell = table.rows[ref_row].cells[c]
            run = cell.paragraphs[0].runs[0] if cell.paragraphs[0].runs else None
            row_fonts.append(_get_run_font(run))
        while len(row_fonts) < num_cols:
            row_fonts.append({})

        # Добавляем строки, если спортсменов больше, чем в шаблоне
        while len(table.rows) < needed_rows:
            table.add_row()

        def _set_cell(cell, value: str, col: int) -> None:
            cell.text = value
            if col < len(row_fonts) and cell.paragraphs[0].runs:
                _apply_font_to_run(cell.paragraphs[0].runs[0], row_fonts[col])

        # Заполняем строки данными
        for i, a in enumerate(athletes):
            row = table.rows[header_rows + i].cells
            _set_cell(row[0], str(i + 1), 0)
            _set_cell(row[1], (a.get("full_name") or "").strip() or "—", 1)
            _set_cell(row[2], (a.get("year_birth") or "").strip() or "—", 2)
            _set_cell(row[3], (a.get("rank") or "").strip() or "—", 3)
            _set_cell(row[4], (a.get("weight_category") or "").strip() or "—", 4)
            _set_cell(row[5], (a.get("coach") or "").strip() or "—", 5)
            _set_cell(row[6], "Допущен\n«___»____202__г.", 6)

        # Очищаем лишние строки, если спортсменов меньше, чем в шаблоне
        for i in range(needed_rows, len(table.rows)):
            for cell in table.rows[i].cells:
                cell.text = ""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_org = "".join(c for c in org_name if c.isalnum() or c in " _-")[:30] or "application"
    filename = f"zayavka_{safe_org}_{timestamp}.docx"
    file_path = APPLICATIONS_DIR / filename
    doc.save(str(file_path))
    logger.info("Application doc saved: %s (%d athletes)", file_path.name, len(athletes))
    return file_path
