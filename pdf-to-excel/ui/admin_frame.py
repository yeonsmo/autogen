"""Admin panel UI - user management, logs, stats."""

import customtkinter as ctk

import database as db


class AdminFrame(ctk.CTkFrame):
    """Admin panel with user management, logs, and stats."""

    def __init__(self, master, user: dict):
        super().__init__(master)
        self.user = user
        self._build_ui()

    def _build_ui(self):
        # Header
        ctk.CTkLabel(
            self,
            text="관리자 패널",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(20, 10))

        # Tab view
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # --- Stats Tab ---
        stats_tab = self.tabview.add("통계")
        self._build_stats(stats_tab)

        # --- Users Tab ---
        users_tab = self.tabview.add("사용자 관리")
        self._build_users(users_tab)

        # --- Logs Tab ---
        logs_tab = self.tabview.add("변환 로그")
        self._build_logs(logs_tab)

    def _build_stats(self, parent):
        self.stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self.stats_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self._refresh_stats()

    def _refresh_stats(self):
        for w in self.stats_frame.winfo_children():
            w.destroy()

        stats = db.get_stats()

        cards_frame = ctk.CTkFrame(self.stats_frame, fg_color="transparent")
        cards_frame.pack(fill="x", pady=10)
        cards_frame.columnconfigure((0, 1, 2, 3), weight=1)

        card_data = [
            ("전체 사용자", str(stats["total_users"]), "#3B82F6"),
            ("전체 변환", str(stats["total_conversions"]), "#8B5CF6"),
            ("성공", str(stats["successful"]), "#10B981"),
            ("실패", str(stats["failed"]), "#EF4444"),
        ]

        for i, (label, value, color) in enumerate(card_data):
            card = ctk.CTkFrame(cards_frame)
            card.grid(row=0, column=i, padx=8, pady=5, sticky="nsew")

            ctk.CTkLabel(
                card, text=value, font=ctk.CTkFont(size=36, weight="bold"),
                text_color=color,
            ).pack(pady=(20, 5))
            ctk.CTkLabel(
                card, text=label, font=ctk.CTkFont(size=13), text_color="gray"
            ).pack(pady=(0, 15))

        # Success rate
        total = stats["total_conversions"]
        if total > 0:
            rate = (stats["successful"] / total) * 100
            ctk.CTkLabel(
                self.stats_frame,
                text=f"변환 성공률: {rate:.1f}%",
                font=ctk.CTkFont(size=16, weight="bold"),
            ).pack(pady=20)

        ctk.CTkButton(
            self.stats_frame, text="새로고침", width=120, command=self._refresh_stats
        ).pack()

    def _build_users(self, parent):
        # Toolbar
        toolbar = ctk.CTkFrame(parent, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkButton(
            toolbar, text="새로고침", width=100, command=self._refresh_users
        ).pack(side="right")

        # Add user section
        add_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        add_frame.pack(side="left")

        self.new_user_entry = ctk.CTkEntry(
            add_frame, placeholder_text="새 사용자명", width=150
        )
        self.new_user_entry.pack(side="left", padx=(0, 5))

        self.new_pass_entry = ctk.CTkEntry(
            add_frame, placeholder_text="비밀번호", width=150, show="*"
        )
        self.new_pass_entry.pack(side="left", padx=(0, 5))

        self.new_role_menu = ctk.CTkOptionMenu(
            add_frame, values=["user", "admin"], width=100
        )
        self.new_role_menu.pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            add_frame, text="추가", width=70, command=self._add_user
        ).pack(side="left")

        self.users_msg = ctk.CTkLabel(parent, text="", font=ctk.CTkFont(size=11))
        self.users_msg.pack(anchor="w", padx=10)

        # User list
        self.users_scroll = ctk.CTkScrollableFrame(parent)
        self.users_scroll.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        self._refresh_users()

    def _refresh_users(self):
        for w in self.users_scroll.winfo_children():
            w.destroy()

        users = db.get_all_users()

        # Header
        header = ctk.CTkFrame(self.users_scroll, fg_color=("gray85", "gray25"))
        header.pack(fill="x", pady=(0, 5))
        header.columnconfigure((0, 1, 2, 3, 4), weight=1)

        for i, text in enumerate(["ID", "사용자명", "역할", "생성일", "상태"]):
            ctk.CTkLabel(
                header, text=text, font=ctk.CTkFont(size=12, weight="bold")
            ).grid(row=0, column=i, padx=8, pady=6, sticky="w")

        for u in users:
            row = ctk.CTkFrame(self.users_scroll, fg_color=("gray95", "gray20"))
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4), weight=1)

            ctk.CTkLabel(row, text=str(u["id"]), font=ctk.CTkFont(size=11)).grid(
                row=0, column=0, padx=8, pady=4, sticky="w"
            )
            ctk.CTkLabel(row, text=u["username"], font=ctk.CTkFont(size=11)).grid(
                row=0, column=1, padx=8, pady=4, sticky="w"
            )

            role_color = "#3B82F6" if u["role"] == "admin" else "gray"
            ctk.CTkLabel(
                row, text=u["role"], font=ctk.CTkFont(size=11), text_color=role_color
            ).grid(row=0, column=2, padx=8, pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=u["created_at"][:10], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=3, padx=8, pady=4, sticky="w")

            active_text = "활성" if u["is_active"] else "비활성"
            active_color = "green" if u["is_active"] else "red"
            ctk.CTkLabel(
                row, text=active_text, font=ctk.CTkFont(size=11), text_color=active_color
            ).grid(row=0, column=4, padx=8, pady=4, sticky="w")

            # Action buttons (don't allow editing self)
            if u["id"] != self.user["id"]:
                btn_frame = ctk.CTkFrame(row, fg_color="transparent")
                btn_frame.grid(row=0, column=5, padx=5, pady=2)

                toggle_text = "비활성화" if u["is_active"] else "활성화"
                ctk.CTkButton(
                    btn_frame,
                    text=toggle_text,
                    width=65,
                    height=24,
                    font=ctk.CTkFont(size=10),
                    command=lambda uid=u["id"]: self._toggle_user(uid),
                ).pack(side="left", padx=2)

                new_role = "admin" if u["role"] == "user" else "user"
                ctk.CTkButton(
                    btn_frame,
                    text=f"→{new_role}",
                    width=65,
                    height=24,
                    font=ctk.CTkFont(size=10),
                    fg_color="gray",
                    command=lambda uid=u["id"], r=new_role: self._change_role(uid, r),
                ).pack(side="left", padx=2)

    def _add_user(self):
        username = self.new_user_entry.get().strip()
        password = self.new_pass_entry.get().strip()
        role = self.new_role_menu.get()

        if not username or not password:
            self.users_msg.configure(text="사용자명과 비밀번호를 입력해주세요", text_color="red")
            return

        success, msg = db.create_user(username, password, role)
        color = "green" if success else "red"
        self.users_msg.configure(text=msg, text_color=color)

        if success:
            self.new_user_entry.delete(0, "end")
            self.new_pass_entry.delete(0, "end")
            self._refresh_users()

    def _toggle_user(self, user_id: int):
        db.toggle_user_active(user_id)
        self._refresh_users()

    def _change_role(self, user_id: int, new_role: str):
        db.update_user_role(user_id, new_role)
        self._refresh_users()

    def _build_logs(self, parent):
        toolbar = ctk.CTkFrame(parent, fg_color="transparent")
        toolbar.pack(fill="x", padx=10, pady=(10, 5))

        ctk.CTkButton(
            toolbar, text="새로고침", width=100, command=self._refresh_logs
        ).pack(side="right")

        self.logs_scroll = ctk.CTkScrollableFrame(parent)
        self.logs_scroll.pack(fill="both", expand=True, padx=10, pady=(5, 10))

        self._refresh_logs()

    def _refresh_logs(self):
        for w in self.logs_scroll.winfo_children():
            w.destroy()

        logs = db.get_all_logs()

        if not logs:
            ctk.CTkLabel(
                self.logs_scroll, text="변환 로그가 없습니다", text_color="gray"
            ).pack(pady=40)
            return

        # Header
        header = ctk.CTkFrame(self.logs_scroll, fg_color=("gray85", "gray25"))
        header.pack(fill="x", pady=(0, 5))
        header.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

        for i, text in enumerate(["사용자", "파일명", "유형", "상태", "표 수", "일시"]):
            ctk.CTkLabel(
                header, text=text, font=ctk.CTkFont(size=12, weight="bold")
            ).grid(row=0, column=i, padx=6, pady=6, sticky="w")

        for log in logs:
            row = ctk.CTkFrame(self.logs_scroll, fg_color=("gray95", "gray20"))
            row.pack(fill="x", pady=1)
            row.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

            ctk.CTkLabel(
                row, text=log.get("username", "?"), font=ctk.CTkFont(size=11)
            ).grid(row=0, column=0, padx=6, pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=log["original_filename"][:25], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=1, padx=6, pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=log["detected_type"], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=2, padx=6, pady=4, sticky="w")

            status = log["status"]
            color = "green" if status == "success" else "red"
            status_text = "성공" if status == "success" else "실패"
            ctk.CTkLabel(
                row, text=status_text, font=ctk.CTkFont(size=11), text_color=color
            ).grid(row=0, column=3, padx=6, pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=str(log["tables_count"]), font=ctk.CTkFont(size=11)
            ).grid(row=0, column=4, padx=6, pady=4, sticky="w")

            ctk.CTkLabel(
                row, text=log["created_at"][:16], font=ctk.CTkFont(size=11)
            ).grid(row=0, column=5, padx=6, pady=4, sticky="w")
