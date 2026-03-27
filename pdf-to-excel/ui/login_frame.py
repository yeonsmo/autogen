"""Login and registration UI."""

import customtkinter as ctk
from typing import Callable

import database as db


class LoginFrame(ctk.CTkFrame):
    """Login/Register frame."""

    def __init__(self, master, on_login_success: Callable[[dict], None]):
        super().__init__(master)
        self.on_login_success = on_login_success
        self._build_ui()

    def _build_ui(self):
        # Center container
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.place(relx=0.5, rely=0.5, anchor="center")

        # Title
        ctk.CTkLabel(
            container,
            text="PDF-to-Excel Converter",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(pady=(0, 5))

        ctk.CTkLabel(
            container,
            text="PDF 파일을 Excel로 변환합니다",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack(pady=(0, 30))

        # Tabview for Login/Register
        self.tabview = ctk.CTkTabview(container, width=380, height=320)
        self.tabview.pack()

        # --- Login Tab ---
        login_tab = self.tabview.add("로그인")

        ctk.CTkLabel(login_tab, text="사용자명", anchor="w").pack(
            fill="x", padx=20, pady=(15, 0)
        )
        self.login_username = ctk.CTkEntry(
            login_tab, placeholder_text="사용자명 입력", height=38
        )
        self.login_username.pack(fill="x", padx=20, pady=(5, 0))

        ctk.CTkLabel(login_tab, text="비밀번호", anchor="w").pack(
            fill="x", padx=20, pady=(10, 0)
        )
        self.login_password = ctk.CTkEntry(
            login_tab, placeholder_text="비밀번호 입력", show="*", height=38
        )
        self.login_password.pack(fill="x", padx=20, pady=(5, 0))

        self.login_btn = ctk.CTkButton(
            login_tab, text="로그인", height=40, command=self._do_login
        )
        self.login_btn.pack(fill="x", padx=20, pady=(20, 0))

        self.login_msg = ctk.CTkLabel(login_tab, text="", text_color="red")
        self.login_msg.pack(pady=(10, 0))

        # Bind Enter key
        self.login_password.bind("<Return>", lambda e: self._do_login())

        # --- Register Tab ---
        reg_tab = self.tabview.add("회원가입")

        ctk.CTkLabel(reg_tab, text="사용자명", anchor="w").pack(
            fill="x", padx=20, pady=(15, 0)
        )
        self.reg_username = ctk.CTkEntry(
            reg_tab, placeholder_text="사용자명 입력", height=38
        )
        self.reg_username.pack(fill="x", padx=20, pady=(5, 0))

        ctk.CTkLabel(reg_tab, text="비밀번호", anchor="w").pack(
            fill="x", padx=20, pady=(10, 0)
        )
        self.reg_password = ctk.CTkEntry(
            reg_tab, placeholder_text="비밀번호 입력", show="*", height=38
        )
        self.reg_password.pack(fill="x", padx=20, pady=(5, 0))

        ctk.CTkLabel(reg_tab, text="비밀번호 확인", anchor="w").pack(
            fill="x", padx=20, pady=(10, 0)
        )
        self.reg_password2 = ctk.CTkEntry(
            reg_tab, placeholder_text="비밀번호 다시 입력", show="*", height=38
        )
        self.reg_password2.pack(fill="x", padx=20, pady=(5, 0))

        self.reg_btn = ctk.CTkButton(
            reg_tab, text="회원가입", height=40, command=self._do_register
        )
        self.reg_btn.pack(fill="x", padx=20, pady=(15, 0))

        self.reg_msg = ctk.CTkLabel(reg_tab, text="", text_color="red")
        self.reg_msg.pack(pady=(5, 0))

        self.reg_password2.bind("<Return>", lambda e: self._do_register())

        # Info
        ctk.CTkLabel(
            container,
            text="기본 관리자: admin / admin1234",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(pady=(15, 0))

    def _do_login(self):
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()

        if not username or not password:
            self.login_msg.configure(text="사용자명과 비밀번호를 입력해주세요", text_color="red")
            return

        user = db.verify_user(username, password)
        if user:
            self.on_login_success(user)
        else:
            self.login_msg.configure(text="사용자명 또는 비밀번호가 올바르지 않습니다", text_color="red")

    def _do_register(self):
        username = self.reg_username.get().strip()
        password = self.reg_password.get().strip()
        password2 = self.reg_password2.get().strip()

        if not username or not password:
            self.reg_msg.configure(text="모든 필드를 입력해주세요", text_color="red")
            return

        if len(password) < 4:
            self.reg_msg.configure(text="비밀번호는 4자 이상이어야 합니다", text_color="red")
            return

        if password != password2:
            self.reg_msg.configure(text="비밀번호가 일치하지 않습니다", text_color="red")
            return

        success, msg = db.create_user(username, password)
        if success:
            self.reg_msg.configure(text="회원가입 성공! 로그인해주세요.", text_color="green")
            self.tabview.set("로그인")
            self.login_username.delete(0, "end")
            self.login_username.insert(0, username)
            self.login_password.focus()
        else:
            self.reg_msg.configure(text=msg, text_color="red")
