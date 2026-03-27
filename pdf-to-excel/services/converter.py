"""
Unified PDF-to-Excel conversion engine.

Handles:
1. Real PDF files (text-based with tables, text-only, scanned/image PDFs)
2. Image files disguised as .pdf (OCR)
3. Office files disguised as .pdf (direct conversion)
"""

import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable

from config import UPLOAD_DIR, OUTPUT_DIR
from services.file_detector import (
    detect_file_type,
    is_image_type,
    is_office_type,
    is_pdf_type,
    get_type_description,
)
from services.excel_writer import write_tables_to_excel, write_text_to_excel


class ConversionResult:
    def __init__(self):
        self.success: bool = False
        self.output_path: Path | None = None
        self.detected_type: str = "unknown"
        self.pages_count: int = 0
        self.tables_count: int = 0
        self.error_message: str = ""
        self.method_used: str = ""


def convert_file(
    input_path: str | Path,
    progress_callback: Callable[[str, float], None] | None = None,
) -> ConversionResult:
    """
    Convert a file to Excel.

    Args:
        input_path: Path to the input file.
        progress_callback: Optional callback(message, progress_0_to_1).

    Returns:
        ConversionResult with output path and metadata.
    """
    result = ConversionResult()
    input_path = Path(input_path)

    def report(msg: str, pct: float):
        if progress_callback:
            progress_callback(msg, pct)

    try:
        # Step 1: Detect file type
        report("파일 유형 분석 중...", 0.05)
        file_type = detect_file_type(input_path)
        result.detected_type = file_type
        report(f"감지됨: {get_type_description(file_type)}", 0.10)

        # Generate output filename (remove spaces and special chars)
        import re
        stem = re.sub(r'[^\w\-]', '_', input_path.stem)
        output_name = f"{stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        output_path = OUTPUT_DIR / output_name

        # Step 2: Route to appropriate handler
        if is_pdf_type(file_type):
            report("PDF 처리 중...", 0.15)
            _convert_pdf(input_path, output_path, result, report)
        elif is_image_type(file_type):
            report("이미지 OCR 처리 중...", 0.15)
            _convert_image(input_path, output_path, result, report)
        elif is_office_type(file_type):
            report("Office 문서 처리 중...", 0.15)
            _convert_office(input_path, output_path, file_type, result, report)
        else:
            # Try as PDF anyway (might have unusual header)
            report("알 수 없는 형식 - PDF로 시도 중...", 0.15)
            try:
                _convert_pdf(input_path, output_path, result, report)
            except Exception:
                result.error_message = f"지원하지 않는 파일 형식: {file_type}"
                return result

        result.success = True
        result.output_path = output_path
        report("변환 완료!", 1.0)

    except Exception as e:
        result.error_message = str(e)
        report(f"오류: {e}", 1.0)

    return result


def _convert_pdf(
    input_path: Path,
    output_path: Path,
    result: ConversionResult,
    report: Callable,
):
    """Convert a real PDF file to Excel."""
    import pdfplumber

    report("PDF 열기 중...", 0.20)

    with pdfplumber.open(str(input_path)) as pdf:
        result.pages_count = len(pdf.pages)
        all_tables = []
        all_text_pages = []
        has_tables = False

        for i, page in enumerate(pdf.pages):
            pct = 0.20 + (0.60 * (i / max(len(pdf.pages), 1)))
            report(f"페이지 {i + 1}/{len(pdf.pages)} 처리 중...", pct)

            # Try table extraction first
            tables = page.extract_tables()
            if tables:
                has_tables = True
                for table in tables:
                    # Clean up None values
                    cleaned = []
                    for row in table:
                        cleaned.append([str(cell) if cell else "" for cell in row])
                    all_tables.append(cleaned)

            # Also extract text
            text = page.extract_text()
            if text:
                all_text_pages.append(text)

        # If tables were found, use table mode
        if has_tables:
            result.tables_count = len(all_tables)
            result.method_used = "pdfplumber (표 추출)"
            report("Excel 파일 생성 중 (표 모드)...", 0.85)
            write_tables_to_excel(all_tables, output_path)
        elif all_text_pages:
            # Check if PDF is scanned (very little text per page)
            avg_chars = sum(len(t) for t in all_text_pages) / max(len(all_text_pages), 1)
            if avg_chars < 50:
                # Likely scanned - try OCR
                report("스캔된 PDF 감지 - OCR 시도 중...", 0.50)
                _convert_scanned_pdf(input_path, output_path, result, report)
            else:
                result.method_used = "pdfplumber (텍스트 추출)"
                report("Excel 파일 생성 중 (텍스트 모드)...", 0.85)
                write_text_to_excel(all_text_pages, output_path)
        else:
            # No text at all - must be scanned
            report("텍스트 없음 - OCR 시도 중...", 0.30)
            _convert_scanned_pdf(input_path, output_path, result, report)


