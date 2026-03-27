"""Conversion history UI."""

import os
from pathlib import Path

import customtkinter as ctk

from config import OUTPUT_DIR
import database as db


class HistoryFrame(ctk.CTkFrame):
    """User's conversion history."""

    def __init__(self, master, user: dict):
        super().__init__(master)
        self.user = user
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        ctk.CTkLabel(
            header,
            text="변환 이력",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            header, text="새로고침", width=100, command=self.refresh
        ).pack(side="right")

        # Scrollable list
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def refresh(self):
        # Clear existing
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        logs = db.get_user_logs(self.user["id"])

        if not logs:
            ctk.CTkLabel(
                self.scroll_frame,
                text="변환 이력이 없습니다",
                text_color="gray",
                font=ctk.CTkFont(size=14),
            ).pack(pady=40)
            return

        # Column headers
        header_frame = ctk.CTkFrame(self.scroll_frame, fg_color=("gray85", "gray25"))
        header_frame.pack(fill="x", pady=(0, 5))
        header_frame.columnconfigure((0, 1, 2, 3, 4), weight=1)

        for i, text in enumerate(["파일명", "파일유형", "상태", "표 수", "일시"]):
            ctk.CTkLabel(
                header_frame,
                text=text,
                font=ctk.CTkFont(size=12, weight="bold"),
            ).grid(row=0, column=i, padx=8, pady=6, sticky="w")

        for log in logs:
            row_frame = ctk.CTkFrame(self.scroll_frame, fg_color=("gray95", "gray20"))
            row_frame.pack(fill="x", pady=1)
            row_frame.columnconfigure((0, 1, 2, 3, 4), weight=1)

            # Filename
            ctk.CTkLabel(
                row_frame, text=log["original_filename"][:30], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=0, padx=8, pady=5, sticky="w")

            # Type
            ctk.CTkLabel(
                row_frame, text=log["detected_type"], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=1, padx=8, pady=5, sticky="w")

            # Status
            status = log["status"]
            color = "green" if status == "success" else "red"
            status_text = "성공" if status == "success" else "실패"
            ctk.CTkLabel(
                row_frame,
                text=status_text,
                font=ctk.CTkFont(size=11),
                text_color=color,
            ).grid(row=0, column=2, padx=8, pady=5, sticky="w")

            # Tables count
            ctk.CTkLabel(
                row_frame,
                text=str(log["tables_count"]),
                font=ctk.CTkFont(size=11),
            ).grid(row=0, column=3, padx=8, pady=5, sticky="w")

            # Date
            ctk.CTkLabel(
                row_frame, text=log["created_at"][:16], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=4, padx=8, pady=5, sticky="w")

            # Open button if success
            if status == "success" and log.get("output_filename"):
                output_path = OUTPUT_DIR / log["output_filename"]
                if output_path.exists():
                    ctk.CTkButton(
                        row_frame,
                        text="열기",
                        width=50,
                        height=26,
                        font=ctk.CTkFont(size=11),
                        command=lambda p=str(output_path): os.startfile(p),
                    ).grid(row=0, column=5, padx=5, pady=3)
