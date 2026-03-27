"""Main conversion UI - file upload, progress, preview, download."""

import os
import shutil
import threading
from pathlib import Path
from tkinter import filedialog
from datetime import datetime

import customtkinter as ctk

from config import UPLOAD_DIR, OUTPUT_DIR
import database as db
from services.converter import convert_file
from services.file_detector import get_type_description


class ConvertFrame(ctk.CTkFrame):
    """Main conversion page."""

    def __init__(self, master, user: dict):
        super().__init__(master)
        self.user = user
        self._converting = False
        self._result = None
        self._build_ui()

    def _build_ui(self):
        # Top section - file selection
        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=20, pady=(20, 10))

        ctk.CTkLabel(
            top,
            text="PDF 파일을 Excel로 변환",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(15, 5))

        ctk.CTkLabel(
            top,
            text="PDF, 이미지, Word, Excel 파일 (확장자가 .pdf인 파일 포함) 모두 지원",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        ).pack(anchor="w", padx=15, pady=(0, 10))

        # File selection area
        file_frame = ctk.CTkFrame(top, fg_color=("gray92", "gray17"))
        file_frame.pack(fill="x", padx=15, pady=(0, 15))

        self.file_label = ctk.CTkLabel(
            file_frame,
            text="선택된 파일 없음",
            font=ctk.CTkFont(size=13),
        )
        self.file_label.pack(side="left", padx=15, pady=12, expand=True, fill="x")

        self.browse_btn = ctk.CTkButton(
            file_frame,
            text="파일 선택",
            width=120,
            height=36,
            command=self._browse_file,
        )
        self.browse_btn.pack(side="right", padx=10, pady=8)

        self.selected_file: str | None = None

        # Convert button
        self.convert_btn = ctk.CTkButton(
            top,
            text="변환 시작",
            height=45,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._start_conversion,
            state="disabled",
        )
        self.convert_btn.pack(fill="x", padx=15, pady=(0, 15))

        # Progress section
        progress_frame = ctk.CTkFrame(self)
        progress_frame.pack(fill="x", padx=20, pady=(0, 10))

        ctk.CTkLabel(
            progress_frame, text="변환 진행", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=15, pady=(10, 5))

        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.pack(fill="x", padx=15, pady=(0, 5))
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(
            progress_frame,
            text="대기 중",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self.status_label.pack(anchor="w", padx=15, pady=(0, 10))

        # Result section
        result_frame = ctk.CTkFrame(self)
        result_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(
            result_frame, text="변환 결과", font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=15, pady=(10, 5))

        # Result info
        self.result_text = ctk.CTkTextbox(result_frame, height=150, state="disabled")
        self.result_text.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        # Action buttons
        btn_frame = ctk.CTkFrame(result_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=15, pady=(0, 15))

        self.download_btn = ctk.CTkButton(
            btn_frame,
            text="Excel 파일 열기",
            width=160,
            height=40,
            state="disabled",
            command=self._open_output,
        )
        self.download_btn.pack(side="left", padx=(0, 10))

        self.folder_btn = ctk.CTkButton(
            btn_frame,
            text="저장 폴더 열기",
            width=160,
            height=40,
            fg_color="gray",
            state="disabled",
            command=self._open_folder,
        )
        self.folder_btn.pack(side="left")

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="변환할 파일 선택",
            filetypes=[
                ("모든 지원 파일", "*.pdf *.png *.jpg *.jpeg *.tiff *.bmp *.docx *.xlsx *.xls"),
                ("PDF 파일", "*.pdf"),
                ("이미지 파일", "*.png *.jpg *.jpeg *.tiff *.bmp"),
                ("Word 파일", "*.docx"),
                ("Excel 파일", "*.xlsx *.xls"),
                ("모든 파일", "*.*"),
            ],
        )
        if path:
            self.selected_file = path
            name = os.path.basename(path)
            self.file_label.configure(text=name)
            self.convert_btn.configure(state="normal")
            self._reset_result()

    def _reset_result(self):
        self.progress_bar.set(0)
        self.status_label.configure(text="대기 중", text_color="gray")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.configure(state="disabled")
        self.download_btn.configure(state="disabled")
        self.folder_btn.configure(state="disabled")
        self._result = None

    def _start_conversion(self):
        if self._converting or not self.selected_file:
            return

        self._converting = True
        self.convert_btn.configure(state="disabled", text="변환 중...")
        self.browse_btn.configure(state="disabled")
        self._reset_result()

        # Copy file to uploads
        src = Path(self.selected_file)
        dest = UPLOAD_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{src.name}"
        shutil.copy2(str(src), str(dest))

        # Run conversion in background thread
        thread = threading.Thread(target=self._run_conversion, args=(dest,), daemon=True)
        thread.start()

    def _run_conversion(self, input_path: Path):
        def progress_callback(msg, pct):
            self.after(0, self._update_progress, msg, pct)

        result = convert_file(input_path, progress_callback)

        # Log to database
        db.log_conversion(
            user_id=self.user["id"],
            original_filename=input_path.name,
            detected_type=result.detected_type,
            status="success" if result.success else "error",
            output_filename=result.output_path.name if result.output_path else None,
            pages_count=result.pages_count,
            tables_count=result.tables_count,
            error_message=result.error_message or None,
        )

        self.after(0, self._conversion_done, result)

    def _update_progress(self, msg: str, pct: float):
        self.progress_bar.set(pct)
        self.status_label.configure(text=msg, text_color=("gray30", "gray70"))

    def _conversion_done(self, result):
        self._converting = False
        self._result = result
        self.convert_btn.configure(state="normal", text="변환 시작")
        self.browse_btn.configure(state="normal")

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")

        if result.success:
            self.status_label.configure(text="변환 완료!", text_color="green")
            self.progress_bar.set(1.0)
            info = (
                f"상태: 성공\n"
                f"감지된 파일 유형: {get_type_description(result.detected_type)}\n"
                f"변환 방법: {result.method_used}\n"
                f"페이지 수: {result.pages_count}\n"
                f"추출된 표 수: {result.tables_count}\n"
                f"출력 파일: {result.output_path.name}\n"
                f"저장 경로: {result.output_path}"
            )
            self.result_text.insert("1.0", info)
            self.download_btn.configure(state="normal")
            self.folder_btn.configure(state="normal")
        else:
            self.status_label.configure(text="변환 실패", text_color="red")
            info = (
                f"상태: 실패\n"
                f"감지된 파일 유형: {get_type_description(result.detected_type)}\n"
                f"오류: {result.error_message}"
            )
            self.result_text.insert("1.0", info)

        self.result_text.configure(state="disabled")

    def _open_output(self):
        if self._result and self._result.output_path:
            path = self._result.output_path
            if path.exists():
                os.startfile(str(path))
            else:
                # Fallback: open the output folder instead
                os.startfile(str(OUTPUT_DIR))

    def _open_folder(self):
        os.startfile(str(OUTPUT_DIR))
