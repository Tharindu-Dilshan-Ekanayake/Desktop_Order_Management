from database.config import settings
from models.menu_model import MenuModel
from services.notification_service import log_activity
from utils.helpers import copy_menu_image
from utils.validators import clean_text, parse_int, parse_money, required


class MenuController:
    def __init__(self, auth_controller=None) -> None:
        self.auth = auth_controller
        self.model = MenuModel()

    def _actor_id(self) -> int | None:
        user = self.auth.current_user() if self.auth else None
        return user["user_id"] if user else None

    def _require_manage(self) -> None:
        if self.auth and not self.auth.can("menu:manage"):
            raise PermissionError("You do not have permission to manage menu items")

    def list_categories(self) -> list[dict]:
        return self.model.list_categories()

    def create_category(self, name: str, description: str = "") -> dict:
        self._require_manage()
        name = clean_text(name, 80)
        required(name, "Category name")
        category = self.model.create_category(name, clean_text(description))
        log_activity(self._actor_id(), "CREATE_CATEGORY", f"Created category {name}")
        return category

    def update_category(self, category_id: int, name: str, description: str = "") -> dict:
        self._require_manage()
        name = clean_text(name, 80)
        required(name, "Category name")
        category = self.model.update_category(category_id, name, clean_text(description))
        log_activity(self._actor_id(), "UPDATE_CATEGORY", f"Updated category {name}")
        return category

    def delete_category(self, category_id: int) -> None:
        self._require_manage()
        self.model.delete_category(category_id)
        log_activity(self._actor_id(), "DELETE_CATEGORY", f"Deleted category #{category_id}")

    def list_items(self, search: str = "", available_only: bool = False) -> list[dict]:
        return self.model.list_items(clean_text(search), available_only=available_only)

    def save_item(self, data: dict, item_id: int | None = None) -> dict:
        self._require_manage()
        image_path = data.get("image_path")
        if data.get("copy_image", False):
            image_path = copy_menu_image(image_path, settings.assets_dir)

        item_data = {
            "category_id": data.get("category_id"),
            "name": clean_text(data.get("name"), 120),
            "description": clean_text(data.get("description")),
            "price": parse_money(data.get("price"), "Price"),
            "image_path": image_path,
            "is_available": bool(data.get("is_available", True)),
            "preparation_time_minutes": parse_int(
                data.get("preparation_time_minutes") or 10,
                "Preparation time",
                minimum=0,
            ),
        }
        required(item_data["name"], "Food name")

        if item_id:
            item = self.model.update_item(item_id, item_data)
            log_activity(self._actor_id(), "UPDATE_MENU_ITEM", f"Updated {item_data['name']}")
        else:
            item = self.model.create_item(item_data)
            log_activity(self._actor_id(), "CREATE_MENU_ITEM", f"Created {item_data['name']}")
        return item

    def delete_item(self, item_id: int) -> None:
        self._require_manage()
        self.model.delete_item(item_id)
        log_activity(self._actor_id(), "DELETE_MENU_ITEM", f"Deleted menu item #{item_id}")

    def set_availability(self, item_id: int, available: bool) -> None:
        self._require_manage()
        self.model.set_availability(item_id, available)
        log_activity(
            self._actor_id(),
            "TOGGLE_MENU_ITEM",
            f"Menu item #{item_id} availability set to {available}",
        )
