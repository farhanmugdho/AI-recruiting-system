import io
import re
from typing import Dict, Any
from fastapi import UploadFile

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None

try:
    import docx
except Exception:
    docx = None

try:
    from PIL import Image
    import pytesseract
except Exception:
    Image = None
    pytesseract = None


def _clean(text: str) -> str:
    text = text or ""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def extract_resume_text(file: UploadFile) -> Dict[str, Any]:
    name = (file.filename or "resume").lower()
    content = await file.read()
    content_type = (file.content_type or "").lower()

    if name.endswith(".pdf") or "pdf" in content_type:
        if not fitz:
            return {"text": "", "method": "pdf", "warning": "PyMuPDF is not installed."}
        doc = fitz.open(stream=content, filetype="pdf")
        pages = []
        for page in doc:
            pages.append(page.get_text("text"))
        text = _clean("\n".join(pages))
        return {"text": text[:20000], "method": "pymupdf", "warning": "" if text else "No extractable text found in PDF."}

    if name.endswith(".docx") or "wordprocessingml" in content_type:
        if not docx:
            return {"text": "", "method": "docx", "warning": "python-docx is not installed."}
        d = docx.Document(io.BytesIO(content))
        text = _clean("\n".join(p.text for p in d.paragraphs))
        return {"text": text[:20000], "method": "python-docx", "warning": "" if text else "No text found in DOCX."}

    if content_type.startswith("image/") or name.endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")):
        if not (Image and pytesseract):
            return {"text": "", "method": "ocr", "warning": "Image OCR requires Pillow + pytesseract and a Tesseract binary installed."}
        try:
            img = Image.open(io.BytesIO(content))
            text = _clean(pytesseract.image_to_string(img))
            return {"text": text[:20000], "method": "tesseract-ocr", "warning": "" if text else "OCR ran but found little/no text."}
        except Exception as e:
            return {"text": "", "method": "ocr", "warning": f"OCR failed: {e}"}

    # Fallback: try decoding as text
    try:
        text = _clean(content.decode("utf-8", errors="ignore"))
        return {"text": text[:20000], "method": "text-fallback", "warning": "" if text else "Unsupported file type or empty content."}
    except Exception:
        return {"text": "", "method": "unknown", "warning": "Unsupported resume format."}
