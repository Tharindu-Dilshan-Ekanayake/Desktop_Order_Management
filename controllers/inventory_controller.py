from models.inventory_model import InventoryModel
from services.notification_service import NotificationService, log_activity
from utils.validators import clean_text, parse_money, required


class InventoryController:
    def __init__(self, auth_controller=None) -> None:
        self.auth = auth_controller
        self.model = InventoryModel()
        self.notifications = NotificationService()

    def _actor_id(self) -> int | None:
        user = self.auth.current_user() if self.auth else None
        return user["user_id"] if user else None

    def _require_manage(self) -> None:
        if self.auth and not self.auth.can("inventory:manage"):
            raise PermissionError("You do not have permission to manage inventory")

    def list_inventory(self, search: str = "", low_only: bool = False) -> list[dict]:
        return self.model.list_inventory(clean_text(search), low_only=low_only)

    def save_stock(self, data: dict, inventory_id: int | None = None) -> dict:
        self._require_manage()
        item_name = clean_text(data.get("item_name"), 120)
        required(item_name, "Inventory item name")
        stock_data = {
            "menu_item_id": data.get("menu_item_id"),
            "item_name": item_name,
            "quantity": parse_money(data.get("quantity") or 0, "Quantity"),
            "unit": clean_text(data.get("unit"), 25) or "pcs",
            "low_stock_threshold": parse_money(
                data.get("low_stock_threshold") or 5,
                "Low stock threshold",
            ),
        }
        if inventory_id:
            stock = self.model.update_stock(inventory_id, stock_data)
            action = "UPDATE_STOCK"
        else:
            stock = self.model.create_stock(stock_data)
            action = "CREATE_STOCK"
        log_activity(self._actor_id(), action, f"Saved stock {item_name}")
        if stock["quantity"] <= stock["low_stock_threshold"]:
            self.notifications.create(
                "Low stock warning",
                f"{stock['item_name']} is at {stock['quantity']} {stock['unit']}.",
            )
        return stock

    def adjust_stock(self, inventory_id: int, delta: float) -> None:
        self._require_manage()
        self.model.adjust_stock(inventory_id, delta)
        log_activity(self._actor_id(), "ADJUST_STOCK", f"Adjusted stock #{inventory_id} by {delta}")

    def delete_stock(self, inventory_id: int) -> None:
        self._require_manage()
        self.model.delete_stock(inventory_id)
        log_activity(self._actor_id(), "DELETE_STOCK", f"Deleted stock #{inventory_id}")

    def low_stock(self) -> list[dict]:
        return self.model.low_stock()
