from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "Restaurant Admin Terminal")
    db_host: str = os.getenv("DB_HOST", "localhost")
    db_port: int = int(os.getenv("DB_PORT", "5432"))
    db_name: str = os.getenv("DB_DATABASE") or os.getenv("DB_NAME", "restaurant_admin")
    db_user: str = os.getenv("DB_USERNAME") or os.getenv("DB_USER", "postgres")
    db_password: str = os.getenv("DB_PASSWORD", "postgres")
    tax_rate: float = float(os.getenv("TAX_RATE", "0.08"))
    session_timeout_minutes: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", "60"))
    backup_dir: Path = BASE_DIR / os.getenv("BACKUP_DIR", "backups")
    reports_dir: Path = BASE_DIR / os.getenv("REPORTS_DIR", "reports")
    assets_dir: Path = BASE_DIR / "assets"
    logs_dir: Path = BASE_DIR / "logs"

    @property
    def dsn(self) -> dict:
        return {
            "host": self.db_host,
            "port": self.db_port,
            "dbname": self.db_name,
            "user": self.db_user,
            "password": self.db_password,
        }


settings = Settings()
