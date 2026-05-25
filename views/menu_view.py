from tkinter import filedialog

import customtkinter as ctk

from views.components import (
    ACCENT,
    BORDER,
    GREEN,
    MUTED,
    RED,
    SURFACE,
    LabeledEntry,
    ModernTable,
    SectionTitle,
    show_confirm,
    show_error,
)


class MenuView(ctk.CTkFrame):
    def __init__(self, master, menu_controller, can_manage: bool = True):
        super().__init__(master, fg_color="transparent")
        self.controller = menu_controller
        self.can_manage = can_manage
        self.selected_item_id: int | None = None
        self.selected_category_id: int | None = None
        self.categories: list[dict] = []
        self.image_needs_copy = False

        self.search_field = None
        self.category_var = ctk.StringVar(value="No category")
        self.available_var = ctk.BooleanVar(value=True)
        self.category_menu = None
        self.item_name_field = None
        self.price_field = None
        self.prep_field = None
        self.image_field = None
        self.category_name_field = None
        self.category_desc_field = None
        self.description_box = None
        self._build()
        self.refresh()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        SectionTitle(header, "Menu Management").grid(row=0, column=0, sticky="w")
        self.search_field = LabeledEntry(
            header,
            "Search Menu",
            "Enter food or category name",
            width=260,
        )
        self.search_field.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        self.search_field.bind("<Return>", lambda _event: self.refresh_items())
        ctk.CTkButton(
            header,
            text="Search",
            command=self.refresh_items,
            width=96,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=2)

        table_panel = ctk.CTkFrame(self, fg_color="transparent")
        table_panel.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
        table_panel.grid_rowconfigure(0, weight=1)
        table_panel.grid_columnconfigure(0, weight=1)
        self.items_table = ModernTable(
            table_panel,
            [
                ("item_id", "ID", 55, "center"),
                ("name", "Food", 170, "w"),
                ("category_name", "Category", 110, "w"),
                ("price", "Price", 90, "e"),
                ("is_available", "Available", 90, "center"),
                ("stock_quantity", "Stock", 70, "center"),
            ],
            height=18,
        )
        self.items_table.grid(row=0, column=0, sticky="nsew")
        self.items_table.bind_select(self._on_item_selected)

        if self.can_manage:
            self._build_forms()

    def _build_forms(self) -> None:
        side = ctk.CTkScrollableFrame(
            self,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        side.grid(row=1, column=1, sticky="nsew")
        side.grid_columnconfigure(0, weight=1)

        SectionTitle(side, "Food Item").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self.item_name_field = LabeledEntry(side, "Product Name", "Enter product name")
        self.item_name_field.grid(
            row=1, column=0, sticky="ew", padx=14, pady=(0, 8)
        )
        ctk.CTkLabel(
            side,
            text="Category",
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 4))
        self.category_menu = ctk.CTkOptionMenu(
            side,
            variable=self.category_var,
            values=["No category"],
        )
        self.category_menu.grid(
            row=3, column=0, sticky="ew", padx=14, pady=(0, 8)
        )
        row = ctk.CTkFrame(side, fg_color="transparent")
        row.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 8))
        row.grid_columnconfigure((0, 1), weight=1)
        self.price_field = LabeledEntry(row, "Price", "Enter price")
        self.price_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        self.prep_field = LabeledEntry(row, "Preparation Time", "Enter prep minutes")
        self.prep_field.grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )
        ctk.CTkCheckBox(
            side,
            text="Available",
            variable=self.available_var,
            text_color=MUTED,
        ).grid(row=5, column=0, sticky="w", padx=14, pady=(0, 8))
        ctk.CTkLabel(
            side,
            text="Description",
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 4))
        self.description_box = ctk.CTkTextbox(side, height=82)
        self.description_box.grid(row=7, column=0, sticky="ew", padx=14, pady=(0, 8))

        image_row = ctk.CTkFrame(side, fg_color="transparent")
        image_row.grid(row=8, column=0, sticky="ew", padx=14, pady=(0, 8))
        image_row.grid_columnconfigure(0, weight=1)
        self.image_field = LabeledEntry(image_row, "Food Image", "Choose or enter image path")
        self.image_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ctk.CTkButton(
            image_row,
            text="Browse",
            command=self.browse_image,
            width=82,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, sticky="s")

        buttons = ctk.CTkFrame(side, fg_color="transparent")
        buttons.grid(row=9, column=0, sticky="ew", padx=14, pady=(0, 18))
        buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            buttons,
            text="Save Item",
            command=self.save_item,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Clear",
            command=self.clear_item_form,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8))
        ctk.CTkButton(
            buttons,
            text="Toggle Availability",
            command=self.toggle_item,
            fg_color=ACCENT,
            hover_color="#ea580c",
        ).grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            buttons,
            text="Delete",
            command=self.delete_item,
            fg_color=RED,
            hover_color="#dc2626",
        ).grid(row=1, column=1, sticky="ew", padx=(6, 0))

        SectionTitle(side, "Categories").grid(row=10, column=0, sticky="ew", padx=14, pady=(10, 8))
        self.category_name_field = LabeledEntry(side, "Category Name", "Enter category name")
        self.category_name_field.grid(row=11, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.category_desc_field = LabeledEntry(side, "Category Description", "Enter category description")
        self.category_desc_field.grid(row=12, column=0, sticky="ew", padx=14, pady=(0, 8))
        cat_buttons = ctk.CTkFrame(side, fg_color="transparent")
        cat_buttons.grid(row=13, column=0, sticky="ew", padx=14, pady=(0, 8))
        cat_buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            cat_buttons,
            text="Save Category",
            command=self.save_category,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            cat_buttons,
            text="Delete Category",
            command=self.delete_category,
            fg_color=RED,
            hover_color="#dc2626",
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.category_table = ModernTable(
            side,
            [
                ("category_id", "ID", 50, "center"),
                ("name", "Name", 130, "w"),
                ("item_count", "Items", 60, "center"),
            ],
            height=6,
        )
        self.category_table.grid(row=14, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.category_table.bind_select(self._on_category_selected)

    def refresh(self) -> None:
        self.refresh_categories()
        self.refresh_items()

    def refresh_categories(self) -> None:
        self.categories = self.controller.list_categories()
        if self.can_manage:
            self.category_table.set_rows(self.categories)
            names = ["No category", *[category["name"] for category in self.categories]]
            self.category_menu.configure(values=names)
            if self.category_var.get() not in names:
                self.category_var.set("No category")

    def refresh_items(self) -> None:
        self.items_table.set_rows(self.controller.list_items(self.search_field.get()))

    def _category_id_from_name(self) -> int | None:
        selected = self.category_var.get()
        for category in self.categories:
            if category["name"] == selected:
                return category["category_id"]
        return None

    def _on_item_selected(self, row: dict | None) -> None:
        if not row or not self.can_manage:
            return
        self.selected_item_id = row["item_id"]
        self.item_name_field.set(row["name"])
        self.price_field.set(row["price"])
        self.prep_field.set(row.get("preparation_time_minutes") or 10)
        self.category_var.set(row.get("category_name") or "No category")
        self.available_var.set(bool(row.get("is_available")))
        self.image_field.set(row.get("image_path") or "")
        self.image_needs_copy = False
        self.description_box.delete("1.0", "end")
        self.description_box.insert("1.0", row.get("description") or "")

    def _on_category_selected(self, row: dict | None) -> None:
        if not row:
            return
        self.selected_category_id = row["category_id"]
        self.category_name_field.set(row["name"])
        self.category_desc_field.set(row.get("description") or "")

    def browse_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select food image",
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.webp;*.gif"), ("All files", "*.*")],
        )
        if path:
            self.image_field.set(path)
            self.image_needs_copy = True

    def save_item(self) -> None:
        try:
            self.controller.save_item(
                {
                    "category_id": self._category_id_from_name(),
                    "name": self.item_name_field.get(),
                    "description": self.description_box.get("1.0", "end").strip(),
                    "price": self.price_field.get(),
                    "image_path": self.image_field.get(),
                    "copy_image": self.image_needs_copy,
                    "is_available": self.available_var.get(),
                    "preparation_time_minutes": self.prep_field.get(),
                },
                item_id=self.selected_item_id,
            )
        except Exception as exc:
            show_error("Menu item not saved", str(exc))
            return
        self.clear_item_form()
        self.refresh()

    def clear_item_form(self) -> None:
        self.selected_item_id = None
        self.item_name_field.clear()
        self.price_field.clear()
        self.prep_field.clear()
        self.category_var.set("No category")
        self.available_var.set(True)
        self.image_field.clear()
        self.image_needs_copy = False
        self.description_box.delete("1.0", "end")

    def delete_item(self) -> None:
        if not self.selected_item_id:
            show_error("No item selected", "Select a menu item first.")
            return
        if not show_confirm("Delete item", "Delete this menu item? Existing orders keep item snapshots."):
            return
        try:
            self.controller.delete_item(self.selected_item_id)
        except Exception as exc:
            show_error("Menu item not deleted", str(exc))
            return
        self.clear_item_form()
        self.refresh()

    def toggle_item(self) -> None:
        if not self.selected_item_id:
            show_error("No item selected", "Select a menu item first.")
            return
        try:
            self.controller.set_availability(self.selected_item_id, not self.available_var.get())
        except Exception as exc:
            show_error("Availability not changed", str(exc))
            return
        self.refresh()

    def save_category(self) -> None:
        try:
            if self.selected_category_id:
                self.controller.update_category(
                    self.selected_category_id,
                    self.category_name_field.get(),
                    self.category_desc_field.get(),
                )
            else:
                self.controller.create_category(
                    self.category_name_field.get(),
                    self.category_desc_field.get(),
                )
        except Exception as exc:
            show_error("Category not saved", str(exc))
            return
        self.selected_category_id = None
        self.category_name_field.clear()
        self.category_desc_field.clear()
        self.refresh()

    def delete_category(self) -> None:
        if not self.selected_category_id:
            show_error("No category selected", "Select a category first.")
            return
        if not show_confirm("Delete category", "Delete this category? Menu items will keep no category."):
            return
        try:
            self.controller.delete_category(self.selected_category_id)
        except Exception as exc:
            show_error("Category not deleted", str(exc))
            return
        self.selected_category_id = None
        self.category_name_field.clear()
        self.category_desc_field.clear()
        self.refresh()
