import customtkinter as ctk

from controllers.auth_controller import AuthController
from database.config import settings
from database.connection import database
from views.admin_dashboard import AdminDashboard
from views.components import ACCENT, BG, MUTED, SURFACE, TEXT, clear_frame, show_error
from views.kitchen_dashboard import KitchenDashboard
from views.login_view import LoginView
from views.staff_dashboard import StaffDashboard


class RestaurantAdminApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title(settings.app_name)
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(fg_color=BG)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.auth_controller = AuthController()
        self.container = ctk.CTkFrame(self, fg_color=BG)
        self.container.pack(fill="both", expand=True)
        self.show_splash()
        self.after(850, self.show_login)

    def _swap(self, frame) -> None:
        for child in self.container.winfo_children():
            if child is not frame:
                child.destroy()
        frame.pack(fill="both", expand=True)

    def show_splash(self) -> None:
        clear_frame(self.container)
        splash = ctk.CTkFrame(self.container, fg_color=BG)
        splash.pack(fill="both", expand=True)
        splash.grid_columnconfigure(0, weight=1)
        splash.grid_rowconfigure(0, weight=1)
        panel = ctk.CTkFrame(splash, fg_color=SURFACE, corner_radius=10)
        panel.grid(row=0, column=0, sticky="")
        ctk.CTkLabel(
            panel,
            text=settings.app_name,
            text_color=TEXT,
            font=("Segoe UI", 30, "bold"),
        ).grid(row=0, column=0, padx=44, pady=(34, 8))
        ctk.CTkLabel(
            panel,
            text="Loading secure workspace...",
            text_color=MUTED,
        ).grid(row=1, column=0, padx=44, pady=(0, 24))
        progress = ctk.CTkProgressBar(panel, width=320, progress_color=ACCENT)
        progress.grid(row=2, column=0, padx=44, pady=(0, 34))
        progress.set(0.72)

    def show_login(self) -> None:
        self._swap(LoginView(self.container, self.auth_controller, self.on_login_success))

    def on_login_success(self, user: dict) -> None:
        role = user["role"]
        if role == "admin":
            self._swap(AdminDashboard(self.container, self.auth_controller, self.show_login))
        elif role == "staff":
            self._swap(StaffDashboard(self.container, self.auth_controller, self.show_login))
        elif role == "kitchen_staff":
            self._swap(KitchenDashboard(self.container, self.auth_controller, self.show_login))
        else:
            show_error("Access denied", "Unknown user role.")
            self.show_login()

    def _on_close(self) -> None:
        try:
            if self.auth_controller.current_user():
                self.auth_controller.logout()
        finally:
            database.close()
            self.destroy()


if __name__ == "__main__":
    app = RestaurantAdminApp()
    app.mainloop()
