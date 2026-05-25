from database.connection import database


class MenuModel:
    def list_categories(self) -> list[dict]:
        return database.fetch_all(
            """
            SELECT c.*, COUNT(m.item_id) AS item_count
            FROM categories c
            LEFT JOIN menu_items m ON m.category_id = c.category_id
            GROUP BY c.category_id
            ORDER BY c.name
            """
        )

    def create_category(self, name: str, description: str = "") -> dict:
        return database.execute(
            """
            INSERT INTO categories (name, description)
            VALUES (%s, %s)
            RETURNING *
            """,
            (name, description),
            fetch_one=True,
        )

    def update_category(self, category_id: int, name: str, description: str = "") -> dict:
        return database.execute(
            """
            UPDATE categories
            SET name = %s, description = %s
            WHERE category_id = %s
            RETURNING *
            """,
            (name, description, category_id),
            fetch_one=True,
        )

    def delete_category(self, category_id: int) -> None:
        database.execute("DELETE FROM categories WHERE category_id = %s", (category_id,))

    def list_items(self, search: str = "", available_only: bool = False) -> list[dict]:
        params: list = []
        clauses = []
        if search:
            clauses.append("(m.name ILIKE %s OR c.name ILIKE %s)")
            params.extend([f"%{search}%", f"%{search}%"])
        if available_only:
            clauses.append("m.is_available = TRUE")

        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        return database.fetch_all(
            f"""
            SELECT m.*, c.name AS category_name,
                   COALESCE(i.quantity, 0) AS stock_quantity,
                   COALESCE(i.low_stock_threshold, 0) AS low_stock_threshold
            FROM menu_items m
            LEFT JOIN categories c ON c.category_id = m.category_id
            LEFT JOIN inventory i ON i.menu_item_id = m.item_id
            {where}
            ORDER BY c.name NULLS LAST, m.name
            """,
            tuple(params),
        )

    def get_item(self, item_id: int) -> dict | None:
        return database.fetch_one(
            """
            SELECT m.*, c.name AS category_name
            FROM menu_items m
            LEFT JOIN categories c ON c.category_id = m.category_id
            WHERE m.item_id = %s
            """,
            (item_id,),
        )

    def create_item(self, data: dict) -> dict:
        return database.execute(
            """
            INSERT INTO menu_items
                (category_id, name, description, price, image_path, is_available,
                 preparation_time_minutes)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                data.get("category_id"),
                data["name"],
                data.get("description", ""),
                data["price"],
                data.get("image_path"),
                data.get("is_available", True),
                data.get("preparation_time_minutes", 10),
            ),
            fetch_one=True,
        )

    def update_item(self, item_id: int, data: dict) -> dict:
        return database.execute(
            """
            UPDATE menu_items
            SET category_id = %s,
                name = %s,
                description = %s,
                price = %s,
                image_path = %s,
                is_available = %s,
                preparation_time_minutes = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE item_id = %s
            RETURNING *
            """,
            (
                data.get("category_id"),
                data["name"],
                data.get("description", ""),
                data["price"],
                data.get("image_path"),
                data.get("is_available", True),
                data.get("preparation_time_minutes", 10),
                item_id,
            ),
            fetch_one=True,
        )

    def delete_item(self, item_id: int) -> None:
        database.execute("DELETE FROM menu_items WHERE item_id = %s", (item_id,))

    def set_availability(self, item_id: int, available: bool) -> None:
        database.execute(
            """
            UPDATE menu_items
            SET is_available = %s, updated_at = CURRENT_TIMESTAMP
            WHERE item_id = %s
            """,
            (available, item_id),
        )

    def top_selling(self, limit: int = 8) -> list[dict]:
        return database.fetch_all(
            """
            SELECT oi.item_name, SUM(oi.quantity) AS total_sold,
                   SUM(oi.line_total) AS revenue
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            WHERE o.status = 'completed'
            GROUP BY oi.item_name
            ORDER BY total_sold DESC
            LIMIT %s
            """,
            (limit,),
        )

