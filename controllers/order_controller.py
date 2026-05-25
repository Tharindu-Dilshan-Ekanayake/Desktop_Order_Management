from models.menu_model import MenuModel
from models.order_model import OrderModel, VALID_ORDER_STATUSES
from models.receipt_model import ReceiptModel
from services.billing_service import BillingService
from services.notification_service import NotificationService, log_activity
from services.pdf_service import PDFService
from utils.validators import clean_text, parse_int, parse_money, validate_phone


class OrderController:
    def __init__(self, auth_controller=None) -> None:
        self.auth = auth_controller
        self.order_model = OrderModel()
        self.menu_model = MenuModel()
        self.receipt_model = ReceiptModel()
        self.billing = BillingService()
        self.pdf = PDFService()
        self.notifications = NotificationService()

    def _current_user(self) -> dict | None:
        return self.auth.current_user() if self.auth else None

    def _can(self, permission: str) -> bool:
        return self.auth.can(permission) if self.auth else True

    def list_menu_items(self, search: str = "") -> list[dict]:
        return self.menu_model.list_items(search=search, available_only=True)

    def list_orders(
        self,
        status: str | None = None,
        search: str = "",
        limit: int = 100,
    ) -> list[dict]:
        return self.order_model.list_orders(status=status, search=search, limit=limit)

    def get_order(self, order_id: int) -> dict | None:
        return self.order_model.get_order(order_id)

    def create_order(
        self,
        customer_name: str,
        customer_phone: str,
        order_type: str,
        cart_items: list[dict],
        discount=0,
    ) -> dict:
        if not self._can("orders:create"):
            raise PermissionError("Only staff users can create customer orders")
        if not cart_items:
            raise ValueError("Add at least one menu item to the cart")
        customer_name = clean_text(customer_name, 120) or "Walk-in Customer"
        customer_phone = clean_text(customer_phone, 20)
        validate_phone(customer_phone)
        if order_type not in {"dine_in", "takeaway", "online"}:
            raise ValueError("Invalid order type")

        normalized_items = []
        for item in cart_items:
            quantity = parse_int(item["quantity"], "Quantity", minimum=1)
            unit_price = parse_money(item["unit_price"], "Unit price")
            normalized_items.append(
                {
                    "item_id": item.get("item_id"),
                    "item_name": clean_text(item["item_name"], 120),
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "line_total": unit_price * quantity,
                }
            )

        totals = self.billing.calculate(normalized_items, discount=discount)
        current_user = self._current_user()
        order = self.order_model.create_order(
            {
                "customer_name": customer_name,
                "customer_phone": customer_phone,
                "order_type": order_type,
                "status": "pending",
                "created_by": current_user["user_id"] if current_user else None,
                **totals,
            },
            normalized_items,
        )
        if current_user:
            log_activity(
                current_user["user_id"],
                "CREATE_ORDER",
                f"Created order #{order['order_id']} for {customer_name}",
            )
        self.notifications.create(
            "New order",
            f"Order #{order['order_id']} is pending preparation.",
        )
        return order

    def update_status(self, order_id: int, status: str) -> dict:
        if status not in VALID_ORDER_STATUSES:
            raise ValueError("Invalid order status")
        current_user = self._current_user()
        if current_user and current_user["role"] == "admin":
            raise PermissionError("Admins can view and cancel orders, but cannot process order status")
        if current_user and current_user["role"] == "kitchen_staff" and status not in {
            "preparing",
            "ready",
        }:
            raise PermissionError("Kitchen staff can only mark orders as preparing or ready")
        if current_user and current_user["role"] == "staff" and status == "cancelled":
            raise PermissionError("Only admins can cancel orders")

        updated = self.order_model.update_status(order_id, status)
        if current_user:
            log_activity(
                current_user["user_id"],
                "UPDATE_ORDER_STATUS",
                f"Order #{order_id} changed to {status}",
            )
        if status == "ready":
            self.notifications.create("Order ready", f"Order #{order_id} is ready.")
        return updated

    def cancel_order(self, order_id: int) -> dict:
        current_user = self._current_user()
        if current_user and current_user["role"] != "admin":
            raise PermissionError("Only admins can cancel orders")
        updated = self.order_model.cancel_order(order_id)
        if current_user:
            log_activity(
                current_user["user_id"],
                "CANCEL_ORDER",
                f"Cancelled order #{order_id}",
            )
        return updated

    def generate_receipt(self, order_id: int) -> dict:
        if not self._can("receipts:print"):
            raise PermissionError("Only staff users can generate customer receipts")
        order = self.order_model.get_order(order_id)
        if not order:
            raise ValueError("Order not found")
        path = self.pdf.generate_receipt(order, order["items"])
        current_user = self._current_user()
        receipt = self.receipt_model.create_receipt(
            order_id=order_id,
            receipt_number=f"RCPT-{order_id:06d}",
            pdf_path=str(path),
            total_paid=order["total_amount"],
            generated_by=current_user["user_id"] if current_user else None,
        )
        if current_user:
            log_activity(
                current_user["user_id"],
                "GENERATE_RECEIPT",
                f"Generated receipt for order #{order_id}",
            )
        return receipt
