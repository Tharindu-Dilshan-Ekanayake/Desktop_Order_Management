from datetime import date
from pathlib import Path
import os
import subprocess

from database.config import settings
from database.connection import database
from services.notification_service import log_activity
from services.pdf_service import PDFService
from utils.helpers import ensure_dir, money, timestamp_slug


class ReportController:
    def __init__(self, auth_controller=None) -> None:
        self.auth = auth_controller
        self.pdf = PDFService()

    def _actor_id(self) -> int | None:
        user = self.auth.current_user() if self.auth else None
        return user["user_id"] if user else None

    def daily_sales_report(self, report_date: date | None = None) -> dict:
        report_date = report_date or date.today()
        report = database.execute(
            """
            INSERT INTO daily_reports
                (report_date, total_orders, completed_orders, cancelled_orders, total_revenue)
            SELECT %s,
                   COUNT(*),
                   COUNT(*) FILTER (WHERE status = 'completed'),
                   COUNT(*) FILTER (WHERE status = 'cancelled'),
                   COALESCE(SUM(total_amount) FILTER (WHERE status = 'completed'), 0)
            FROM orders
            WHERE created_at::date = %s
            ON CONFLICT (report_date)
            DO UPDATE SET
                total_orders = EXCLUDED.total_orders,
                completed_orders = EXCLUDED.completed_orders,
                cancelled_orders = EXCLUDED.cancelled_orders,
                total_revenue = EXCLUDED.total_revenue,
                generated_at = CURRENT_TIMESTAMP
            RETURNING *
            """,
            (report_date, report_date),
            fetch_one=True,
        )
        log_activity(self._actor_id(), "GENERATE_DAILY_REPORT", str(report_date))
        return report

    def monthly_sales(self, year: int, month: int) -> list[dict]:
        return database.fetch_all(
            """
            SELECT created_at::date AS sale_date,
                   COUNT(*) AS total_orders,
                   COUNT(*) FILTER (WHERE status = 'completed') AS completed_orders,
                   COALESCE(SUM(total_amount) FILTER (WHERE status = 'completed'), 0) AS revenue
            FROM orders
            WHERE EXTRACT(YEAR FROM created_at) = %s
              AND EXTRACT(MONTH FROM created_at) = %s
            GROUP BY created_at::date
            ORDER BY sale_date
            """,
            (year, month),
        )

    def revenue_report(self) -> list[dict]:
        return database.fetch_all(
            """
            SELECT DATE_TRUNC('month', created_at)::date AS month,
                   COUNT(*) FILTER (WHERE status = 'completed') AS completed_orders,
                   COALESCE(SUM(total_amount) FILTER (WHERE status = 'completed'), 0) AS revenue
            FROM orders
            GROUP BY DATE_TRUNC('month', created_at)
            ORDER BY month DESC
            """
        )

    def most_sold_items(self, limit: int = 20) -> list[dict]:
        return database.fetch_all(
            """
            SELECT oi.item_name,
                   SUM(oi.quantity) AS quantity_sold,
                   COALESCE(SUM(oi.line_total), 0) AS revenue
            FROM order_items oi
            JOIN orders o ON o.order_id = oi.order_id
            WHERE o.status = 'completed'
            GROUP BY oi.item_name
            ORDER BY quantity_sold DESC
            LIMIT %s
            """,
            (limit,),
        )

    def inventory_report(self) -> list[dict]:
        return database.fetch_all(
            """
            SELECT item_name, quantity, unit, low_stock_threshold,
                   CASE WHEN quantity <= low_stock_threshold THEN 'LOW' ELSE 'OK' END AS status
            FROM inventory
            ORDER BY status, item_name
            """
        )

    def export_sales_pdf(self) -> Path:
        rows = [["Date", "Total Orders", "Completed", "Revenue"]]
        today_report = self.daily_sales_report()
        rows.append(
            [
                str(today_report["report_date"]),
                str(today_report["total_orders"]),
                str(today_report["completed_orders"]),
                money(today_report["total_revenue"]),
            ]
        )
        path = self.pdf.generate_report("Daily Sales Report", rows, "daily_sales")
        log_activity(self._actor_id(), "EXPORT_SALES_PDF", str(path))
        return path

    def export_inventory_pdf(self) -> Path:
        rows = [["Item", "Quantity", "Unit", "Threshold", "Status"]]
        for item in self.inventory_report():
            rows.append(
                [
                    item["item_name"],
                    str(item["quantity"]),
                    item["unit"],
                    str(item["low_stock_threshold"]),
                    item["status"],
                ]
            )
        path = self.pdf.generate_report("Inventory Report", rows, "inventory")
        log_activity(self._actor_id(), "EXPORT_INVENTORY_PDF", str(path))
        return path

    def backup_database(self) -> Path:
        ensure_dir(settings.backup_dir)
        path = settings.backup_dir / f"{settings.db_name}_{timestamp_slug()}.backup"
        env = os.environ.copy()
        env["PGPASSWORD"] = settings.db_password
        command = [
            "pg_dump",
            "-h",
            settings.db_host,
            "-p",
            str(settings.db_port),
            "-U",
            settings.db_user,
            "-F",
            "c",
            "-f",
            str(path),
            settings.db_name,
        ]
        subprocess.run(command, env=env, check=True, capture_output=True, text=True)
        log_activity(self._actor_id(), "BACKUP_DATABASE", str(path))
        return path

    def restore_database(self, backup_path: str | Path) -> None:
        path = Path(backup_path)
        if not path.exists():
            raise FileNotFoundError("Backup file not found")
        env = os.environ.copy()
        env["PGPASSWORD"] = settings.db_password
        command = [
            "pg_restore",
            "-h",
            settings.db_host,
            "-p",
            str(settings.db_port),
            "-U",
            settings.db_user,
            "-d",
            settings.db_name,
            "--clean",
            "--if-exists",
            str(path),
        ]
        actor_id = self._actor_id()
        database.close()
        try:
            subprocess.run(command, env=env, check=True, capture_output=True, text=True)
        finally:
            database.connect()
        log_activity(actor_id, "RESTORE_DATABASE", str(path))
