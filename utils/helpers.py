from datetime import datetime
from decimal import Decimal
from pathlib import Path
import shutil


def money(value) -> str:
    amount = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    return f"${amount:,.2f}"


def percent(value) -> str:
    return f"{float(value or 0) * 100:.1f}%"


def timestamp_slug() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def ensure_dir(path: str | Path) -> Path:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def copy_menu_image(source_path: str | None, assets_dir: Path) -> str | None:
    if not source_path:
        return None
    source = Path(source_path)
    if not source.exists():
        return None
    images_dir = ensure_dir(assets_dir / "images" / "menu")
    target = images_dir / f"{timestamp_slug()}_{source.name}"
    shutil.copy2(source, target)
    return str(target)

