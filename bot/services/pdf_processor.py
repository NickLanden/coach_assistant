"""Service for processing PDF documents (text extraction + OCR for scans)."""

import io
import logging
from pathlib import Path
from typing import Optional

import pdfplumber
from telegram import Document

logger = logging.getLogger(__name__)

# OCR fallback for scanned PDFs (optional dependencies)
try:
    import fitz  # PyMuPDF
    from PIL import Image
    import pytesseract
    _OCR_AVAILABLE = True
except ImportError:
    _OCR_AVAILABLE = False


class PDFProcessor:
    """Service for extracting text from PDF documents and saving them."""
    
    def __init__(self, documents_dir: str = "data/documents"):
        """
        Initialize PDF processor.
        
        Args:
            documents_dir: Directory path for saving PDF documents
        """
        self.documents_dir = Path(documents_dir)
        self.documents_dir.mkdir(parents=True, exist_ok=True)
    
    def save_pdf(self, document: Document, file_data: bytes, filename: Optional[str] = None) -> Path:
        """
        Save PDF file to disk.
        
        Args:
            document: Telegram Document object
            file_data: Binary data of the PDF file
            filename: Optional custom filename. If not provided, uses document.file_name
            
        Returns:
            Path to saved file
        """
        if filename is None:
            filename = document.file_name or f"document_{document.file_id}.pdf"
        
        # Ensure filename has .pdf extension
        if not filename.lower().endswith('.pdf'):
            filename = f"{filename}.pdf"
        
        file_path = self.documents_dir / filename
        
        # If file exists, add a number suffix
        counter = 1
        original_path = file_path
        while file_path.exists():
            stem = original_path.stem
            suffix = original_path.suffix
            file_path = self.documents_dir / f"{stem}_{counter}{suffix}"
            counter += 1
        
        # Write file
        with open(file_path, 'wb') as f:
            f.write(file_data)
        logger.info("PDF saved: %s (%d bytes)", file_path.name, len(file_data))
        return file_path
    
    def extract_text(self, pdf_path: Path) -> str:
        """
        Extract text from PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text as string
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist
            ValueError: If file is not a valid PDF
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        if not pdf_path.suffix.lower() == '.pdf':
            raise ValueError(f"File is not a PDF: {pdf_path}")
        
        text_parts = []
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as e:
            raise ValueError(f"Error extracting text from PDF: {str(e)}")

        text = "\n\n".join(text_parts)
        # Если текста нет или очень мало — пробуем OCR (скан)
        if not text.strip() or len(text.strip()) < 50:
            ocr_text = self._extract_text_ocr(pdf_path)
            if ocr_text.strip():
                return ocr_text
        return text

    def _extract_text_ocr(self, pdf_path: Path) -> str:
        """Extract text from PDF via OCR (for scanned pages). Returns empty string if OCR unavailable or fails."""
        if not _OCR_AVAILABLE:
            logger.debug("OCR skipped: pymupdf/pytesseract/PIL not installed")
            return ""
        try:
            doc = fitz.open(pdf_path)
            text_parts = []
            matrix = fitz.Matrix(2.0, 2.0)
            for page_num in range(len(doc)):
                page = doc[page_num]
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                png_bytes = pix.tobytes("png")
                img = Image.open(io.BytesIO(png_bytes))
                page_text = pytesseract.image_to_string(img, lang="rus+eng")
                if page_text and page_text.strip():
                    text_parts.append(page_text.strip())
            doc.close()
            return "\n\n".join(text_parts) if text_parts else ""
        except Exception as e:
            logger.warning("OCR failed for %s: %s", pdf_path.name, e)
            return ""

    def process_pdf(self, document: Document, file_data: bytes, filename: Optional[str] = None) -> tuple[Path, str]:
        """
        Process PDF: save file and extract text.
        
        Args:
            document: Telegram Document object
            file_data: Binary data of the PDF file
            filename: Optional custom filename
            
        Returns:
            Tuple of (saved_file_path, extracted_text)
        """
        # Save PDF
        saved_path = self.save_pdf(document, file_data, filename)
        
        # Extract text
        text = self.extract_text(saved_path)
        logger.info("PDF processed: %s, extracted %d chars", saved_path.name, len(text))
        return saved_path, text
