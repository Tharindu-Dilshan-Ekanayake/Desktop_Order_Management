import re
from decimal import Decimal, InvalidOperation


EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,40}$")
PHONE_PATTERN = re.compile(r"^[0-9+() -]{7,20}$")


def required(value: str, field_name: str) -> None:
    if not str(value or "").strip():
        raise ValueError(f"{field_name} is required")


def validate_email(email: str) -> None:
    required(email, "Email")
    if not EMAIL_PATTERN.match(email):
        raise ValueError("Enter a valid email address")


def validate_username(username: str) -> None:
    required(username, "Username")
    if not USERNAME_PATTERN.match(username):
        raise ValueError(
            "Username must be 3-40 characters and contain only letters, numbers, dots, dashes, or underscores"
        )


def validate_password(password: str) -> None:
    required(password, "Password")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")


def validate_phone(phone: str) -> None:
    if phone and not PHONE_PATTERN.match(phone):
        raise ValueError("Enter a valid phone number")


def parse_money(value: str | float | int, field_name: str = "Amount") -> Decimal:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number") from exc
    if amount < 0:
        raise ValueError(f"{field_name} cannot be negative")
    return amount.quantize(Decimal("0.01"))


def parse_int(value: str | int, field_name: str = "Value", minimum: int = 0) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a whole number") from exc
    if number < minimum:
        raise ValueError(f"{field_name} must be at least {minimum}")
    return number


def clean_text(value: str | None, max_length: int | None = None) -> str:
    text = str(value or "").strip()
    if max_length is not None:
        text = text[:max_length]
    return text

