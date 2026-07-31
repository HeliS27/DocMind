"""
Document Text Extraction Engine.
Satisfies Unit 9: Natural Language Processing (Phase 1 — document digitization).

Extraction strategy (in priority order):
  1. Plain text files      -> direct decode
  2. Digital ("born-text") PDFs -> embedded text layer via pypdf (fast, lossless, no binaries)
  3. Scanned PDFs / images -> Tesseract OCR rasterisation fallback

Rationale: running OCR on a PDF that already carries a text layer is both slower and
strictly lossier than reading that layer. OCR is therefore reserved for documents that
genuinely have no machine-readable text (true scans and photographs).
"""
import os
import io
import shutil
import logging
from PIL import Image

logger = logging.getLogger("DocMind-OCR")

# Minimum characters of extracted text for a PDF text layer to be considered usable.
# Below this we assume the PDF is a scan (image-only) and fall back to OCR.
MIN_TEXT_LAYER_CHARS = 100

# Common Windows install locations for the Tesseract binary, checked when it is not on PATH.
_WINDOWS_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
]


class OCRUnavailableError(RuntimeError):
    """Raised when a document requires OCR but the native OCR toolchain is not installed."""
    pass


def _resolve_tesseract() -> str:
    """
    Locate the Tesseract binary. Honours the TESSERACT_CMD env var, then PATH,
    then well-known Windows install directories.

    Returns the resolved path, or raises OCRUnavailableError with install guidance.
    """
    explicit = os.getenv("TESSERACT_CMD", "").strip()
    if explicit and os.path.isfile(explicit):
        return explicit

    on_path = shutil.which("tesseract")
    if on_path:
        return on_path

    for candidate in _WINDOWS_TESSERACT_PATHS:
        if candidate and os.path.isfile(candidate):
            return candidate

    raise OCRUnavailableError(
        "Tesseract OCR is not installed or not on PATH. It is a native binary and cannot "
        "be installed with pip.\n"
        "  Windows: winget install --id UB-Mannheim.TesseractOCR\n"
        "  Then either restart the shell, or set TESSERACT_CMD=<full path to tesseract.exe> in .env"
    )


def _resolve_poppler() -> str | None:
    """
    Locate the Poppler 'bin' directory used by pdf2image for PDF rasterisation.

    Returns an explicit poppler path if configured, or None to let pdf2image use PATH.
    Raises OCRUnavailableError when Poppler cannot be found at all.
    """
    explicit = os.getenv("POPPLER_PATH", "").strip()
    if explicit and os.path.isdir(explicit):
        return explicit

    if shutil.which("pdftoppm"):
        return None  # available on PATH; pdf2image will find it

    raise OCRUnavailableError(
        "Poppler is not installed or not on PATH; it is required to rasterise scanned PDFs "
        "for OCR. It is a native binary and cannot be installed with pip.\n"
        "  Windows: download poppler-windows and set POPPLER_PATH=<...\\poppler\\Library\\bin> in .env\n"
        "Note: PDFs that already contain a text layer do NOT need Poppler."
    )


def _ocr_image(image: Image.Image) -> str:
    """Run Tesseract OCR over a single PIL image."""
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = _resolve_tesseract()
    return pytesseract.image_to_string(image)


def _extract_pdf_text_layer(file_bytes: bytes) -> str:
    """
    Read the embedded text layer of a digital PDF. Returns "" when the PDF has no
    usable text layer (i.e. it is a scan) or when parsing fails.
    """
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n--- PAGE BREAK ---\n".join(pages).strip()
    except Exception as e:
        logger.warning(f"PDF text-layer read failed ({type(e).__name__}: {e}); will try OCR.")
        return ""


def _ocr_pdf(file_bytes: bytes, filename: str) -> str:
    """Rasterise a scanned PDF and OCR every page."""
    from pdf2image import convert_from_bytes
    poppler_path = _resolve_poppler()
    tesseract_cmd = _resolve_tesseract()  # fail fast before rasterising

    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    images = convert_from_bytes(file_bytes, poppler_path=poppler_path)
    text_pages = [pytesseract.image_to_string(img) for img in images]
    combined = "\n--- PAGE BREAK ---\n".join(text_pages)
    logger.info(f"OCR extracted {len(combined)} chars from {len(images)} PDF pages in {filename}")
    return combined


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """
    Extract text from an uploaded evidence file.

    Plain text is decoded directly; digital PDFs use their embedded text layer;
    scanned PDFs and images go through Tesseract OCR.
    """
    ext = os.path.splitext(filename)[1].lower()

    if ext in [".txt", ".log"]:
        return file_bytes.decode("utf-8", errors="ignore")

    if ext in [".png", ".jpg", ".jpeg"]:
        image = Image.open(io.BytesIO(file_bytes))
        text = _ocr_image(image)
        logger.info(f"OCR extracted {len(text)} chars from image {filename}")
        return text

    if ext == ".pdf":
        # Preferred path: the PDF already carries machine-readable text.
        text_layer = _extract_pdf_text_layer(file_bytes)
        if len(text_layer) >= MIN_TEXT_LAYER_CHARS:
            logger.info(
                f"Extracted {len(text_layer)} chars from the text layer of {filename} "
                f"(digital PDF — OCR not required)."
            )
            return text_layer

        # Fallback: image-only/scanned PDF genuinely needs OCR.
        logger.info(
            f"{filename} has no usable text layer ({len(text_layer)} chars); "
            f"falling back to Tesseract OCR."
        )
        return _ocr_pdf(file_bytes, filename)

    raise ValueError(f"Unsupported file format: {ext}")
