from datetime import date, datetime
from decimal import Decimal
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from utils.helpers import money


BG = "#0f172a"
SURFACE = "#111827"
SURFACE_2 = "#1f2937"
BORDER = "#273449"
TEXT = "#e5e7eb"
MUTED = "#94a3b8"
ACCENT = "#f97316"
GREEN = "#22c55e"
RED = "#ef4444"
BLUE = "#38bdf8"
YELLOW = "#facc15"


def configure_tree_style() -> None:
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(
        "Restaurant.Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=TEXT,
        borderwidth=0,
        rowheight=30,
        font=("Segoe UI", 10),
    )
    style.configure(
        "Restaurant.Treeview.Heading",
        background=SURFACE_2,
        foreground=TEXT,
        borderwidth=0,
        font=("Segoe UI", 10, "bold"),
    )
    style.map(
        "Restaurant.Treeview",
        background=[("selected", "#334155")],
        foreground=[("selected", "#ffffff")],
    )


def show_error(title: str, message: str) -> None:
    messagebox.showerror(title, message)


def show_info(title: str, message: str) -> None:
    messagebox.showinfo(title, message)


def show_confirm(title: str, message: str) -> bool:
    return bool(messagebox.askyesno(title, message))


def clear_frame(frame: ctk.CTkFrame) -> None:
    for child in frame.winfo_children():
        child.destroy()


def format_value(value) -> str:
    if isinstance(value, Decimal):
        return f"{value:,.2f}"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if value is True:
        return "Yes"
    if value is False:
        return "No"
    if value is None:
        return ""
    return str(value)


class DashboardCard(ctk.CTkFrame):
    def __init__(self, master, title: str, value: str, accent: str = ACCENT):
        super().__init__(
            master,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkFrame(self, height=3, fg_color=accent, corner_radius=2).grid(
            row=0, column=0, sticky="ew", padx=14, pady=(12, 2)
        )
        ctk.CTkLabel(self, text=title, text_color=MUTED, anchor="w").grid(
            row=1, column=0, sticky="ew", padx=16, pady=(8, 0)
        )
        ctk.CTkLabel(
            self,
            text=value,
            text_color=TEXT,
            font=("Segoe UI", 24, "bold"),
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 16))


class SectionTitle(ctk.CTkLabel):
    def __init__(self, master, text: str):
        super().__init__(
            master,
            text=text,
            text_color=TEXT,
            font=("Segoe UI", 18, "bold"),
            anchor="w",
        )


class LabeledEntry(ctk.CTkFrame):
    def __init__(
        self,
        master,
        label: str,
        placeholder: str,
        show: str | None = None,
        width: int | None = None,
        height: int | None = None,
    ):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=label,
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))
        entry_options = {"placeholder_text": placeholder}
        if show is not None:
            entry_options["show"] = show
        if width is not None:
            entry_options["width"] = width
        if height is not None:
            entry_options["height"] = height
        self.entry = ctk.CTkEntry(self, **entry_options)
        self.entry.grid(row=1, column=0, sticky="ew")

    def get(self) -> str:
        return self.entry.get().strip()

    def set(self, value) -> None:
        self.entry.delete(0, "end")
        if value is not None and str(value) != "":
            self.entry.insert(0, str(value))

    def clear(self) -> None:
        self.entry.delete(0, "end")

    def bind(self, sequence: str, command) -> None:
        self.entry.bind(sequence, command)

    def focus_set(self) -> None:
        self.entry.focus_set()


