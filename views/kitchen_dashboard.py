import customtkinter as ctk

from controllers.dashboard_controller import DashboardController
from controllers.order_controller import OrderController
from views.components import ACCENT, BG, BLUE, GREEN, DashboardCard, Sidebar, clear_frame
from views.order_view import OrderView


class KitchenDashboard(ctk.CTkFrame):
    def __init__(self, master, auth_controller, on_logout):
        super().__init__(master, fg_color=BG)
        self.auth = auth_controller
        self.on_logout = on_logout
        self.dashboard_controller = DashboardController()
        self.order_controller = OrderController(auth_controller)
        self._build_shell()
        self.show_queue()

    def _build_shell(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        user = self.auth.current_user() or {}
        self.sidebar = Sidebar(self, "Kitchen Queue", user.get("username", "kitchen"))
        sidebar = self.sidebar
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.configure(width=215)
        sidebar.add_button("Preparation Queue", self.show_queue, active=True)
        sidebar.add_spacer()
        sidebar.add_button("Logout", self._logout)

        self.content = ctk.CTkFrame(self, fg_color=BG)
        self.content.grid(row=0, column=1, sticky="nsew", padx=22, pady=22)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

    def _logout(self) -> None:
        self.auth.logout()
        self.on_logout()

    def show_queue(self) -> None:
        clear_frame(self.content)
        summary = self.dashboard_controller.summary()
        cards = ctk.CTkFrame(self.content, fg_color="transparent")
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cards.grid_columnconfigure((0, 1, 2), weight=1)
        data = [
            ("Pending", str(summary["pending_orders"]), BLUE),
            ("Preparing", str(summary["preparing_orders"]), ACCENT),
            ("Ready", str(summary["ready_orders"]), GREEN),
        ]
        for index, (title, value, color) in enumerate(data):
            DashboardCard(cards, title, value, color).grid(
                row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0)
            )
        OrderView(
            self.content,
            self.order_controller,
            allow_create=False,
            allow_cancel=False,
            kitchen_mode=True,
        ).grid(row=1, column=0, sticky="nsew")
