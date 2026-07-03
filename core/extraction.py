"""Text extraction: PDF text-layer first, OCR fallback, image OCR.

Chosen from Repo B (Repo A had no OCR fallback — scanned PDFs silently
produced empty text and zero findings).
"""

import io
import os
import platform

import pdfplumber
import fitz  # PyMuPDF
from PIL import Image

try:
    import pytesseract
    if platform.system() == "Windows":
        _win_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if os.path.exists(_win_path):
            pytesseract.pytesseract.tesseract_cmd = _win_path
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

MIN_TEXT_LAYER_CHARS = 50


def _from_pdf_text_layer(file_path: str) -> str:
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception:
        pass
    return text.strip()


def _from_pdf_ocr(file_path: str) -> str:
    if not TESSERACT_AVAILABLE:
        return ""
    text = ""
    try:
        doc = fitz.open(file_path)
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            image = Image.open(io.BytesIO(pix.tobytes("png")))
            page_text = pytesseract.image_to_string(image)
            if page_text:
                text += page_text + "\n"
        doc.close()
    except Exception:
        pass
    return text.strip()


def _from_image(file_path: str) -> str:
    if not TESSERACT_AVAILABLE:
        return ""
    try:
        return pytesseract.image_to_string(Image.open(file_path)).strip()
    except Exception:
        return ""


def extraction_confidence(text: str) -> dict:
    """Grade how much usable text we recovered."""
    if not text:
        return {"level": "Low", "score": 0,
                "message": "No readable text extracted."}
    chars, words = len(text), len(text.split())
    if chars > 500 and words > 80:
        return {"level": "High", "score": 90,
                "message": "Strong text extraction quality."}
    if chars > 150 and words > 25:
        return {"level": "Medium", "score": 60,
                "message": "Partial extraction — manual review advised."}
    return {"level": "Low", "score": 30,
            "message": "Low quality — document may be scanned or unclear."}


def extract_text(file_path: str) -> dict:
    """Returns {text, method, confidence}."""
    ext = os.path.splitext(file_path)[1].lower()
    method = "none"
    text = ""

    if ext == ".pdf":
        text = _from_pdf_text_layer(file_path)
        method = "text-layer"
        if len(text) < MIN_TEXT_LAYER_CHARS:
            ocr_text = _from_pdf_ocr(file_path)
            if len(ocr_text) > len(text):
                text, method = ocr_text, "ocr"
    elif ext in (".png", ".jpg", ".jpeg"):
        text = _from_image(file_path)
        method = "image-ocr"

    return {
        "text": text,
        "method": method,
        "confidence": extraction_confidence(text),
    }