class ModernTable(ctk.CTkFrame):
    def __init__(self, master, columns: list[tuple], height: int = 10):
        super().__init__(
            master,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        configure_tree_style()
        self.columns = columns
        self.rows: list[dict] = []
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        keys = [column[0] for column in columns]
        self.tree = ttk.Treeview(
            self,
            columns=keys,
            show="headings",
            height=height,
            style="Restaurant.Treeview",
        )
        for column in columns:
            key = column[0]
            heading = column[1]
            width = column[2] if len(column) > 2 else 120
            anchor = column[3] if len(column) > 3 else "w"
            self.tree.heading(key, text=heading)
            self.tree.column(key, width=width, anchor=anchor, stretch=True)

        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        scrollbar.grid(row=0, column=1, sticky="ns", pady=8, padx=(0, 8))

    def set_rows(self, rows: list[dict]) -> None:
        self.rows = rows
        self.tree.delete(*self.tree.get_children())
        keys = [column[0] for column in self.columns]
        for index, row in enumerate(rows):
            values = [format_value(row.get(key)) for key in keys]
            self.tree.insert("", "end", iid=str(index), values=values)

    def selected_row(self) -> dict | None:
        selected = self.tree.focus()
        if not selected:
            return None
        try:
            return self.rows[int(selected)]
        except (ValueError, IndexError):
            return None

    def bind_select(self, callback) -> None:
        self.tree.bind("<<TreeviewSelect>>", lambda _event: callback(self.selected_row()))


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, title: str, subtitle: str = ""):
        super().__init__(master, fg_color="#0b1120", corner_radius=0)
        self._buttons: dict[str, ctk.CTkButton] = {}
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=title,
            text_color=TEXT,
            font=("Segoe UI", 18, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=18, pady=(24, 2))
        if subtitle:
            ctk.CTkLabel(
                self,
                text=subtitle,
                text_color=MUTED,
                anchor="w",
            ).grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))
        self._row = 2

    def add_button(self, text: str, command, active: bool = False):
        def wrapped_command() -> None:
            self.set_active(text)
            command()

        button = ctk.CTkButton(
            self,
            text=text,
            command=wrapped_command,
            height=38,
            corner_radius=8,
            fg_color=ACCENT if active else "transparent",
            hover_color="#ea580c" if active else "#1f2937",
            anchor="w",
            text_color="#ffffff" if active else TEXT,
        )
        button.grid(row=self._row, column=0, sticky="ew", padx=12, pady=4)
        self._buttons[text] = button
        self._row += 1
        if active:
            self.set_active(text)
        return button

    def set_active(self, text: str) -> None:
        for label, button in self._buttons.items():
            is_active = label == text
            button.configure(
                fg_color=ACCENT if is_active else "transparent",
                hover_color="#ea580c" if is_active else "#1f2937",
                text_color="#ffffff" if is_active else TEXT,
            )

    def add_spacer(self) -> None:
        ctk.CTkFrame(self, fg_color="transparent", height=16).grid(
            row=self._row, column=0, sticky="ew"
        )
        self._row += 1


class BarChart(ctk.CTkFrame):
    def __init__(self, master, rows: list[dict], label_key: str, value_key: str):
        super().__init__(
            master,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        self.grid_columnconfigure(1, weight=1)
        max_value = max([float(row.get(value_key) or 0) for row in rows] or [1])
        for index, row in enumerate(rows):
            label = format_value(row.get(label_key))
            value = float(row.get(value_key) or 0)
            ctk.CTkLabel(self, text=label, text_color=MUTED, width=90, anchor="w").grid(
                row=index, column=0, sticky="w", padx=(14, 8), pady=5
            )
            bar_container = ctk.CTkFrame(self, height=16, fg_color="#0b1120", corner_radius=5)
            bar_container.grid(row=index, column=1, sticky="ew", padx=8, pady=5)
            width_ratio = 0 if max_value == 0 else max(value / max_value, 0.03)
            bar_container.grid_columnconfigure(0, weight=int(width_ratio * 100))
            bar_container.grid_columnconfigure(1, weight=max(1, 100 - int(width_ratio * 100)))
            ctk.CTkFrame(bar_container, fg_color=ACCENT, corner_radius=5).grid(
                row=0, column=0, sticky="nsew"
            )
            ctk.CTkLabel(
                self,
                text=money(value),
                text_color=TEXT,
                width=80,
                anchor="e",
            ).grid(row=index, column=2, sticky="e", padx=(8, 14), pady=5)
