from database.connection import database


class NotificationService:
    def create(self, title: str, message: str, user_id: int | None = None) -> None:
        database.execute(
            """
            INSERT INTO notifications (user_id, title, message)
            VALUES (%s, %s, %s)
            """,
            (user_id, title, message),
        )

    def list_recent(self, user_id: int | None = None, limit: int = 20) -> list[dict]:
        if user_id:
            return database.fetch_all(
                """
                SELECT * FROM notifications
                WHERE user_id = %s OR user_id IS NULL
                ORDER BY created_at DESC
                LIMIT %s
                """,
                (user_id, limit),
            )
        return database.fetch_all(
            """
            SELECT * FROM notifications
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )

    def mark_read(self, notification_id: int) -> None:
        database.execute(
            "UPDATE notifications SET is_read = TRUE WHERE notification_id = %s",
            (notification_id,),
        )


def log_activity(user_id: int | None, action: str, details: str = "") -> None:
    database.execute(
        """
        INSERT INTO activity_logs (user_id, action, details)
        VALUES (%s, %s, %s)
        """,
        (user_id, action, details),
    )

