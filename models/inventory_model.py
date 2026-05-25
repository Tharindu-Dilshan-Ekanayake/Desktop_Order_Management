from database.connection import database


class InventoryModel:
    def list_inventory(self, search: str = "", low_only: bool = False) -> list[dict]:
        clauses = []
        params: list = []
        if search:
            clauses.append("(i.item_name ILIKE %s OR m.name ILIKE %s)")
            params.extend([f"%{search}%", f"%{search}%"])
        if low_only:
            clauses.append("i.quantity <= i.low_stock_threshold")

        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        return database.fetch_all(
            f"""
            SELECT i.*, m.name AS menu_item_name,
                   CASE WHEN i.quantity <= i.low_stock_threshold THEN TRUE ELSE FALSE END AS is_low_stock
            FROM inventory i
            LEFT JOIN menu_items m ON m.item_id = i.menu_item_id
            {where}
            ORDER BY is_low_stock DESC, i.item_name
            """,
            tuple(params),
        )

    def create_stock(self, data: dict) -> dict:
        return database.execute(
            """
            INSERT INTO inventory
                (menu_item_id, item_name, quantity, unit, low_stock_threshold)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (menu_item_id)
            DO UPDATE SET
                item_name = EXCLUDED.item_name,
                quantity = EXCLUDED.quantity,
                unit = EXCLUDED.unit,
                low_stock_threshold = EXCLUDED.low_stock_threshold,
                updated_at = CURRENT_TIMESTAMP
            RETURNING *
            """,
            (
                data.get("menu_item_id"),
                data["item_name"],
                data["quantity"],
                data.get("unit", "pcs"),
                data.get("low_stock_threshold", 5),
            ),
            fetch_one=True,
        )

    def update_stock(self, inventory_id: int, data: dict) -> dict:
        return database.execute(
            """
            UPDATE inventory
            SET menu_item_id = %s,
                item_name = %s,
                quantity = %s,
                unit = %s,
                low_stock_threshold = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE inventory_id = %s
            RETURNING *
            """,
            (
                data.get("menu_item_id"),
                data["item_name"],
                data["quantity"],
                data.get("unit", "pcs"),
                data.get("low_stock_threshold", 5),
                inventory_id,
            ),
            fetch_one=True,
        )

    def adjust_stock(self, inventory_id: int, delta: float) -> None:
        database.execute(
            """
            UPDATE inventory
            SET quantity = GREATEST(quantity + %s, 0),
                updated_at = CURRENT_TIMESTAMP
            WHERE inventory_id = %s
            """,
            (delta, inventory_id),
        )

    def delete_stock(self, inventory_id: int) -> None:
        database.execute("DELETE FROM inventory WHERE inventory_id = %s", (inventory_id,))

    def low_stock(self) -> list[dict]:
        return self.list_inventory(low_only=True)

    def deduct_for_order(self, order_id: int, cursor=None) -> None:
        query = """
            UPDATE inventory i
            SET quantity = GREATEST(i.quantity - ordered.total_quantity, 0),
                updated_at = CURRENT_TIMESTAMP
            FROM (
                SELECT menu_item_id, SUM(quantity)::numeric AS total_quantity
                FROM order_items
                WHERE order_id = %s AND menu_item_id IS NOT NULL
                GROUP BY menu_item_id
            ) ordered
            WHERE i.menu_item_id = ordered.menu_item_id
        """
        if cursor is not None:
            cursor.execute(query, (order_id,))
        else:
            database.execute(query, (order_id,))
