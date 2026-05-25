# Restaurant Management and Online Food Ordering Admin Terminal

A desktop restaurant management system for administrators, staff, and kitchen staff. It uses Python, CustomTkinter, PostgreSQL, psycopg2, bcrypt password hashing, and ReportLab PDF export.

## Features

- Secure login with bcrypt password verification
- Role-based dashboards for admin, staff, and kitchen staff
- Admin analytics: revenue, order counts, daily sales bars, top foods, low stock, activity logs
- Order creation with cart, quantity control, tax, discount, status lifecycle, receipts
- Menu and category CRUD with image path upload support
- Inventory CRUD, low stock alerts, stock adjustment, automatic stock deduction on completed orders
- PDF receipts, daily sales PDF, inventory PDF
- Notifications and activity logs
- PostgreSQL backup and restore hooks using `pg_dump` and `pg_restore`
- MVC-style project structure with reusable service/model/controller layers

## Simple Role-Based Access Control

Admin users can manage staff accounts, menu items, categories, inventory, low stock alerts, reports, analytics, all orders, order cancellation, PDF report export, database backup/restore, activity logs, and system settings. Admin users cannot create customer orders, use the cart, generate customer bills, or print customer receipts.

Staff users can create customer orders, use the cart, manage quantities, generate bills, print receipts, update non-cancelled order statuses, search customer orders, and view available menu items. Staff users cannot manage users, analytics, settings, inventory, or database backups.

Kitchen staff can view the kitchen queue and mark orders as preparing or ready. Kitchen staff cannot access billing, carts, inventory, reports, users, or admin settings.

## Folder Structure

```text
database/      PostgreSQL config and connection pool
models/        Data access classes
controllers/   Application actions and RBAC-aware orchestration
views/         CustomTkinter screens and reusable UI components
services/      Auth, billing, PDF, notification services
utils/         Validation, logging, helper functions
assets/        Food images and icons
reports/       Generated receipt/report PDFs
sql/           PostgreSQL schema and seed data
main.py        Desktop app entry point
```

## Installation

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create the PostgreSQL database:

```sql
CREATE DATABASE restaurant_admin;
```

4. Edit `.env` if your PostgreSQL username, password, host, port, or database name is different.

Default `.env` database settings:

```env
DB_HOST=localhost
DB_PORT=5432
DB_USERNAME=postgres
DB_PASSWORD=1234
DB_DATABASE=restaurant_admin
```

5. Load the schema and sample data:

```bash
psql -U postgres -d restaurant_admin -f sql/schema.sql
psql -U postgres -d restaurant_admin -f sql/dummy_data.sql

"C:\Program Files\PostgreSQL\18\bin\psql" -U postgres -d restaurant_admin1 -f sql/schema.sql
"C:\Program Files\PostgreSQL\18\bin\psql" -U postgres -d restaurant_admin1 -f sql/dummy_data.sql
```

You can also run the app and click **Initialize Database** on the login screen after the database itself exists.

## Run

```bash
python main.py
```

If login says `relation "users" does not exist`, the PostgreSQL database exists but the tables have not been loaded yet. Click **Initialize Database** on the login screen, or run the two `psql` commands in the PostgreSQL setup section.

Demo credentials:

```text
Admin:   admin   / Admin@123
Staff:   staff   / Staff@123
Kitchen: kitchen / Kitchen@123
```

## PostgreSQL Notes

- `sql/schema.sql` creates the required tables: `users`, `menu_items`, `categories`, `orders`, `order_items`, `inventory`, `receipts`, `activity_logs`, `notifications`, and `daily_reports`.
- It also adds `inventory_history` and `system_settings` to support inventory audit/history and tax/settings features.
- The schema uses primary keys, foreign keys, check constraints, indexes, cascading deletes where appropriate, and timestamps.
- Seed passwords are generated with PostgreSQL `pgcrypto` using bcrypt-compatible hashes. If `CREATE EXTENSION pgcrypto` fails, enable it as a PostgreSQL superuser.

## Screenshots

Add screenshots here after running the app:

- Login screen
- Admin dashboard
- Order management
- Menu management
- Inventory management
- Reports

## Backup and Restore

The admin **Backup / Restore** screen calls PostgreSQL command-line tools:

- Backup: `pg_dump`
- Restore: `pg_restore`

Make sure PostgreSQL `bin` is in your system `PATH`.

## Security

- Passwords are stored as hashes in `users.password_hash`.
- SQL queries use psycopg2 parameter binding.
- User sessions expire according to `SESSION_TIMEOUT_MINUTES`.
- UI navigation and controller actions are role-aware.
