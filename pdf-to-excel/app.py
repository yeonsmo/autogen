"""
PDF-to-Excel Converter - Desktop Application
Windows에서 PowerShell로 실행: .\run.ps1
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import customtkinter as ctk

from config import APP_NAME, APP_VERSION
import database as db
from ui.login_frame import LoginFrame
from ui.convert_frame import ConvertFrame
from ui.history_frame import HistoryFrame
from ui.admin_frame import AdminFrame


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Initialize database
        db.init_db()

        # Window setup
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("1000x720")
        self.minsize(800, 600)

        # Center window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (1000 // 2)
        y = (self.winfo_screenheight() // 2) - (720 // 2)
        self.geometry(f"+{x}+{y}")

        # Theme
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("blue")

        # Current user state
        self.current_user: dict | None = None

        # Show login
        self._show_login()

    def _show_login(self):
        self._clear_frames()
        self.current_user = None
        self.title(f"{APP_NAME} v{APP_VERSION} - 로그인")

        self.login_frame = LoginFrame(self, on_login_success=self._on_login)
        self.login_frame.pack(fill="both", expand=True)

    def _on_login(self, user: dict):
        self.current_user = user
        self._show_main()

    def _show_main(self):
        self._clear_frames()
        user = self.current_user
        role_text = "관리자" if user["role"] == "admin" else "사용자"
        self.title(
            f"{APP_NAME} v{APP_VERSION} - {user['username']} ({role_text})"
        )

        # Top navigation bar
        self.navbar = ctk.CTkFrame(self, height=50)
        self.navbar.pack(fill="x")
        self.navbar.pack_propagate(False)

        # Logo/title
        ctk.CTkLabel(
            self.navbar,
            text=f"PDF-to-Excel",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left", padx=15)

        # Nav buttons
        self.nav_buttons = {}

        btn_convert = ctk.CTkButton(
            self.navbar,
            text="변환",
            width=80,
            height=32,
            command=lambda: self._switch_tab("convert"),
        )
        btn_convert.pack(side="left", padx=5)
        self.nav_buttons["convert"] = btn_convert

        btn_history = ctk.CTkButton(
            self.navbar,
            text="이력",
            width=80,
            height=32,
            fg_color="gray",
            command=lambda: self._switch_tab("history"),
        )
        btn_history.pack(side="left", padx=5)
        self.nav_buttons["history"] = btn_history

        if user["role"] == "admin":
            btn_admin = ctk.CTkButton(
                self.navbar,
                text="관리자",
                width=80,
                height=32,
                fg_color="gray",
                command=lambda: self._switch_tab("admin"),
            )
            btn_admin.pack(side="left", padx=5)
            self.nav_buttons["admin"] = btn_admin

        # Right side - user info + logout
        right_frame = ctk.CTkFrame(self.navbar, fg_color="transparent")
        right_frame.pack(side="right", padx=10)

        ctk.CTkLabel(
            right_frame,
            text=f"{user['username']} ({role_text})",
            font=ctk.CTkFont(size=12),
        ).pack(side="left", padx=(0, 10))

        # Theme toggle
        self.theme_btn = ctk.CTkButton(
            right_frame,
            text="테마",
            width=50,
            height=28,
            fg_color="gray",
            command=self._toggle_theme,
        )
        self.theme_btn.pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            right_frame,
            text="로그아웃",
            width=80,
            height=28,
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._show_login,
        ).pack(side="left")

        # Content area
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True)

        # Create tab frames
        self.tabs = {}
        self.tabs["convert"] = ConvertFrame(self.content_frame, user)
        self.tabs["history"] = HistoryFrame(self.content_frame, user)
        if user["role"] == "admin":
            self.tabs["admin"] = AdminFrame(self.content_frame, user)

        self.current_tab = None
        self._switch_tab("convert")

    def _switch_tab(self, tab_name: str):
        if self.current_tab == tab_name:
            return

        # Hide current
        if self.current_tab and self.current_tab in self.tabs:
            self.tabs[self.current_tab].pack_forget()

        # Show new
        self.tabs[tab_name].pack(fill="both", expand=True)
        self.current_tab = tab_name

        # Update nav button colors
        for name, btn in self.nav_buttons.items():
            if name == tab_name:
                btn.configure(fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])
            else:
                btn.configure(fg_color="gray")

        # Refresh history when switching to it
        if tab_name == "history":
            self.tabs["history"].refresh()

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        new_mode = "Light" if current == "Dark" else "Dark"
        ctk.set_appearance_mode(new_mode)

    def _clear_frames(self):
        for widget in self.winfo_children():
            widget.destroy()


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
