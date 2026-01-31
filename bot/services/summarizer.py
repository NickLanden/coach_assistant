"""Service for summarizing boxing competition regulations via OpenAI."""

import json
import logging
import os
import re
from typing import Optional

from openai import OpenAI

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """Ты помощник по анализу положений о соревнованиях по боксу.
По тексту положения выдели и кратко сформулируй ключевую информацию:
- название и вид соревнования;
- даты и место проведения;
- организатор и контакты;
- весовые категории и возрастные группы;
- условия допуска (разряды, документы);
- сроки и порядок подачи заявок;
- прочие важные требования.
Отвечай структурированно, по пунктам, на русском языке. Без вводных фраз — только выжимка."""

def _normalize_event_name_to_nominative(s: str) -> str:
    """Привести название соревнования к именительному падежу (турнира → турнир и т.п.)."""
    if not s or not s.strip():
        return s
    t = s.strip()
    # типичные замены родительный → именительный
    replacements = [
        (" международного турнира ", " международный турнир "),
        (" международного турнира", " международный турнир"),
        ("турнира «", "турнир «"),
        ("турнира по", "турнир по"),
        ("соревнования по", "соревнования по"),
        ("соревнования «", "соревнование «"),
        ("кубка «", "кубок «"),
        ("кубка по", "кубок по"),
    ]
    for old, new in replacements:
        t = t.replace(old, new)
    return t.strip()


EXTRACT_SYSTEM_PROMPT = """По тексту положения о соревновании по боксу извлеки поля и верни только валидный JSON без markdown и комментариев.

Ключи:
- "event_name" — полное название соревнования в именительном падеже (например: «XXVIII международный турнир «Кубок...»», а не «международного турнира»).
- "event_name_v" — то же название в предложном падеже для фразы «Заявка на участие в/во ...» (например: «XXVIII международном турнире «Кубок...»»), чтобы предложение звучало естественно.
- "place" — место проведения: город, адрес/объект.
- "dates" — сроки проведения: даты или период.

Если чего-то нет в тексте — используй пустую строку для этого ключа."""


class Summarizer:
    """Summarize regulation documents using OpenAI Chat API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self._client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        self._model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def summarize(self, text: str) -> str:
        """
        Produce a structured summary of regulation text.

        Args:
            text: Full text extracted from the regulation document.

        Returns:
            Summary string.

        Raises:
            ValueError: If text is empty or API call fails.
        """
        text = (text or "").strip()
        if not text:
            raise ValueError("Text to summarize is empty")

        logger.info("Calling OpenAI summarize (model=%s, text_len=%d)", self._model, len(text))
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("OpenAI returned empty summary")
        logger.info("Summary received, length=%d", len(content.strip()))
        return content.strip()

    def extract_competition_info(self, text: str) -> dict[str, str]:
        """
        Extract event_name, place, dates from regulation text for use in applications.

        Args:
            text: Full or summarized text from the regulation document.

        Returns:
            Dict with keys "event_name", "place", "dates" (values may be empty strings).
        """
        text = (text or "").strip()[:50000]
        if not text:
            return {"event_name": "", "event_name_v": "", "place": "", "dates": ""}

        logger.debug("Extracting competition info via OpenAI (text_len=%d)", len(text))
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": EXTRACT_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        )
        content = (response.choices[0].message.content or "").strip()
        # Allow JSON inside code block
        if "```" in content:
            match = re.search(r"```(?:json)?\s*([\s\S]*?)```", content)
            if match:
                content = match.group(1).strip()
        try:
            data = json.loads(content)
            event_name = (data.get("event_name") or "").strip()
            event_name = _normalize_event_name_to_nominative(event_name) or event_name
            return {
                "event_name": event_name,
                "event_name_v": (data.get("event_name_v") or "").strip(),
                "place": (data.get("place") or "").strip(),
                "dates": (data.get("dates") or "").strip(),
            }
        except (json.JSONDecodeError, TypeError):
            return {"event_name": "", "event_name_v": "", "place": "", "dates": ""}
