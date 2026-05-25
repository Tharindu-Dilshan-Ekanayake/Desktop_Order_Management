from database.connection import database
from services.notification_service import log_activity
from utils.validators import clean_text, parse_money, required


class SettingsController:
    def __init__(self, auth_controller=None) -> None:
        self.auth = auth_controller

    def _actor_id(self) -> int | None:
        user = self.auth.current_user() if self.auth else None
        return user["user_id"] if user else None

    def _require_manage(self) -> None:
        if self.auth and not self.auth.can("settings:manage"):
            raise PermissionError("You do not have permission to manage system settings")

    def list_settings(self) -> list[dict]:
        self._require_manage()
        return database.fetch_all(
            """
            SELECT setting_key, setting_value, description, updated_at
            FROM system_settings
            ORDER BY setting_key
            """
        )

    def get_setting(self, key: str, default: str = "") -> str:
        row = database.fetch_one(
            "SELECT setting_value FROM system_settings WHERE setting_key = %s",
            (key,),
        )
        return row["setting_value"] if row else default

    def save_setting(self, key: str, value: str, description: str = "") -> dict:
        self._require_manage()
        key = clean_text(key, 80)
        value = clean_text(value, 120)
        description = clean_text(description)
        required(key, "Setting key")
        required(value, "Setting value")
        row = database.execute(
            """
            INSERT INTO system_settings (setting_key, setting_value, description)
            VALUES (%s, %s, %s)
            ON CONFLICT (setting_key)
            DO UPDATE SET
                setting_value = EXCLUDED.setting_value,
                description = EXCLUDED.description,
                updated_at = CURRENT_TIMESTAMP
            RETURNING setting_key, setting_value, description, updated_at
            """,
            (key, value, description),
            fetch_one=True,
        )
        log_activity(self._actor_id(), "UPDATE_SETTING", f"Updated {key}")
        return row

    def save_tax_and_currency(self, tax_rate: str, currency: str) -> None:
        tax = parse_money(tax_rate, "Tax rate")
        if tax > 1:
            raise ValueError("Tax rate must be a decimal such as 0.08 for 8%")
        self.save_setting("tax_rate", str(tax), "Default tax rate used by billing calculations")
        self.save_setting("currency", clean_text(currency, 12) or "USD", "Display currency")

