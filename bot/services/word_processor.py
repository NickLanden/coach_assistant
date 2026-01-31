"""Service for processing Word documents (.docx) — save and extract text."""

import logging
from pathlib import Path
from typing import Optional

from docx import Document
from telegram import Document as TelegramDocument

logger = logging.getLogger(__name__)


class WordProcessor:
    """Service for extracting text from Word (.docx) documents and saving them."""

    def __init__(self, documents_dir: str = "data/documents"):
        """
        Initialize Word processor.

        Args:
            documents_dir: Directory path for saving Word documents
        """
        self.documents_dir = Path(documents_dir)
        self.documents_dir.mkdir(parents=True, exist_ok=True)

    def save_document(
        self,
        document: TelegramDocument,
        file_data: bytes,
        filename: Optional[str] = None,
    ) -> Path:
        """
        Save Word (.docx) file to disk.

        Args:
            document: Telegram Document object
            file_data: Binary data of the file
            filename: Optional custom filename. If not provided, uses document.file_name

        Returns:
            Path to saved file
        """
        if filename is None:
            filename = document.file_name or f"document_{document.file_id}.docx"

        if not filename.lower().endswith(".docx"):
            filename = f"{filename}.docx"

        file_path = self.documents_dir / filename
        counter = 1
        original_path = file_path
        while file_path.exists():
            stem = original_path.stem
            suffix = original_path.suffix
            file_path = self.documents_dir / f"{stem}_{counter}{suffix}"
            counter += 1

        with open(file_path, "wb") as f:
            f.write(file_data)
        logger.info("Word doc saved: %s (%d bytes)", file_path.name, len(file_data))
        return file_path

    def extract_text(self, docx_path: Path) -> str:
        """
        Extract text from Word (.docx) file.

        Args:
            docx_path: Path to .docx file

        Returns:
            Extracted text as string

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not .docx or extraction fails
        """
        if not docx_path.exists():
            raise FileNotFoundError(f"File not found: {docx_path}")

        if docx_path.suffix.lower() != ".docx":
            raise ValueError(f"File is not a .docx: {docx_path}")

        text_parts = []
        try:
            doc = Document(str(docx_path))
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        text_parts.append(" | ".join(row_text))
        except Exception as e:
            raise ValueError(f"Error extracting text from Word document: {e}")

        return "\n\n".join(text_parts)

    def process_document(
        self,
        document: TelegramDocument,
        file_data: bytes,
        filename: Optional[str] = None,
    ) -> tuple[Path, str]:
        """
        Process Word document: save file and extract text.

        Args:
            document: Telegram Document object
            file_data: Binary data of the file
            filename: Optional custom filename

        Returns:
            Tuple of (saved_file_path, extracted_text)
        """
        saved_path = self.save_document(document, file_data, filename)
        text = self.extract_text(saved_path)
        logger.info("Word doc processed: %s (%d chars)", saved_path.name, len(text))
        return saved_path, text
