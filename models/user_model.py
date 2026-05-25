from database.connection import database


class UserModel:
    def get_by_username(self, username: str) -> dict | None:
        return database.fetch_one(
            """
            SELECT user_id, username, email, password_hash, role, is_active,
                   created_at, last_login
            FROM users
            WHERE username = %s
            """,
            (username,),
        )

    def get_by_id(self, user_id: int) -> dict | None:
        return database.fetch_one(
            """
            SELECT user_id, username, email, role, is_active, created_at, last_login
            FROM users
            WHERE user_id = %s
            """,
            (user_id,),
        )

    def list_users(self) -> list[dict]:
        return database.fetch_all(
            """
            SELECT user_id, username, email, role, is_active, created_at, last_login
            FROM users
            ORDER BY created_at DESC
            """
        )

    def create_user(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: str,
        is_active: bool = True,
    ) -> dict:
        return database.execute(
            """
            INSERT INTO users (username, email, password_hash, role, is_active)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING user_id, username, email, role, is_active, created_at, last_login
            """,
            (username, email, password_hash, role, is_active),
            fetch_one=True,
        )

    def update_user(
        self,
        user_id: int,
        username: str,
        email: str,
        role: str,
        is_active: bool,
    ) -> dict:
        return database.execute(
            """
            UPDATE users
            SET username = %s, email = %s, role = %s, is_active = %s
            WHERE user_id = %s
            RETURNING user_id, username, email, role, is_active, created_at, last_login
            """,
            (username, email, role, is_active, user_id),
            fetch_one=True,
        )

    def set_password(self, user_id: int, password_hash: str) -> None:
        database.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s",
            (password_hash, user_id),
        )

    def delete_user(self, user_id: int) -> None:
        database.execute("DELETE FROM users WHERE user_id = %s", (user_id,))

    def update_last_login(self, user_id: int) -> None:
        database.execute(
            "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE user_id = %s",
            (user_id,),
        )

