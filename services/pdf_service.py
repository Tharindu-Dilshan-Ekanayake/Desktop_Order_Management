from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from database.config import settings
from utils.helpers import ensure_dir, money, timestamp_slug


class PDFService:
    def __init__(self) -> None:
        ensure_dir(settings.reports_dir)

    def generate_receipt(self, order: dict, items: list[dict]) -> Path:
        filename = f"receipt_order_{order['order_id']}_{timestamp_slug()}.pdf"
        path = settings.reports_dir / filename
        doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=36, leftMargin=36)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(settings.app_name, styles["Title"]),
            Paragraph(f"Receipt #{order['order_id']}", styles["Heading2"]),
            Paragraph(f"Customer: {order.get('customer_name') or 'Walk-in Customer'}", styles["Normal"]),
            Paragraph(f"Status: {order.get('status', '').title()}", styles["Normal"]),
            Spacer(1, 12),
        ]

        rows = [["Item", "Qty", "Unit", "Line Total"]]
        for item in items:
            rows.append(
                [
                    item["item_name"],
                    str(item["quantity"]),
                    money(item["unit_price"]),
                    money(item["line_total"]),
                ]
            )

        rows.extend(
            [
                ["", "", "Subtotal", money(order["subtotal"])],
                ["", "", "Discount", money(order["discount"])],
                ["", "", "Tax", money(order["tax_amount"])],
                ["", "", "Total", money(order["total_amount"])],
            ]
        )
        table = Table(rows, colWidths=[240, 60, 90, 90])
        table.setStyle(self._table_style())
        elements.append(table)
        doc.build(elements)
        return path

    def generate_report(self, title: str, rows: list[list], filename_prefix: str) -> Path:
        filename = f"{filename_prefix}_{timestamp_slug()}.pdf"
        path = settings.reports_dir / filename
        doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=36, leftMargin=36)
        styles = getSampleStyleSheet()
        elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
        table = Table(rows, repeatRows=1)
        table.setStyle(self._table_style())
        elements.append(table)
        doc.build(elements)
        return path

    @staticmethod
    def _table_style() -> TableStyle:
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
            ]
        )

