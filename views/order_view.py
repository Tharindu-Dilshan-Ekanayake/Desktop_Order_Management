from decimal import Decimal

import customtkinter as ctk

from utils.helpers import money
from views.components import (
    ACCENT,
    BORDER,
    GREEN,
    MUTED,
    RED,
    SURFACE,
    TEXT,
    LabeledEntry,
    ModernTable,
    SectionTitle,
    clear_frame,
    show_confirm,
    show_error,
    show_info,
)


ORDER_STATUSES = ["pending", "preparing", "ready", "completed", "cancelled"]


class OrderView(ctk.CTkFrame):
    def __init__(
        self,
        master,
        order_controller,
        allow_create: bool = True,
        allow_cancel: bool = False,
        allow_status_update: bool = True,
        allow_receipt: bool = True,
        kitchen_mode: bool = False,
    ):
        super().__init__(master, fg_color="transparent")
        self.controller = order_controller
        self.allow_create = allow_create
        self.allow_cancel = allow_cancel
        self.allow_status_update = allow_status_update
        self.allow_receipt = allow_receipt
        self.kitchen_mode = kitchen_mode
        self.cart: list[dict] = []
        self.order_type_var = ctk.StringVar(value="dine_in")
        self.status_filter_var = ctk.StringVar(value="pending" if kitchen_mode else "all")
        self.update_status_var = ctk.StringVar(value="preparing" if kitchen_mode else "pending")
        self.total_var = ctk.StringVar(value="Total: $0.00")
        self.menu_search_field = None
        self.order_search_field = None
        self.customer_field = None
        self.phone_field = None
        self.quantity_field = None
        self.discount_field = None
        self._refresh_job = None
        self._build()
        self.refresh()
        self._schedule_refresh()

    def destroy(self):
        if self._refresh_job:
            try:
                self.after_cancel(self._refresh_job)
            except Exception:
                pass
        super().destroy()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)
        SectionTitle(header, "Order Management").grid(row=0, column=0, sticky="w")
        ctk.CTkButton(
            header,
            text="Refresh",
            command=self.refresh,
            width=96,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, padx=(8, 0))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=2)
        body.grid_columnconfigure(1, weight=2)

        if self.allow_create and not self.kitchen_mode:
            body.grid_rowconfigure(2, weight=1)
            self._build_order_creator(body)
            order_row = 2
        else:
            body.grid_rowconfigure(0, weight=1)
            order_row = 0

        self._build_order_queue(body, order_row)

    def _build_order_creator(self, master) -> None:
        menu_panel = ctk.CTkFrame(
            master,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        menu_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        menu_panel.grid_columnconfigure(0, weight=1)
        SectionTitle(menu_panel, "Menu").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))
        self.menu_search_field = LabeledEntry(menu_panel, "Search Menu", "Enter food name")
        self.menu_search_field.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        self.menu_search_field.bind("<KeyRelease>", lambda _event: self.refresh_menu())
        self.menu_table = ModernTable(
            menu_panel,
            [
                ("item_id", "ID", 50, "center"),
                ("name", "Food", 170, "w"),
                ("category_name", "Category", 110, "w"),
                ("price", "Price", 80, "e"),
                ("stock_quantity", "Stock", 70, "center"),
            ],
            height=8,
        )
        self.menu_table.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 10))
        action_row = ctk.CTkFrame(menu_panel, fg_color="transparent")
        action_row.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))
        action_row.grid_columnconfigure(1, weight=1)
        self.quantity_field = LabeledEntry(action_row, "Quantity", "Enter qty", width=90)
        self.quantity_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ctk.CTkButton(
            action_row,
            text="Add To Cart",
            command=self.add_selected_to_cart,
            fg_color=ACCENT,
            hover_color="#ea580c",
        ).grid(row=0, column=1, sticky="ew")

        cart_panel = ctk.CTkFrame(
            master,
            fg_color=SURFACE,
            border_color=BORDER,
            border_width=1,
            corner_radius=8,
        )
        cart_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        cart_panel.grid_columnconfigure(0, weight=1)
        SectionTitle(cart_panel, "Cart").grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 8))

        form = ctk.CTkFrame(cart_panel, fg_color="transparent")
        form.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 8))
        form.grid_columnconfigure((0, 1), weight=1)
        self.customer_field = LabeledEntry(form, "Customer Name", "Enter customer name")
        self.customer_field.grid(
            row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8)
        )
        self.phone_field = LabeledEntry(form, "Customer Phone", "Enter phone number")
        self.phone_field.grid(
            row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8)
        )
        ctk.CTkLabel(
            form,
            text="Order Type",
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=(0, 6), pady=(0, 4))
        ctk.CTkOptionMenu(
            form,
            variable=self.order_type_var,
            values=["dine_in", "takeaway", "online"],
        ).grid(row=2, column=0, sticky="ew", padx=(0, 6))
        self.discount_field = LabeledEntry(form, "Discount", "Enter discount amount")
        self.discount_field.grid(row=1, column=1, rowspan=2, sticky="ew", padx=(6, 0))
        self.discount_field.bind("<KeyRelease>", lambda _event: self.recalculate_total())

        self.cart_table = ModernTable(
            cart_panel,
            [
                ("item_name", "Item", 170, "w"),
                ("quantity", "Qty", 60, "center"),
                ("unit_price", "Unit", 80, "e"),
                ("line_total", "Line", 90, "e"),
            ],
            height=5,
        )
        self.cart_table.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 8))

        cart_actions = ctk.CTkFrame(cart_panel, fg_color="transparent")
        cart_actions.grid(row=3, column=0, sticky="ew", padx=14, pady=(0, 14))
        cart_actions.grid_columnconfigure(2, weight=1)
        ctk.CTkButton(
            cart_actions,
            text="Remove",
            command=self.remove_selected_cart_item,
            width=90,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=0, padx=(0, 8))
        ctk.CTkButton(
            cart_actions,
            text="Clear",
            command=self.clear_cart,
            width=80,
            fg_color="#334155",
            hover_color="#475569",
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkLabel(
            cart_actions,
            textvariable=self.total_var,
            text_color=TEXT,
            font=("Segoe UI", 14, "bold"),
        ).grid(row=0, column=2, sticky="e", padx=(8, 8))
        ctk.CTkButton(
            cart_actions,
            text="Save Order",
            command=self.save_order,
            width=120,
            fg_color=GREEN,
            hover_color="#16a34a",
        ).grid(row=0, column=3)

    def _build_order_queue(self, master, row: int) -> None:
        queue_panel = ctk.CTkFrame(master, fg_color="transparent")
        queue_panel.grid(row=row, column=0, columnspan=2, sticky="nsew")
        queue_panel.grid_columnconfigure(0, weight=1)
        queue_panel.grid_rowconfigure(2, weight=1)

        title_row = ctk.CTkFrame(queue_panel, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        title_row.grid_columnconfigure(0, weight=1)
        SectionTitle(title_row, "Order Queue").grid(row=0, column=0, sticky="w")

        filters = ctk.CTkFrame(queue_panel, fg_color="transparent")
        filters.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        filters.grid_columnconfigure(0, weight=1)
        self.order_search_field = LabeledEntry(
            filters,
            "Search Orders",
            "Enter order ID, customer, or phone",
        )
        self.order_search_field.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.order_search_field.bind("<KeyRelease>", lambda _event: self.refresh_orders())
        status_filter = ctk.CTkFrame(filters, fg_color="transparent")
        status_filter.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        ctk.CTkLabel(
            status_filter,
            text="Status Filter",
            text_color=MUTED,
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 4))
        ctk.CTkOptionMenu(
            status_filter,
            variable=self.status_filter_var,
            values=["all", *ORDER_STATUSES],
            command=lambda _value: self.refresh_orders(),
            width=140,
        ).grid(row=1, column=0, sticky="ew")
        next_column = 2
        if self.allow_status_update:
            status_values = ["preparing", "ready"] if self.kitchen_mode else [
                "pending",
                "preparing",
                "ready",
                "completed",
            ]
            if self.update_status_var.get() not in status_values:
                self.update_status_var.set(status_values[0])
            update_status = ctk.CTkFrame(filters, fg_color="transparent")
            update_status.grid(row=0, column=next_column, sticky="ew", padx=(0, 8))
            ctk.CTkLabel(
                update_status,
                text="New Status",
                text_color=MUTED,
                font=("Segoe UI", 12, "bold"),
                anchor="w",
            ).grid(row=0, column=0, sticky="ew", pady=(0, 4))
            ctk.CTkOptionMenu(
                update_status,
                variable=self.update_status_var,
                values=status_values,
                width=150,
            ).grid(row=1, column=0, sticky="ew")
            next_column += 1
            ctk.CTkButton(
                filters,
                text="Update Status",
                command=self.update_selected_status,
                width=130,
                fg_color=ACCENT,
                hover_color="#ea580c",
            ).grid(row=0, column=next_column, padx=(0, 8))
            next_column += 1
        if self.allow_cancel:
            ctk.CTkButton(
                filters,
                text="Cancel",
                command=self.cancel_selected_order,
                width=92,
                fg_color=RED,
                hover_color="#dc2626",
            ).grid(row=0, column=next_column, padx=(0, 8))
            next_column += 1
        if self.allow_receipt and not self.kitchen_mode:
            ctk.CTkButton(
                filters,
                text="Receipt PDF",
                command=self.generate_receipt,
                width=112,
                fg_color="#334155",
                hover_color="#475569",
            ).grid(row=0, column=next_column)

        self.orders_table = ModernTable(
            queue_panel,
            [
                ("order_id", "ID", 60, "center"),
                ("customer_name", "Customer", 160, "w"),
                ("order_type", "Type", 90, "center"),
                ("status", "Status", 100, "center"),
                ("item_count", "Items", 70, "center"),
                ("total_amount", "Total", 100, "e"),
                ("created_at", "Created", 150, "w"),
            ],
            height=10 if self.allow_create else 18,
        )
        self.orders_table.grid(row=2, column=0, sticky="nsew")
        ctk.CTkLabel(
            queue_panel,
            text="Orders refresh automatically every 20 seconds.",
            text_color=MUTED,
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", pady=(8, 0))

    def refresh(self) -> None:
        if self.allow_create and not self.kitchen_mode:
            self.refresh_menu()
            self.refresh_cart()
        self.refresh_orders()

    def refresh_menu(self) -> None:
        rows = self.controller.list_menu_items(self.menu_search_field.get())
        self.menu_table.set_rows(rows)

    def refresh_orders(self) -> None:
        rows = self.controller.list_orders(
            status=self.status_filter_var.get(),
            search=self.order_search_field.get(),
        )
        self.orders_table.set_rows(rows)

    def _schedule_refresh(self) -> None:
        self._refresh_job = self.after(20_000, self._auto_refresh)

    def _auto_refresh(self) -> None:
        try:
            self.refresh_orders()
        finally:
            self._schedule_refresh()

    def add_selected_to_cart(self) -> None:
        item = self.menu_table.selected_row()
        if not item:
            show_error("No item selected", "Select a menu item first.")
            return
        try:
            quantity = int(self.quantity_field.get() or "1")
            if quantity <= 0:
                raise ValueError
        except ValueError:
            show_error("Invalid quantity", "Quantity must be a positive whole number.")
            return

        for cart_item in self.cart:
            if cart_item["item_id"] == item["item_id"]:
                cart_item["quantity"] += quantity
                cart_item["line_total"] = cart_item["unit_price"] * cart_item["quantity"]
                self.refresh_cart()
                return

        unit_price = Decimal(str(item["price"]))
        self.cart.append(
            {
                "item_id": item["item_id"],
                "item_name": item["name"],
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": unit_price * quantity,
            }
        )
        self.refresh_cart()

    def refresh_cart(self) -> None:
        self.cart_table.set_rows(self.cart)
        self.recalculate_total()

    def recalculate_total(self) -> None:
        try:
            discount = Decimal(str(self.discount_field.get() or "0"))
            totals = self.controller.billing.calculate(self.cart, discount=discount)
            self.total_var.set(f"Total: {money(totals['total_amount'])}")
        except Exception:
            self.total_var.set("Total: --")

    def remove_selected_cart_item(self) -> None:
        selected = self.cart_table.selected_row()
        if not selected:
            return
        self.cart = [item for item in self.cart if item is not selected]
        self.refresh_cart()

    def clear_cart(self) -> None:
        self.cart = []
        self.refresh_cart()

    def save_order(self) -> None:
        try:
            order = self.controller.create_order(
                self.customer_field.get(),
                self.phone_field.get(),
                self.order_type_var.get(),
                self.cart,
                self.discount_field.get() or 0,
            )
        except Exception as exc:
            show_error("Order not saved", str(exc))
            return
        self.clear_cart()
        self.customer_field.clear()
        self.phone_field.clear()
        self.discount_field.clear()
        self.refresh_orders()
        show_info("Order saved", f"Order #{order['order_id']} was created.")

    def _selected_order_id(self) -> int | None:
        row = self.orders_table.selected_row()
        return int(row["order_id"]) if row else None

    def update_selected_status(self) -> None:
        order_id = self._selected_order_id()
        if not order_id:
            show_error("No order selected", "Select an order first.")
            return
        try:
            self.controller.update_status(order_id, self.update_status_var.get())
        except Exception as exc:
            show_error("Status not updated", str(exc))
            return
        self.refresh_orders()

    def cancel_selected_order(self) -> None:
        order_id = self._selected_order_id()
        if not order_id:
            show_error("No order selected", "Select an order first.")
            return
        if not show_confirm("Cancel order", f"Cancel order #{order_id}?"):
            return
        try:
            self.controller.cancel_order(order_id)
        except Exception as exc:
            show_error("Order not cancelled", str(exc))
            return
        self.refresh_orders()

    def generate_receipt(self) -> None:
        order_id = self._selected_order_id()
        if not order_id:
            show_error("No order selected", "Select an order first.")
            return
        try:
            receipt = self.controller.generate_receipt(order_id)
        except Exception as exc:
            show_error("Receipt not generated", str(exc))
            return
        show_info("Receipt generated", f"Saved PDF:\n{receipt['pdf_path']}")
