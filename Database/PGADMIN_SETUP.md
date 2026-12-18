# PostgreSQL & pgAdmin 4 Setup Guide

## 1. Local PostgreSQL Connection Parameters

| Setting  | Value            | Notes                                  |
|----------|------------------|----------------------------------------|
| Host     | `localhost`      | Local PostgreSQL instance (`127.0.0.1`) |
| Port     | `5432`           | Default PostgreSQL port                |
| Database | `supplychain_db` | Dedicated database for SupplyChain     |
| Username | `supplychain_user` | Least-privilege app user (recommended) |
| Password | *(set in `.env`)* | Never commit real passwords to git     |

## 2. Step-by-Step Setup in pgAdmin 4

1. **Open pgAdmin 4** and connect to your local PostgreSQL server (`Servers -> PostgreSQL 16/15 -> Databases`).
2. **Create the Application Role (User)**:
   - Right-click **Login/Group Roles** -> **Create** -> **Login/Group Role...**
   - **General -> Name**: `supplychain_user`
   - **Definition -> Password**: choose a strong local password (use the same password in `Backend/.env`).
   - **Privileges**: enable **Can login? = Yes** (leave Superuser = No).
   - Click **Save**.
3. **Create the Database**:
   - Right-click **Databases** -> **Create** -> **Database...**
   - **Database**: `supplychain_db`
   - **Owner**: `supplychain_user`
   - Click **Save**.
4. **Apply Schema (Django Migrations vs. Plain SQL)**:
   - **Recommended**: Let Django manage tables via `python manage.py migrate` in `Backend/`.
   - **Optional (Standalone SQL inspection)**: Right-click `supplychain_db` -> **Query Tool**, open `Database/schema.sql`, and click **Execute (F5)**.
   - **Optional (Dev Seed Data)**: Open `Database/seed.sql` in the Query Tool and execute to populate Anvil test accounts and sample products.

## 3. Inspecting Tables & Performance in pgAdmin

- Expand `supplychain_db -> Schemas -> public -> Tables` to inspect:
  - `auth_users` & `auth_siwe_nonces` (wallet auth & replay-protection nonces)
  - `products_product`, `products_status_event`, `products_custody_transfer` (indexed on-chain events)
  - `indexer_checkpoint` (last synced block number)
  - `ai_insight_log` (AI forecast, delay, and anomaly audit logs)
- Right-click any table -> **View/Edit Data -> First 100 Rows** to verify live blockchain indexing.
