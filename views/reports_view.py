from datetime import date

import customtkinter as ctk

from utils.helpers import money
from views.components import (
    ACCENT,
    BORDER,
    GREEN,
    SURFACE,
    DashboardCard,
    ModernTable,
    SectionTitle,
    show_error,
    show_info,
)


class ReportsView(ctk.CTkFrame):
    def __init__(self, master, report_controller):
        super().__init__(master, fg_color="transparent")
        self.controller = report_controller
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        SectionTitle(header, "Reports").grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            header,
            text="Generate Daily",
            command=self.generate_daily,
            fg_color=ACCENT,
            hover_color="#ea580c",
        ).grid(row=0, column=1, padx=(8, 8))
        ctk.CTkButton(
            header,
            text="Sales PDF",
            command=self.export_sales,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=2, padx=(0, 8))
        ctk.CTkButton(
            header,
            text="Inventory PDF",
            command=self.export_inventory,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=3)

        self.card_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.card_frame.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self.card_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        tabs = ctk.CTkTabview(
            self,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            segmented_button_fg_color="#0b1120",
        )
        tabs.grid(row=2, column=0, sticky="nsew")
        tabs.add("Revenue")
        tabs.add("Top Items")
        tabs.add("Inventory")

        for tab_name in ("Revenue", "Top Items", "Inventory"):
            tabs.tab(tab_name).grid_columnconfigure(0, weight=1)
            tabs.tab(tab_name).grid_rowconfigure(0, weight=1)

        self.revenue_table = ModernTable(
            tabs.tab("Revenue"),
            [
                ("month", "Month", 130, "w"),
                ("completed_orders", "Completed", 120, "center"),
                ("revenue", "Revenue", 120, "e"),
            ],
            height=14,
        )
        self.revenue_table.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self.top_items_table = ModernTable(
            tabs.tab("Top Items"),
            [
                ("item_name", "Item", 220, "w"),
                ("quantity_sold", "Sold", 100, "center"),
                ("revenue", "Revenue", 120, "e"),
            ],
            height=14,
        )
        self.top_items_table.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self.inventory_table = ModernTable(
            tabs.tab("Inventory"),
            [
                ("item_name", "Item", 220, "w"),
                ("quantity", "Qty", 100, "e"),
                ("unit", "Unit", 90, "center"),
                ("low_stock_threshold", "Low At", 100, "e"),
                ("status", "Status", 90, "center"),
            ],
            height=14,
        )
        self.inventory_table.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

    def refresh(self) -> None:
        daily = self.controller.daily_sales_report(date.today())
        for child in self.card_frame.winfo_children():
            child.destroy()
        cards = [
            ("Total Orders", str(daily["total_orders"]), ACCENT),
            ("Completed", str(daily["completed_orders"]), GREEN),
            ("Cancelled", str(daily["cancelled_orders"]), "#ef4444"),
            ("Revenue", money(daily["total_revenue"]), "#38bdf8"),
        ]
        for index, (title, value, color) in enumerate(cards):
            DashboardCard(self.card_frame, title, value, color).grid(
                row=0, column=index, sticky="ew", padx=(0 if index == 0 else 8, 0)
            )

        self.revenue_table.set_rows(self.controller.revenue_report())
        self.top_items_table.set_rows(self.controller.most_sold_items())
        self.inventory_table.set_rows(self.controller.inventory_report())

    def generate_daily(self) -> None:
        try:
            self.controller.daily_sales_report(date.today())
        except Exception as exc:
            show_error("Report not generated", str(exc))
            return
        self.refresh()
        show_info("Report generated", "Daily report was refreshed.")

    def export_sales(self) -> None:
        try:
            path = self.controller.export_sales_pdf()
        except Exception as exc:
            show_error("PDF not exported", str(exc))
            return
        show_info("Sales PDF exported", str(path))

    def export_inventory(self) -> None:
        try:
            path = self.controller.export_inventory_pdf()
        except Exception as exc:
            show_error("PDF not exported", str(exc))
            return
        show_info("Inventory PDF exported", str(path))

