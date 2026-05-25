from models.user_model import UserModel
from services.auth_service import AuthService
from services.notification_service import log_activity
from utils.validators import (
    clean_text,
    validate_email,
    validate_password,
    validate_username,
)


VALID_ROLES = {"admin", "staff", "kitchen_staff"}


class AuthController:
    def __init__(self) -> None:
        self.service = AuthService()
        self.user_model = UserModel()

    def login(self, username: str, password: str) -> dict:
        return self.service.login(username, password)

    def logout(self) -> None:
        self.service.logout()

    def current_user(self) -> dict | None:
        if self.service.session and not self.service.session.is_expired():
            return self.service.session.user
        return None

    def require_user(self) -> dict:
        return self.service.require_session().user

    def can(self, permission: str) -> bool:
        try:
            return self.service.can(permission)
        except PermissionError:
            return False

    def _require_permission(self, permission: str) -> None:
        if not self.can(permission):
            raise PermissionError("You do not have permission for this action")

    def list_users(self) -> list[dict]:
        self._require_permission("users:manage")
        return self.user_model.list_users()

    def create_user(self, data: dict) -> dict:
        self._require_permission("users:manage")
        username = clean_text(data.get("username"), 40)
        email = clean_text(data.get("email"), 120)
        password = data.get("password", "")
        role = data.get("role", "staff")
        if role not in VALID_ROLES:
            raise ValueError("Invalid role")
        validate_username(username)
        validate_email(email)
        validate_password(password)

        user = self.user_model.create_user(
            username=username,
            email=email,
            password_hash=self.service.hash_password(password),
            role=role,
            is_active=bool(data.get("is_active", True)),
        )
        actor = self.require_user()
        log_activity(actor["user_id"], "CREATE_USER", f"Created user {username}")
        return user

    def update_user(self, user_id: int, data: dict) -> dict:
        self._require_permission("users:manage")
        username = clean_text(data.get("username"), 40)
        email = clean_text(data.get("email"), 120)
        role = data.get("role", "staff")
        if role not in VALID_ROLES:
            raise ValueError("Invalid role")
        validate_username(username)
        validate_email(email)
        user = self.user_model.update_user(
            user_id=user_id,
            username=username,
            email=email,
            role=role,
            is_active=bool(data.get("is_active", True)),
        )
        actor = self.require_user()
        log_activity(actor["user_id"], "UPDATE_USER", f"Updated user {username}")
        return user

    def delete_user(self, user_id: int) -> None:
        self._require_permission("users:manage")
        actor = self.require_user()
        if actor["user_id"] == user_id:
            raise ValueError("You cannot delete your own account while signed in")
        self.user_model.delete_user(user_id)
        log_activity(actor["user_id"], "DELETE_USER", f"Deleted user #{user_id}")

