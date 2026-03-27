"""Detect real file type using magic bytes (no external dependency needed)."""

from pathlib import Path

# Magic byte signatures for common file types
SIGNATURES = {
    # PDF
    b"%PDF": "pdf",
    # Images
    b"\xff\xd8\xff": "jpeg",
    b"\x89PNG\r\n\x1a\n": "png",
    b"GIF87a": "gif",
    b"GIF89a": "gif",
    b"II\x2a\x00": "tiff",  # Little-endian TIFF
    b"MM\x00\x2a": "tiff",  # Big-endian TIFF
    b"BM": "bmp",
    b"RIFF": "webp",  # WebP (RIFF container)
    # Microsoft Office (ZIP-based: docx, xlsx, pptx)
    b"PK\x03\x04": "zip_archive",
    # Legacy Microsoft Office
    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1": "ole2",  # .doc, .xls, .ppt
}


def detect_file_type(file_path: str | Path) -> str:
    """
    Detect real file type from magic bytes.

    Returns one of:
        "pdf", "jpeg", "png", "gif", "tiff", "bmp", "webp",
        "xlsx", "docx", "xls", "doc", "image", "unknown"
    """
    file_path = Path(file_path)
    if not file_path.exists():
        return "unknown"

    with open(file_path, "rb") as f:
        header = f.read(64)

    if len(header) < 2:
        return "unknown"

    # Check magic bytes
    for sig, file_type in SIGNATURES.items():
        if header[: len(sig)] == sig:
            if file_type == "zip_archive":
                return _detect_office_type(file_path)
            if file_type == "ole2":
                return _detect_legacy_office(file_path)
            if file_type == "webp":
                # Verify it's actually WebP (RIFF....WEBP)
                if len(header) >= 12 and header[8:12] == b"WEBP":
                    return "webp"
                return "unknown"
            return file_type

    return "unknown"


def _detect_office_type(file_path: Path) -> str:
    """Detect whether a ZIP-based file is xlsx, docx, or pptx."""
    import zipfile

    try:
        with zipfile.ZipFile(file_path) as zf:
            names = zf.namelist()
            # Check for content types
            if "[Content_Types].xml" in names:
                content = zf.read("[Content_Types].xml").decode("utf-8", errors="ignore")
                if "spreadsheet" in content.lower() or "worksheet" in content.lower():
                    return "xlsx"
                if "wordprocessing" in content.lower():
                    return "docx"
                if "presentation" in content.lower():
                    return "pptx"
            # Fallback: check directory structure
            for name in names:
                if name.startswith("xl/"):
                    return "xlsx"
                if name.startswith("word/"):
                    return "docx"
                if name.startswith("ppt/"):
                    return "pptx"
    except zipfile.BadZipFile:
        pass
    return "zip_archive"


def _detect_legacy_office(file_path: Path) -> str:
    """Detect whether an OLE2 file is xls, doc, or ppt."""
    # Simple heuristic: check file extension since OLE2 detection is complex
    ext = file_path.suffix.lower()
    if ext in (".xls", ".xlsx"):
        return "xls"
    if ext in (".doc", ".docx"):
        return "doc"
    if ext in (".ppt", ".pptx"):
        return "ppt"
    # Try to read as Excel first (most common case)
    return "xls"


def is_image_type(file_type: str) -> bool:
    return file_type in ("jpeg", "png", "gif", "tiff", "bmp", "webp")


def is_pdf_type(file_type: str) -> bool:
    return file_type == "pdf"


def is_office_type(file_type: str) -> bool:
    return file_type in ("xlsx", "docx", "xls", "doc", "pptx", "ppt")


def get_type_description(file_type: str) -> str:
    """Get Korean description for file type."""
    descriptions = {
        "pdf": "PDF 문서",
        "jpeg": "JPEG 이미지",
        "png": "PNG 이미지",
        "gif": "GIF 이미지",
        "tiff": "TIFF 이미지",
        "bmp": "BMP 이미지",
        "webp": "WebP 이미지",
        "xlsx": "Excel 문서 (xlsx)",
        "xls": "Excel 문서 (xls)",
        "docx": "Word 문서 (docx)",
        "doc": "Word 문서 (doc)",
        "pptx": "PowerPoint (pptx)",
        "ppt": "PowerPoint (ppt)",
        "unknown": "알 수 없는 형식",
    }
    return descriptions.get(file_type, file_type)
