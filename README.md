# Noor Foods — Inventory & Order Management System

A full-stack inventory, category, and order management web application built for **Noor Foods** with **FastAPI**, **PostgreSQL**, **SQLAlchemy ORM**, **Alembic**, and a responsive **HTML5 / CSS3 / Vanilla JavaScript** admin dashboard.

---

## Features

- **Live Dashboard (`index.html`)**: Real-time KPI cards (total products, categories, inventory quantity, total/pending/delivered orders, active revenue, and low-stock count), recent orders table, low-stock alerts, and quick actions.
- **Products Management (`products.html`)**: Full CRUD, search by name/description, filter by category and stock status (`In Stock`, `Low Stock`, `Out of Stock`), low-stock badges, product detail modal, and safe delete protection when referenced by orders.
- **Categories Management (`categories.html`)**: Full CRUD, search, product count per category, nested product listing modal, and deletion protection when products are still assigned to a category.
- **Orders Management (`orders.html`)**: Full CRUD, multi-product line items with live subtotals and grand total, customer contact info, search by order ID or customer details, filter by status and date range, inline status transitions (`Pending`, `Processing`, `Shipped`, `Delivered`, `Cancelled`), transactional stock deduction on order creation/updates, and automatic stock restoration on cancellation or active order deletion.
- **Responsive Design**: Collapsible mobile navigation drawer, scrollable tables, touch-friendly controls, and zero horizontal overflow across desktop (`1440px`), laptop (`1024px`), tablet (`768px`), and mobile (`375px`).

---

## Technology Stack

- **Backend**: Python 3.14+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, `psycopg[binary]`, `python-dotenv`
- **Database**: PostgreSQL (Docker `postgres:18` on port `5433`)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript, Fetch API
- **Tooling & Testing**: `uv`, `pytest`, `httpx`, Swagger UI (`/docs`)

---

## Project Structure

```text
py_devp/
├── .env.example                 # Environment variable template
├── .gitignore                   # Git exclusions (.env, .venv, __pycache__, etc.)
├── alembic.ini                  # Alembic configuration
├── create_tables.py             # Standalone table creation helper
├── crud.py                      # Database CRUD & transactional business logic
├── database.py                  # SQLAlchemy engine, SessionLocal, and get_db()
├── main.py                      # FastAPI app, CORS, exception handlers, static mount
├── models.py                    # Category, Product, Order, OrderItem ORM models
├── pyproject.toml               # uv dependencies and pytest settings
├── queries.py                   # Eager-loading & join query helpers
├── schemas.py                   # Pydantic v2 request/response schemas
├── seed.py                      # Idempotent Noor Foods sample data seeder
├── test_relationship.py         # Relationship verification script
├── README.md
│
├── frontend/
│   ├── index.html               # Admin Dashboard
│   ├── products.html            # Product Inventory page
│   ├── categories.html          # Categories Management page
│   ├── orders.html              # Order Management page
│   ├── css/
│   │   └── style.css            # Responsive design system
│   └── js/
│       ├── api.js               # Shared Fetch API client, toasts, modals, sidebar
│       ├── main.js              # Dashboard controller
│       ├── products.js          # Products CRUD & filtering controller
│       ├── categories.js        # Categories CRUD & product list controller
│       └── orders.js            # Orders CRUD, line items & stock logic controller
│
├── migrations/
│   ├── env.py                   # Alembic environment loading DATABASE_URL & models
│   └── versions/                # Incremental schema migration history
│
└── tests/
    ├── conftest.py              # PostgreSQL savepoint rollback test fixtures
    └── test_api.py              # Comprehensive API & inventory transaction tests
```

---

## Setup & Installation (Windows PowerShell + `uv`)

### 1. Prerequisites

- Python `>=3.14`
- [`uv`](https://docs.astral.sh/uv/)
- Docker Desktop (for PostgreSQL)

### 2. Install Dependencies

```powershell
uv sync --all-groups
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and update your database credentials:

```powershell
Copy-Item .env.example .env
```

Example `.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:12345@localhost:5433/noorfoods
CORS_ORIGINS=http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:8000,http://localhost:8000,http://127.0.0.1:3000,http://localhost:3000
LOW_STOCK_THRESHOLD=10
```

### 4. Start PostgreSQL with Docker

If your PostgreSQL container (`lesson04-db`) is already created:

```powershell
docker start lesson04-db
```

Or create a new PostgreSQL container on port `5433`:

```powershell
docker run --name lesson04-db `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD=12345 `
  -e POSTGRES_DB=noorfoods `
  -p 5433:5432 `
  -d postgres:18
```

### 5. Run Alembic Migrations

Check current revision and apply all migrations:

```powershell
uv run alembic current
uv run alembic upgrade head
uv run alembic history
```

To generate a new migration after future model changes:

```powershell
uv run alembic revision --autogenerate -m "describe your change"
uv run alembic upgrade head
```

### 6. Seed Sample Data (Idempotent)

```powershell
uv run python seed.py
```

---

## Running the Application

### Start FastAPI Backend (and Built-in Frontend)

```powershell
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

- **Dashboard Web App**: http://127.0.0.1:8000/app/index.html
- **Swagger UI Docs**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc
- **Health Check**: http://127.0.0.1:8000/api/health

### Optional: Serve Frontend Separately (Live Server / Python HTTP Server)

```powershell
uv run python -m http.server 5500 --directory frontend
```

Then open http://127.0.0.1:5500/index.html (CORS for `127.0.0.1:5500` is enabled in `.env`).

---

## API Endpoints

### Health
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | API status & links |
| `GET` | `/api/health` | Database connectivity check |

### Categories
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/categories` | List categories with product counts (`?search=`) |
| `GET` | `/api/categories/{category_id}` | Get category details and assigned products |
| `POST` | `/api/categories` | Create a category |
| `PUT` | `/api/categories/{category_id}` | Update a category |
| `DELETE` | `/api/categories/{category_id}` | Delete category (blocked if products are assigned) |

### Products
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/products` | List products (`?search=&category_id=&stock_status=`) |
| `GET` | `/api/products/{product_id}` | Get product details |
| `POST` | `/api/products` | Create a product |
| `PUT` | `/api/products/{product_id}` | Replace product fields |
| `PATCH` | `/api/products/{product_id}` | Partially update product fields |
| `DELETE` | `/api/products/{product_id}` | Delete product (blocked if referenced in orders) |

### Orders
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/orders` | List orders (`?search=&status=&date_from=&date_to=`) |
| `GET` | `/api/orders/{order_id}` | Get order details with line items |
| `POST` | `/api/orders` | Create order, compute totals, and deduct stock |
| `PUT` | `/api/orders/{order_id}` | Update order info, status, and/or line items |
| `PATCH` | `/api/orders/{order_id}/status` | Update status (restores stock on `Cancelled`) |
| `DELETE` | `/api/orders/{order_id}` | Delete order (restores stock if active) |

### Dashboard
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/dashboard/stats` | Aggregated counts, inventory sum, and revenue |
| `GET` | `/api/dashboard/recent-orders` | Latest orders (`?limit=5`) |
| `GET` | `/api/dashboard/low-stock` | Low-stock products (`?threshold=10&limit=10`) |

---

## Running Tests

Tests run against real PostgreSQL with per-test savepoint rollback so existing database records are untouched:

```powershell
uv run pytest -v
```
