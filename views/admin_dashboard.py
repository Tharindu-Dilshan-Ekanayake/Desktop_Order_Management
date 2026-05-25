from tkinter import filedialog

import customtkinter as ctk

from controllers.dashboard_controller import DashboardController
from controllers.inventory_controller import InventoryController
from controllers.menu_controller import MenuController
from controllers.order_controller import OrderController
from controllers.report_controller import ReportController
from controllers.settings_controller import SettingsController
from utils.helpers import money
from views.components import (
    ACCENT,
    BG,
    BLUE,
    GREEN,
    MUTED,
    RED,
    SURFACE,
    TEXT,
    BarChart,
    DashboardCard,
    LabeledEntry,
    ModernTable,
    SectionTitle,
    Sidebar,
    clear_frame,
    show_confirm,
    show_error,
    show_info,
)
from views.inventory_view import InventoryView
from views.menu_view import MenuView
from views.order_view import OrderView
from views.reports_view import ReportsView


class AdminDashboard(ctk.CTkFrame):
    def __init__(self, master, auth_controller, on_logout):
        super().__init__(master, fg_color=BG)
        self.auth = auth_controller
        self.on_logout = on_logout
        self.dashboard_controller = DashboardController()
        self.order_controller = OrderController(auth_controller)
        self.menu_controller = MenuController(auth_controller)
        self.inventory_controller = InventoryController(auth_controller)
        self.report_controller = ReportController(auth_controller)
        self.settings_controller = SettingsController(auth_controller)
        self.selected_user_id: int | None = None
        self._build_shell()
        self.show_overview()

    def _build_shell(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        user = self.auth.current_user() or {}
        self.sidebar = Sidebar(self, "Admin Terminal", user.get("username", "admin"))
        sidebar = self.sidebar
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.configure(width=225)
        sidebar.add_button("Dashboard", self.show_overview, active=True)
        sidebar.add_button("Orders", self.show_orders)
        sidebar.add_button("Menu", self.show_menu)
        sidebar.add_button("Inventory", self.show_inventory)
        sidebar.add_button("Reports", self.show_reports)
        sidebar.add_button("Staff Accounts", self.show_users)
        sidebar.add_button("Activity Logs", self.show_activity)
        sidebar.add_button("Backup / Restore", self.show_backup)
        sidebar.add_button("System Settings", self.show_settings)
        sidebar.add_spacer()
        sidebar.add_button("Logout", self._logout)

        self.content = ctk.CTkFrame(self, fg_color=BG)
        self.content.grid(row=0, column=1, sticky="nsew", padx=22, pady=22)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

    def _set_view(self, title: str | None = None):
        clear_frame(self.content)
        frame = ctk.CTkFrame(self.content, fg_color="transparent")
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        if title:
            SectionTitle(frame, title).grid(row=0, column=0, sticky="ew", pady=(0, 12))
        return frame

    def _logout(self) -> None:
        self.auth.logout()
        self.on_logout()

    def show_overview(self) -> None:
        frame = self._set_view()
        scroll = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)

        SectionTitle(scroll, "Admin Dashboard").grid(row=0, column=0, sticky="ew", pady=(0, 12))
        summary = self.dashboard_controller.summary()
        cards = ctk.CTkFrame(scroll, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1)
        card_data = [
            ("Today Revenue", money(summary["total_revenue"]), ACCENT),
            ("Total Orders", str(summary["total_orders"]), BLUE),
            ("Pending", str(summary["pending_orders"]), GREEN),
            ("Low Stock", str(summary["low_stock_count"]), RED),
        ]
        for index, (title, value, color) in enumerate(card_data):
            DashboardCard(cards, title, value, color).grid(
                row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0)
            )

        grid = ctk.CTkFrame(scroll, fg_color="transparent")
        grid.grid(row=2, column=0, sticky="nsew")
        grid.grid_columnconfigure((0, 1), weight=1)

        left = ctk.CTkFrame(grid, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.grid_columnconfigure(0, weight=1)
        SectionTitle(left, "Daily Sales").grid(row=0, column=0, sticky="ew", pady=(0, 8))
        BarChart(
            left,
            self.dashboard_controller.daily_sales(),
            "sale_date",
            "revenue",
        ).grid(row=1, column=0, sticky="ew", pady=(0, 14))

        SectionTitle(left, "Top Selling Foods").grid(row=2, column=0, sticky="ew", pady=(4, 8))
        top_table = ModernTable(
            left,
            [
                ("item_name", "Item", 180, "w"),
                ("total_sold", "Sold", 80, "center"),
                ("revenue", "Revenue", 100, "e"),
            ],
            height=7,
        )
        top_table.grid(row=3, column=0, sticky="ew")
        top_table.set_rows(self.dashboard_controller.top_selling())

        right = ctk.CTkFrame(grid, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)
        SectionTitle(right, "Low Stock Alerts").grid(row=0, column=0, sticky="ew", pady=(0, 8))
        low_table = ModernTable(
            right,
            [
                ("item_name", "Item", 170, "w"),
                ("quantity", "Qty", 80, "e"),
                ("unit", "Unit", 70, "center"),
                ("low_stock_threshold", "Low At", 80, "e"),
            ],
            height=7,
        )
        low_table.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        low_table.set_rows(self.dashboard_controller.low_stock_alerts())

        SectionTitle(right, "Recent Activity").grid(row=2, column=0, sticky="ew", pady=(4, 8))
        activity_table = ModernTable(
            right,
            [
                ("created_at", "Time", 140, "w"),
                ("username", "User", 90, "w"),
                ("action", "Action", 140, "w"),
                ("details", "Details", 220, "w"),
            ],
            height=7,
        )
        activity_table.grid(row=3, column=0, sticky="ew")
        activity_table.set_rows(self.dashboard_controller.recent_activities(12))

    def show_orders(self) -> None:
        frame = self._set_view()
        OrderView(
            frame,
            self.order_controller,
            allow_create=False,
            allow_cancel=True,
            allow_status_update=False,
            allow_receipt=False,
        ).grid(row=0, column=0, sticky="nsew")

    def show_menu(self) -> None:
        frame = self._set_view()
        MenuView(frame, self.menu_controller, can_manage=True).grid(row=0, column=0, sticky="nsew")

    def show_inventory(self) -> None:
        frame = self._set_view()
        InventoryView(
            frame,
            self.inventory_controller,
            menu_controller=self.menu_controller,
        ).grid(row=0, column=0, sticky="nsew")

    def show_reports(self) -> None:
        frame = self._set_view()
        ReportsView(frame, self.report_controller).grid(row=0, column=0, sticky="nsew")

    def show_users(self) -> None:
        frame = self._set_view()
        frame.grid_columnconfigure(0, weight=3)
        frame.grid_columnconfigure(1, weight=2)
        frame.grid_rowconfigure(1, weight=1)
        SectionTitle(frame, "Staff Accounts").grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        self.users_table = ModernTable(
            frame,
            [
                ("user_id", "ID", 55, "center"),
                ("username", "Username", 120, "w"),
                ("email", "Email", 190, "w"),
                ("role", "Role", 120, "center"),
                ("is_active", "Active", 80, "center"),
                ("last_login", "Last Login", 150, "w"),
            ],
            height=17,
        )
        self.users_table.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.users_table.bind_select(self._on_user_selected)

        form = ctk.CTkFrame(frame, fg_color=SURFACE, corner_radius=8)
        form.grid(row=1, column=1, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)
        self.user_name_field = None
        self.user_email_field = None
        self.user_password_field = None
        self.user_role_var = ctk.StringVar(value="staff")
        self.user_active_var = ctk.BooleanVar(value=True)
        SectionTitle(form, "Account Details").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self.user_name_field = LabeledEntry(form, "Username", "Enter username")
        self.user_name_field.grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0, 8)
        )
        self.user_email_field = LabeledEntry(form, "Email", "Enter email address")
        self.user_email_field.grid(
            row=2, column=0, sticky="ew", padx=14, pady=(0, 8)
        )
        self.user_password_field = LabeledEntry(
            form,
            "Password",
            "Enter password for new users",
            show="*",
        )
        self.user_password_field.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 8))
        ctk.CTkLabel(
            form,
            text="Role",
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 4))
        ctk.CTkOptionMenu(
            form,
            variable=self.user_role_var,
            values=["admin", "staff", "kitchen_staff"],
        ).grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 8))
        ctk.CTkCheckBox(
            form,
            text="Active",
            variable=self.user_active_var,
            text_color=MUTED,
        ).grid(row=6, column=0, sticky="w", padx=14, pady=(0, 12))

        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.grid(row=7, column=0, sticky="ew", padx=14)
        buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            buttons,
            text="Save",
            command=self.save_user,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Clear",
            command=self.clear_user_form,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Delete",
            command=self.delete_user,
            fg_color=RED,
            hover_color="#dc2626",
        ).grid(row=1, column=0, columnspan=2, sticky="ew")
        self.refresh_users()

    def refresh_users(self) -> None:
        self.users_table.set_rows(self.auth.list_users())

    def _on_user_selected(self, row: dict | None) -> None:
        if not row:
            return
        self.selected_user_id = row["user_id"]
        self.user_name_field.set(row["username"])
        self.user_email_field.set(row["email"])
        self.user_role_var.set(row["role"])
        self.user_active_var.set(bool(row["is_active"]))
        self.user_password_field.clear()

    def save_user(self) -> None:
        data = {
            "username": self.user_name_field.get(),
            "email": self.user_email_field.get(),
            "password": self.user_password_field.get(),
            "role": self.user_role_var.get(),
            "is_active": self.user_active_var.get(),
        }
        try:
            if self.selected_user_id:
                self.auth.update_user(self.selected_user_id, data)
            else:
                self.auth.create_user(data)
        except Exception as exc:
            show_error("User not saved", str(exc))
            return
        self.clear_user_form()
        self.refresh_users()

    def clear_user_form(self) -> None:
        self.selected_user_id = None
        self.user_name_field.clear()
        self.user_email_field.clear()
        self.user_password_field.clear()
        self.user_role_var.set("staff")
        self.user_active_var.set(True)

    def delete_user(self) -> None:
        if not self.selected_user_id:
            show_error("No user selected", "Select a user first.")
            return
        if not show_confirm("Delete user", "Delete this staff account?"):
            return
        try:
            self.auth.delete_user(self.selected_user_id)
        except Exception as exc:
            show_error("User not deleted", str(exc))
            return
        self.clear_user_form()
        self.refresh_users()

    def show_activity(self) -> None:
        frame = self._set_view()
        frame.grid_columnconfigure((0, 1), weight=1)
        frame.grid_rowconfigure(1, weight=1)
        SectionTitle(frame, "Activity Logs and Notifications").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12)
        )
        logs = ModernTable(
            frame,
            [
                ("created_at", "Time", 140, "w"),
                ("username", "User", 100, "w"),
                ("action", "Action", 150, "w"),
                ("details", "Details", 260, "w"),
            ],
            height=18,
        )
        logs.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        logs.set_rows(self.dashboard_controller.recent_activities(100))

        notifications = ModernTable(
            frame,
            [
                ("created_at", "Time", 140, "w"),
                ("title", "Title", 160, "w"),
                ("message", "Message", 260, "w"),
                ("is_read", "Read", 70, "center"),
            ],
            height=18,
        )
        notifications.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        notifications.set_rows(self.dashboard_controller.recent_notifications())

    def show_backup(self) -> None:
        frame = self._set_view()
        panel = ctk.CTkFrame(frame, fg_color=SURFACE, corner_radius=8)
        panel.grid(row=0, column=0, sticky="nw", padx=2, pady=2)
        panel.grid_columnconfigure(0, weight=1)
        SectionTitle(panel, "Database Backup and Restore").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 8)
        )
        ctk.CTkLabel(
            panel,
            text="Backups use PostgreSQL pg_dump custom format. Restore requires pg_restore in your PATH.",
            text_color=MUTED,
            wraplength=520,
            anchor="w",
            justify="left",
        ).grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        ctk.CTkButton(
            panel,
            text="Create Backup",
            command=self.create_backup,
            fg_color=ACCENT,
            hover_color="#ea580c",
            height=40,
        ).grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        ctk.CTkButton(
            panel,
            text="Restore From Backup",
            command=self.restore_backup,
            fg_color="#334155",
            hover_color="#475569",
            height=40,
        ).grid(row=3, column=0, sticky="ew", padx=18, pady=(0, 18))

    def create_backup(self) -> None:
        try:
            path = self.report_controller.backup_database()
        except Exception as exc:
            show_error("Backup failed", str(exc))
            return
        show_info("Backup created", str(path))

    def restore_backup(self) -> None:
        if not show_confirm(
            "Restore database",
            "This will replace current database objects from the selected backup. Continue?",
        ):
            return
        path = filedialog.askopenfilename(
            title="Select PostgreSQL backup",
            filetypes=[("PostgreSQL backup", "*.backup"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self.report_controller.restore_database(path)
        except Exception as exc:
            show_error("Restore failed", str(exc))
            return
        show_info("Restore complete", "Database restore finished.")

    def show_settings(self) -> None:
        frame = self._set_view()
        frame.grid_columnconfigure(0, weight=3)
        frame.grid_columnconfigure(1, weight=2)
        frame.grid_rowconfigure(1, weight=1)
        SectionTitle(frame, "System Settings").grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12)
        )

        self.settings_table = ModernTable(
            frame,
            [
                ("setting_key", "Key", 150, "w"),
                ("setting_value", "Value", 130, "w"),
                ("description", "Description", 280, "w"),
                ("updated_at", "Updated", 150, "w"),
            ],
            height=16,
        )
        self.settings_table.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        form = ctk.CTkFrame(frame, fg_color=SURFACE, corner_radius=8)
        form.grid(row=1, column=1, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)
        self.tax_rate_field = None
        self.currency_field = None
        SectionTitle(form, "Pricing").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self.tax_rate_field = LabeledEntry(
            form,
            "Tax Rate",
            "Enter tax rate, for example 0.08",
        )
        self.tax_rate_field.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.currency_field = LabeledEntry(
            form,
            "Currency",
            "Enter currency, for example USD",
        )
        self.currency_field.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 12))
        ctk.CTkButton(
            form,
            text="Save Settings",
            command=self.save_settings,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.refresh_settings()

    def refresh_settings(self) -> None:
        rows = self.settings_controller.list_settings()
        self.settings_table.set_rows(rows)
        values = {row["setting_key"]: row["setting_value"] for row in rows}
        self.tax_rate_field.set(values.get("tax_rate", "0.08"))
        self.currency_field.set(values.get("currency", "USD"))

    def save_settings(self) -> None:
        try:
            self.settings_controller.save_tax_and_currency(
                self.tax_rate_field.get(),
                self.currency_field.get(),
            )
        except Exception as exc:
            show_error("Settings not saved", str(exc))
            return
        self.refresh_settings()
        show_info("Settings saved", "System settings were updated.")
