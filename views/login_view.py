import customtkinter as ctk
import psycopg2

from database.config import BASE_DIR
from database.connection import database
from views.components import (
    ACCENT,
    BG,
    MUTED,
    SURFACE,
    TEXT,
    LabeledEntry,
    show_error,
    show_info,
)


class LoginView(ctk.CTkFrame):
    def __init__(self, master, auth_controller, on_login):
        super().__init__(master, fg_color=BG)
        self.auth_controller = auth_controller
        self.on_login = on_login
        self.status_var = ctk.StringVar(value="")
        self.username_field = None
        self.password_field = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        panel = ctk.CTkFrame(
            self,
            width=430,
            fg_color=SURFACE,
            border_width=1,
            border_color="#273449",
            corner_radius=10,
        )
        panel.grid(row=0, column=0, sticky="", padx=24, pady=24)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel,
            text="Restaurant Admin Terminal",
            text_color=TEXT,
            font=("Segoe UI", 26, "bold"),
        ).grid(row=0, column=0, sticky="ew", padx=32, pady=(34, 4))
        ctk.CTkLabel(
            panel,
            text="Secure staff sign in",
            text_color=MUTED,
            font=("Segoe UI", 13),
        ).grid(row=1, column=0, sticky="ew", padx=32, pady=(0, 28))

        self.username_field = LabeledEntry(
            panel,
            "Username",
            "Enter username",
            height=42,
        )
        self.username_field.grid(row=2, column=0, sticky="ew", padx=32, pady=(0, 12))
        self.password_field = LabeledEntry(
            panel,
            "Password",
            "Enter password",
            show="*",
            height=42,
        )
        self.password_field.grid(row=3, column=0, sticky="ew", padx=32, pady=(0, 8))
        self.password_field.bind("<Return>", lambda _event: self._login())

        ctk.CTkLabel(
            panel,
            textvariable=self.status_var,
            text_color="#fca5a5",
        ).grid(row=4, column=0, sticky="ew", padx=32, pady=(2, 8))

        ctk.CTkButton(
            panel,
            text="Sign In",
            command=self._login,
            height=42,
            fg_color=ACCENT,
            hover_color="#ea580c",
            font=("Segoe UI", 14, "bold"),
        ).grid(row=5, column=0, sticky="ew", padx=32, pady=(0, 30))

        self.username_field.focus_set()

    def _login(self) -> None:
        self.status_var.set("")
        try:
            user = self.auth_controller.login(
                self.username_field.get(),
                self.password_field.get(),
            )
        except psycopg2.errors.UndefinedTable:
            self.status_var.set("Database tables are missing. Please contact the administrator.")
        except Exception as exc:
            self.status_var.set(str(exc))
            return
        self.on_login(user)
