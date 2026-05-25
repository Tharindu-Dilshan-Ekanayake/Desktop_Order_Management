import customtkinter as ctk

from views.components import (
    ACCENT,
    BORDER,
    GREEN,
    RED,
    SURFACE,
    LabeledEntry,
    ModernTable,
    SectionTitle,
    show_confirm,
    show_error,
)


class InventoryView(ctk.CTkFrame):
    def __init__(self, master, inventory_controller, menu_controller=None):
        super().__init__(master, fg_color="transparent")
        self.controller = inventory_controller
        self.menu_controller = menu_controller
        self.selected_inventory_id: int | None = None
        self.menu_items: list[dict] = []
        self.search_field = None
        self.low_only_var = ctk.BooleanVar(value=False)
        self.menu_item_var = ctk.StringVar(value="Unlinked")
        self.menu_item_menu = None
        self.item_name_field = None
        self.quantity_field = None
        self.unit_field = None
        self.threshold_field = None
        self.adjust_field = None
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        SectionTitle(header, "Inventory Management").grid(row=0, column=0, sticky="w")
        self.search_field = LabeledEntry(
            header,
            "Search Inventory",
            "Enter stock item name",
            width=240,
        )
        self.search_field.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        self.search_field.bind("<Return>", lambda _event: self.refresh_inventory())
        ctk.CTkCheckBox(
            header,
            text="Low only",
            variable=self.low_only_var,
            command=self.refresh_inventory,
        ).grid(row=0, column=2, padx=(0, 8))
        ctk.CTkButton(
            header,
            text="Refresh",
            command=self.refresh,
            width=96,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=3)

        self.inventory_table = ModernTable(
            self,
            [
                ("inventory_id", "ID", 55, "center"),
                ("item_name", "Stock Item", 170, "w"),
                ("menu_item_name", "Menu Link", 150, "w"),
                ("quantity", "Qty", 80, "e"),
                ("unit", "Unit", 70, "center"),
                ("low_stock_threshold", "Low At", 80, "e"),
                ("is_low_stock", "Low", 70, "center"),
                ("updated_at", "Updated", 145, "w"),
            ],
            height=18,
        )
        self.inventory_table.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        self.inventory_table.bind_select(self._on_stock_selected)

        form = ctk.CTkFrame(
            self,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        form.grid(row=1, column=1, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)

        SectionTitle(form, "Stock Details").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self.item_name_field = LabeledEntry(form, "Stock Item Name", "Enter stock item name")
        self.item_name_field.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        ctk.CTkLabel(
            form,
            text="Linked Menu Item",
            text_color="#94a3b8",
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 4))
        self.menu_item_menu = ctk.CTkOptionMenu(
            form,
            variable=self.menu_item_var,
            values=["Unlinked"],
        )
        self.menu_item_menu.grid(
            row=3, column=0, sticky="ew", padx=14, pady=(0, 8)
        )

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 8))
        row.grid_columnconfigure((0, 1), weight=1)
        self.quantity_field = LabeledEntry(row, "Quantity", "Enter quantity")
        self.quantity_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        self.unit_field = LabeledEntry(row, "Unit", "Enter unit, e.g. pcs")
        self.unit_field.grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )
        self.threshold_field = LabeledEntry(form, "Low Stock Threshold", "Enter low stock threshold")
        self.threshold_field.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 8))

        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 12))
        buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            buttons,
            text="Save Stock",
            command=self.save_stock,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Clear",
            command=self.clear_form,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Delete",
            command=self.delete_stock,
            fg_color=RED,
            hover_color="#dc2626",
        ).grid(row=1, column=0, columnspan=2, sticky="ew")

        SectionTitle(form, "Quick Adjust").grid(row=7, column=0, sticky="ew", padx=14, pady=(12, 8))
        adjust = ctk.CTkFrame(form, fg_color="transparent")
        adjust.grid(row=8, column=0, sticky="ew", padx=14, pady=(0, 8))
        adjust.grid_columnconfigure(0, weight=1)
        self.adjust_field = LabeledEntry(adjust, "Amount", "Enter adjustment amount")
        self.adjust_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ctk.CTkButton(
            adjust,
            text="+",
            command=lambda: self.adjust_stock(1),
            width=44,
            fg_color=ACCENT,
            hover_color="#ea580c",
        ).grid(row=0, column=1, padx=(0, 6))
        ctk.CTkButton(
            adjust,
            text="-",
            command=lambda: self.adjust_stock(-1),
            width=44,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=2)

    def refresh(self) -> None:
        self.refresh_menu_items()
        self.refresh_inventory()

    def refresh_menu_items(self) -> None:
        if not self.menu_controller:
            return
        self.menu_items = self.menu_controller.list_items()
        values = ["Unlinked", *[item["name"] for item in self.menu_items]]
        self.menu_item_menu.configure(values=values)
        if self.menu_item_var.get() not in values:
            self.menu_item_var.set("Unlinked")

    def refresh_inventory(self) -> None:
        self.inventory_table.set_rows(
            self.controller.list_inventory(
                search=self.search_field.get(),
                low_only=self.low_only_var.get(),
            )
        )

    def _menu_item_id_from_name(self) -> int | None:
        selected = self.menu_item_var.get()
        for item in self.menu_items:
            if item["name"] == selected:
                return item["item_id"]
        return None

    def _on_stock_selected(self, row: dict | None) -> None:
        if not row:
            return
        self.selected_inventory_id = row["inventory_id"]
        self.item_name_field.set(row["item_name"])
        self.quantity_field.set(row["quantity"])
        self.unit_field.set(row["unit"])
        self.threshold_field.set(row["low_stock_threshold"])
        self.menu_item_var.set(row.get("menu_item_name") or "Unlinked")

    def save_stock(self) -> None:
        try:
            self.controller.save_stock(
                {
                    "menu_item_id": self._menu_item_id_from_name(),
                    "item_name": self.item_name_field.get(),
                    "quantity": self.quantity_field.get(),
                    "unit": self.unit_field.get(),
                    "low_stock_threshold": self.threshold_field.get(),
                },
                inventory_id=self.selected_inventory_id,
            )
        except Exception as exc:
            show_error("Stock not saved", str(exc))
            return
        self.clear_form()
        self.refresh()

    def clear_form(self) -> None:
        self.selected_inventory_id = None
        self.item_name_field.clear()
        self.quantity_field.clear()
        self.unit_field.clear()
        self.threshold_field.clear()
        self.menu_item_var.set("Unlinked")

    def delete_stock(self) -> None:
        if not self.selected_inventory_id:
            show_error("No stock selected", "Select a stock item first.")
            return
        if not show_confirm("Delete stock", "Delete this inventory item?"):
            return
        try:
            self.controller.delete_stock(self.selected_inventory_id)
        except Exception as exc:
            show_error("Stock not deleted", str(exc))
            return
        self.clear_form()
        self.refresh()

    def adjust_stock(self, direction: int) -> None:
        if not self.selected_inventory_id:
            show_error("No stock selected", "Select a stock item first.")
            return
        try:
            amount = float(self.adjust_field.get()) * direction
            self.controller.adjust_stock(self.selected_inventory_id, amount)
        except Exception as exc:
            show_error("Stock not adjusted", str(exc))
            return
        self.refresh()
