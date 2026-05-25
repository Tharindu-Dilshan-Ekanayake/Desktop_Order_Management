from database.connection import database


VALID_ORDER_STATUSES = {"pending", "preparing", "ready", "completed", "cancelled"}


class OrderModel:
    def create_order(self, order_data: dict, items: list[dict]) -> dict:
        with database.transaction() as cur:
            cur.execute(
                """
                INSERT INTO orders
                    (customer_name, customer_phone, order_type, status, subtotal,
                     tax_rate, tax_amount, discount, total_amount, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
                """,
                (
                    order_data.get("customer_name") or "Walk-in Customer",
                    order_data.get("customer_phone") or "",
                    order_data.get("order_type", "dine_in"),
                    order_data.get("status", "pending"),
                    order_data["subtotal"],
                    order_data["tax_rate"],
                    order_data["tax_amount"],
                    order_data["discount"],
                    order_data["total_amount"],
                    order_data.get("created_by"),
                ),
            )
            order = dict(cur.fetchone())
            for item in items:
                cur.execute(
                    """
                    INSERT INTO order_items
                        (order_id, menu_item_id, item_name, quantity, unit_price, line_total)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        order["order_id"],
                        item.get("item_id"),
                        item["item_name"],
                        item["quantity"],
                        item["unit_price"],
                        item["line_total"],
                    ),
                )
            return order

    def list_orders(
        self,
        status: str | None = None,
        search: str = "",
        limit: int = 100,
    ) -> list[dict]:
        clauses = []
        params: list = []
        if status and status != "all":
            clauses.append("o.status = %s")
            params.append(status)
        if search:
            clauses.append(
                "(CAST(o.order_id AS TEXT) ILIKE %s OR o.customer_name ILIKE %s OR o.customer_phone ILIKE %s)"
            )
            params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        params.append(limit)
        return database.fetch_all(
            f"""
            SELECT o.*, u.username AS created_by_name,
                   COALESCE(SUM(oi.quantity), 0) AS item_count
            FROM orders o
            LEFT JOIN users u ON u.user_id = o.created_by
            LEFT JOIN order_items oi ON oi.order_id = o.order_id
            {where}
            GROUP BY o.order_id, u.username
            ORDER BY o.created_at DESC
            LIMIT %s
            """,
            tuple(params),
        )

    def get_order(self, order_id: int) -> dict | None:
        order = database.fetch_one(
            """
            SELECT o.*, u.username AS created_by_name
            FROM orders o
            LEFT JOIN users u ON u.user_id = o.created_by
            WHERE o.order_id = %s
            """,
            (order_id,),
        )
        if not order:
            return None
        order["items"] = database.fetch_all(
            """
            SELECT *
            FROM order_items
            WHERE order_id = %s
            ORDER BY order_item_id
            """,
            (order_id,),
        )
        return order

    def update_status(self, order_id: int, status: str) -> dict:
        if status not in VALID_ORDER_STATUSES:
            raise ValueError("Invalid order status")
        with database.transaction() as cur:
            cur.execute("SELECT * FROM orders WHERE order_id = %s FOR UPDATE", (order_id,))
            order = cur.fetchone()
            if not order:
                raise ValueError("Order not found")

            should_deduct = status == "completed" and not order["stock_deducted"]
            if should_deduct:
                from models.inventory_model import InventoryModel

                InventoryModel().deduct_for_order(order_id, cursor=cur)

            cur.execute(
                """
                UPDATE orders
                SET status = %s,
                    stock_deducted = CASE WHEN %s THEN TRUE ELSE stock_deducted END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE order_id = %s
                RETURNING *
                """,
                (status, should_deduct, order_id),
            )
            return dict(cur.fetchone())

    def cancel_order(self, order_id: int) -> dict:
        return self.update_status(order_id, "cancelled")

    def sales_summary(self) -> dict:
        return database.fetch_one(
            """
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(total_amount) FILTER (WHERE status = 'completed'), 0) AS total_revenue,
                COUNT(*) FILTER (WHERE status = 'pending') AS pending_orders,
                COUNT(*) FILTER (WHERE status = 'preparing') AS preparing_orders,
                COUNT(*) FILTER (WHERE status = 'ready') AS ready_orders,
                COUNT(*) FILTER (WHERE status = 'completed') AS completed_orders,
                COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled_orders
            FROM orders
            WHERE created_at::date = CURRENT_DATE
            """
        ) or {}

    def daily_sales(self, days: int = 7) -> list[dict]:
        return database.fetch_all(
            """
            SELECT day::date AS sale_date,
                   COALESCE(SUM(o.total_amount) FILTER (WHERE o.status = 'completed'), 0) AS revenue,
                   COUNT(o.order_id) FILTER (WHERE o.status = 'completed') AS completed_orders
            FROM generate_series(CURRENT_DATE - (%s::int - 1), CURRENT_DATE, '1 day') day
            LEFT JOIN orders o ON o.created_at::date = day::date
            GROUP BY day
            ORDER BY day
            """,
            (days,),
        )

    def order_statistics(self) -> list[dict]:
        return database.fetch_all(
            """
            SELECT status, COUNT(*) AS total_orders, COALESCE(SUM(total_amount), 0) AS amount
            FROM orders
            GROUP BY status
            ORDER BY status
            """
        )
