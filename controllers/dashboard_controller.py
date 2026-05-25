from database.connection import database
from models.inventory_model import InventoryModel
from models.menu_model import MenuModel
from models.order_model import OrderModel
from services.notification_service import NotificationService


class DashboardController:
    def __init__(self) -> None:
        self.orders = OrderModel()
        self.menu = MenuModel()
        self.inventory = InventoryModel()
        self.notifications = NotificationService()

    def summary(self) -> dict:
        data = self.orders.sales_summary()
        low_stock = self.inventory.low_stock()
        return {
            "total_orders": data.get("total_orders", 0),
            "total_revenue": data.get("total_revenue", 0),
            "pending_orders": data.get("pending_orders", 0),
            "preparing_orders": data.get("preparing_orders", 0),
            "ready_orders": data.get("ready_orders", 0),
            "completed_orders": data.get("completed_orders", 0),
            "cancelled_orders": data.get("cancelled_orders", 0),
            "low_stock_count": len(low_stock),
        }

    def daily_sales(self, days: int = 7) -> list[dict]:
        return self.orders.daily_sales(days)

    def top_selling(self, limit: int = 8) -> list[dict]:
        return self.menu.top_selling(limit)

    def low_stock_alerts(self) -> list[dict]:
        return self.inventory.low_stock()

    def recent_activities(self, limit: int = 20) -> list[dict]:
        return database.fetch_all(
            """
            SELECT a.*, u.username
            FROM activity_logs a
            LEFT JOIN users u ON u.user_id = a.user_id
            ORDER BY a.created_at DESC
            LIMIT %s
            """,
            (limit,),
        )

    def recent_notifications(self, user_id: int | None = None) -> list[dict]:
        return self.notifications.list_recent(user_id=user_id, limit=20)
