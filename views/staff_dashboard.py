import customtkinter as ctk

from controllers.dashboard_controller import DashboardController
from controllers.menu_controller import MenuController
from controllers.order_controller import OrderController
from utils.helpers import money
from views.components import (
    ACCENT,
    BG,
    BLUE,
    GREEN,
    DashboardCard,
    SectionTitle,
    Sidebar,
    clear_frame,
)
from views.menu_view import MenuView
from views.order_view import OrderView


class StaffDashboard(ctk.CTkFrame):
    def __init__(self, master, auth_controller, on_logout):
        super().__init__(master, fg_color=BG)
        self.auth = auth_controller
        self.on_logout = on_logout
        self.dashboard_controller = DashboardController()
        self.order_controller = OrderController(auth_controller)
        self.menu_controller = MenuController(auth_controller)
        self._build_shell()
        self.show_billing()

    def _build_shell(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        user = self.auth.current_user() or {}
        self.sidebar = Sidebar(self, "Staff POS", user.get("username", "staff"))
        sidebar = self.sidebar
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.configure(width=215)
        sidebar.add_button("Quick Billing", self.show_billing, active=True)
        sidebar.add_button("Order Queue", self.show_queue)
        sidebar.add_button("Menu Lookup", self.show_menu)
        sidebar.add_spacer()
        sidebar.add_button("Logout", self._logout)

        self.content = ctk.CTkFrame(self, fg_color=BG)
        self.content.grid(row=0, column=1, sticky="nsew", padx=22, pady=22)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def _logout(self) -> None:
        self.auth.logout()
        self.on_logout()

    def _clear(self) -> None:
        clear_frame(self.content)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def _cards(self):
        summary = self.dashboard_controller.summary()
        cards = ctk.CTkFrame(self.content, fg_color="transparent")
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1)
        data = [
            ("Pending", str(summary["pending_orders"]), BLUE),
            ("Preparing", str(summary["preparing_orders"]), ACCENT),
            ("Ready", str(summary["ready_orders"]), GREEN),
            ("Today Revenue", money(summary["total_revenue"]), "#38bdf8"),
        ]
        for index, (title, value, color) in enumerate(data):
            DashboardCard(cards, title, value, color).grid(
                row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0)
            )

    def show_billing(self) -> None:
        self._clear()
        self._cards()
        OrderView(
            self.content,
            self.order_controller,
            allow_create=True,
            allow_cancel=False,
        ).grid(row=1, column=0, sticky="nsew")

    def show_queue(self) -> None:
        self._clear()
        self._cards()
        OrderView(
            self.content,
            self.order_controller,
            allow_create=False,
            allow_cancel=False,
        ).grid(row=1, column=0, sticky="nsew")

    def show_menu(self) -> None:
        self._clear()
        SectionTitle(self.content, "Available Menu").grid(row=0, column=0, sticky="ew", pady=(0, 12))
        MenuView(
            self.content,
            self.menu_controller,
            can_manage=False,
        ).grid(row=1, column=0, sticky="nsew")
