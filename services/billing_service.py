from decimal import Decimal, ROUND_HALF_UP

from database.config import settings


class BillingService:
    def __init__(self, tax_rate: float | None = None) -> None:
        self.tax_rate = Decimal(str(self._load_tax_rate() if tax_rate is None else tax_rate))

    @staticmethod
    def _load_tax_rate():
        try:
            from database.connection import database

            row = database.fetch_one(
                "SELECT setting_value FROM system_settings WHERE setting_key = %s",
                ("tax_rate",),
            )
            return row["setting_value"] if row else settings.tax_rate
        except Exception:
            return settings.tax_rate

    @staticmethod
    def money(value) -> Decimal:
        return Decimal(str(value or 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate(self, items: list[dict], discount=0) -> dict:
        subtotal = sum(
            self.money(item["unit_price"]) * int(item["quantity"]) for item in items
        )
        discount_amount = min(self.money(discount), subtotal)
        taxable = subtotal - discount_amount
        tax_amount = self.money(taxable * self.tax_rate)
        total = self.money(taxable + tax_amount)
        return {
            "subtotal": self.money(subtotal),
            "tax_rate": self.tax_rate,
            "tax_amount": tax_amount,
            "discount": discount_amount,
            "total_amount": total,
        }
