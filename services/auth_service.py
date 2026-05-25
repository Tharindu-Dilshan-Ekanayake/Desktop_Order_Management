from dataclasses import dataclass
from datetime import datetime, timedelta

import bcrypt

from database.config import settings
from models.user_model import UserModel
from services.notification_service import log_activity
from utils.validators import clean_text, validate_password, validate_username


ROLE_PERMISSIONS = {
    "admin": {
        "dashboard",
        "orders:read",
        "orders:cancel",
        "menu:manage",
        "inventory:manage",
        "reports:view",
        "reports:export",
        "users:manage",
        "logs:view",
        "backup:manage",
        "settings:manage",
    },
    "staff": {
        "orders:create",
        "orders:read",
        "orders:update",
        "billing:manage",
        "menu:read",
        "receipts:print",
    },
    "kitchen_staff": {
        "orders:read",
        "orders:update_kitchen",
        "kitchen:view",
    },
}


@dataclass
class Session:
    user: dict
    started_at: datetime
    expires_at: datetime

    def is_expired(self) -> bool:
        return datetime.now() >= self.expires_at

    def refresh(self) -> None:
        self.expires_at = datetime.now() + timedelta(
            minutes=settings.session_timeout_minutes
        )


class AuthService:
    def __init__(self, user_model: UserModel | None = None) -> None:
        self.user_model = user_model or UserModel()
        self.session: Session | None = None

    def login(self, username: str, password: str) -> dict:
        username = clean_text(username, 40)
        validate_username(username)
        validate_password(password)

        user = self.user_model.get_by_username(username)
        if not user or not user.get("is_active", True):
            raise ValueError("Invalid username or password")

        stored_hash = str(user["password_hash"]).encode("utf-8")
        if not bcrypt.checkpw(password.encode("utf-8"), stored_hash):
            raise ValueError("Invalid username or password")

        self.user_model.update_last_login(user["user_id"])
        user.pop("password_hash", None)
        now = datetime.now()
        self.session = Session(
            user=user,
            started_at=now,
            expires_at=now + timedelta(minutes=settings.session_timeout_minutes),
        )
        log_activity(user["user_id"], "LOGIN", f"{user['username']} signed in")
        return user

    def logout(self) -> None:
        if self.session:
            log_activity(
                self.session.user["user_id"],
                "LOGOUT",
                f"{self.session.user['username']} signed out",
            )
        self.session = None

    def require_session(self) -> Session:
        if self.session is None or self.session.is_expired():
            self.session = None
            raise PermissionError("Session expired. Please log in again.")
        self.session.refresh()
        return self.session

    def can(self, permission: str) -> bool:
        session = self.require_session()
        return permission in ROLE_PERMISSIONS.get(session.user["role"], set())

    def hash_password(self, password: str) -> str:
        validate_password(password)
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
