"""Write extracted data to Excel files."""

from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


def write_tables_to_excel(
    tables: list[list[list[str]]],
    output_path: str | Path,
    sheet_names: list[str] | None = None,
) -> Path:
    """
    Write extracted tables to an Excel file.

    Args:
        tables: List of tables. Each table is a list of rows, each row is a list of cell values.
        output_path: Path for the output .xlsx file.
        sheet_names: Optional list of sheet names (one per table).

    Returns:
        Path to the created Excel file.
    """
    output_path = Path(output_path)
    wb = Workbook()

    # Remove default sheet
    if wb.sheetnames:
        wb.remove(wb.active)

    if not tables:
        ws = wb.create_sheet("Sheet1")
        ws.cell(row=1, column=1, value="(변환된 데이터 없음)")
        wb.save(str(output_path))
        return output_path

    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font_white = Font(bold=True, size=11, color="FFFFFF")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for idx, table in enumerate(tables):
        if sheet_names and idx < len(sheet_names):
            name = sheet_names[idx][:31]  # Excel sheet name max 31 chars
        else:
            name = f"Table {idx + 1}" if len(tables) > 1 else "Sheet1"

        ws = wb.create_sheet(name)

        for row_idx, row in enumerate(table):
            for col_idx, cell_value in enumerate(row):
                cell = ws.cell(row=row_idx + 1, column=col_idx + 1, value=cell_value)
                cell.border = thin_border
                cell.alignment = Alignment(wrap_text=True, vertical="top")

                # Style header row
                if row_idx == 0:
                    cell.font = header_font_white
                    cell.fill = header_fill

        # Auto-adjust column widths
        for col_idx in range(1, ws.max_column + 1):
            max_length = 0
            for row_idx in range(1, ws.max_row + 1):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val:
                    # Approximate width for Korean characters
                    length = sum(2 if ord(c) > 127 else 1 for c in str(val))
                    max_length = max(max_length, min(length, 50))
            ws.column_dimensions[get_column_letter(col_idx)].width = max(max_length + 2, 8)

    wb.save(str(output_path))
    return output_path


def write_text_to_excel(
    pages_text: list[str],
    output_path: str | Path,
) -> Path:
    """
    Write extracted text (one page per sheet) to Excel.
    Splits text into rows by newlines and attempts column splitting by whitespace.
    """
    output_path = Path(output_path)
    wb = Workbook()

    if wb.sheetnames:
        wb.remove(wb.active)

    if not pages_text:
        ws = wb.create_sheet("Sheet1")
        ws.cell(row=1, column=1, value="(변환된 데이터 없음)")
        wb.save(str(output_path))
        return output_path

    for page_idx, text in enumerate(pages_text):
        name = f"Page {page_idx + 1}" if len(pages_text) > 1 else "Sheet1"
        ws = wb.create_sheet(name)

        lines = text.strip().split("\n")
        for row_idx, line in enumerate(lines):
            # Try to detect tab-separated or multi-space-separated columns
            if "\t" in line:
                cols = line.split("\t")
            else:
                # Split by 2+ spaces (common in formatted text tables)
                import re
                cols = re.split(r"  +", line.strip())

            for col_idx, val in enumerate(cols):
                ws.cell(row=row_idx + 1, column=col_idx + 1, value=val.strip())

        # Auto-adjust column widths
        for col_idx in range(1, ws.max_column + 1):
            max_length = 0
            for row_idx in range(1, ws.max_row + 1):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val:
                    length = sum(2 if ord(c) > 127 else 1 for c in str(val))
                    max_length = max(max_length, min(length, 50))
            ws.column_dimensions[get_column_letter(col_idx)].width = max(max_length + 2, 8)

    wb.save(str(output_path))
    return output_path
