from database.connection import database


class ReceiptModel:
    def create_receipt(
        self,
        order_id: int,
        receipt_number: str,
        pdf_path: str,
        total_paid,
        generated_by: int | None,
    ) -> dict:
        return database.execute(
            """
            INSERT INTO receipts
                (order_id, receipt_number, pdf_path, total_paid, generated_by)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (order_id)
            DO UPDATE SET
                receipt_number = EXCLUDED.receipt_number,
                pdf_path = EXCLUDED.pdf_path,
                total_paid = EXCLUDED.total_paid,
                generated_by = EXCLUDED.generated_by,
                generated_at = CURRENT_TIMESTAMP
            RETURNING *
            """,
            (order_id, receipt_number, pdf_path, total_paid, generated_by),
            fetch_one=True,
        )

    def get_by_order(self, order_id: int) -> dict | None:
        return database.fetch_one(
            "SELECT * FROM receipts WHERE order_id = %s",
            (order_id,),
        )

    def list_recent(self, limit: int = 50) -> list[dict]:
        return database.fetch_all(
            """
            SELECT r.*, o.customer_name
            FROM receipts r
            JOIN orders o ON o.order_id = r.order_id
            ORDER BY r.generated_at DESC
            LIMIT %s
            """,
            (limit,),
        )