def _convert_scanned_pdf(
    input_path: Path,
    output_path: Path,
    result: ConversionResult,
    report: Callable,
):
    """Convert a scanned/image PDF using OCR."""
    import fitz  # PyMuPDF
    from PIL import Image
    import io

    try:
        import pytesseract
    except ImportError:
        raise RuntimeError(
            "OCR을 위해 pytesseract가 필요합니다. "
            "Tesseract OCR를 설치해주세요: https://github.com/UB-Mannheim/tesseract/wiki"
        )

    # Check if tesseract is available
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        # Try common Windows paths
        for path in [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                break
        else:
            raise RuntimeError(
                "Tesseract OCR가 설치되지 않았습니다.\n"
                "설치: https://github.com/UB-Mannheim/tesseract/wiki\n"
                "설치 후 프로그램을 재시작해주세요."
            )

    doc = fitz.open(str(input_path))
    result.pages_count = len(doc)
    all_text_pages = []

    # Detect available languages
    try:
        langs = pytesseract.get_languages()
        lang_str = "kor+eng" if "kor" in langs else "eng"
    except Exception:
        lang_str = "eng"

    for i, page in enumerate(doc):
        pct = 0.30 + (0.50 * (i / max(len(doc), 1)))
        report(f"OCR 처리 중: 페이지 {i + 1}/{len(doc)}...", pct)

        # Render page to high-res image
        mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
        pixmap = page.get_pixmap(matrix=mat)
        img_data = pixmap.tobytes("png")
        image = Image.open(io.BytesIO(img_data))

        # Preprocessing for better OCR
        image = image.convert("L")  # Grayscale

        # OCR
        text = pytesseract.image_to_string(image, lang=lang_str)
        if text.strip():
            all_text_pages.append(text)

    doc.close()

    if all_text_pages:
        result.method_used = f"OCR (pytesseract, {lang_str})"
        report("Excel 파일 생성 중...", 0.85)
        write_text_to_excel(all_text_pages, output_path)
    else:
        raise RuntimeError("OCR로 텍스트를 추출할 수 없습니다.")


def _convert_image(
    input_path: Path,
    output_path: Path,
    result: ConversionResult,
    report: Callable,
):
    """Convert an image file (disguised as .pdf) using OCR."""
    from PIL import Image

    try:
        import pytesseract
    except ImportError:
        raise RuntimeError("OCR을 위해 pytesseract와 Tesseract OCR 설치가 필요합니다.")

    # Try common Windows paths
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        for path in [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                break
        else:
            raise RuntimeError("Tesseract OCR가 설치되지 않았습니다.")

    report("이미지 로드 중...", 0.20)
    image = Image.open(str(input_path))
    image = image.convert("L")  # Grayscale for better OCR

    # Detect available languages
    try:
        langs = pytesseract.get_languages()
        lang_str = "kor+eng" if "kor" in langs else "eng"
    except Exception:
        lang_str = "eng"

    report("OCR 처리 중...", 0.40)
    text = pytesseract.image_to_string(image, lang=lang_str)

    result.pages_count = 1
    result.method_used = f"이미지 OCR ({lang_str})"

    if text.strip():
        report("Excel 파일 생성 중...", 0.85)
        write_text_to_excel([text], output_path)
    else:
        raise RuntimeError("이미지에서 텍스트를 추출할 수 없습니다.")


def _convert_office(
    input_path: Path,
    output_path: Path,
    file_type: str,
    result: ConversionResult,
    report: Callable,
):
    """Convert Office files (disguised as .pdf) to Excel."""

    if file_type in ("xlsx", "xls"):
        # Already Excel - just copy
        report("이미 Excel 파일입니다. 복사 중...", 0.50)
        shutil.copy2(str(input_path), str(output_path))
        result.method_used = "직접 복사 (이미 Excel)"
        result.pages_count = 1
        return

    if file_type == "docx":
        report("Word 문서에서 표 추출 중...", 0.30)
        from docx import Document

        doc = Document(str(input_path))
        tables = []

        # Extract tables from Word
        for table in doc.tables:
            rows = []
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                rows.append(cells)
            if rows:
                tables.append(rows)

        if tables:
            result.tables_count = len(tables)
            result.method_used = "Word 문서 표 추출"
            report("Excel 파일 생성 중...", 0.85)
            write_tables_to_excel(tables, output_path)
        else:
            # No tables - extract paragraphs as text
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            result.method_used = "Word 문서 텍스트 추출"
            report("Excel 파일 생성 중...", 0.85)
            write_text_to_excel([text], output_path)

        result.pages_count = 1
        return

    raise RuntimeError(f"지원하지 않는 Office 형식: {file_type}")
