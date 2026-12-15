# Order & Inventory Service

A small REST API for managing products, stock and customer orders.
Built with **FastAPI**, **SQLAlchemy 2** and **SQLite**.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

- Interactive API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

On first start the SQLite database (`inventory.db`) is created and a handful of
demo products are seeded. Set `DATABASE_URL` to use a different database file,
e.g. `DATABASE_URL=sqlite:///./other.db uvicorn app.main:app`.

## Test

```bash
pytest
```

## Endpoints

| Method | Path                      | Description                                   |
|--------|---------------------------|-----------------------------------------------|
| POST   | `/products`               | Create a product                              |
| POST   | `/products/bulk`          | Import several products in one request        |
| GET    | `/products`               | List active products (`?search=` name or SKU) |
| GET    | `/products/{id}`          | Get one product                               |
| DELETE | `/products/{id}`          | Deactivate (soft-delete) a product            |
| POST   | `/orders`                 | Place an order (reserves stock)               |
| GET    | `/orders`                 | List orders                                   |
| GET    | `/orders/{id}`            | Get one order                                 |
| POST   | `/orders/{id}/cancel`     | Cancel an order and return stock              |
| GET    | `/orders/{id}/receipt`    | Printable receipt for an order                |
| GET    | `/reports/summary`        | Revenue, average order value, low-stock items |

## Business rules

- SKUs are unique. Prices must be positive; stock can never go below zero.
- Order quantities must be positive whole numbers.
- Orders with a subtotal of **$100.00 or more** receive a **10% discount**.
- Cancelling an order returns its items to stock; cancelled orders are
  excluded from reports.
- Deactivated products are hidden from listings and search.
- Each receipt describes only the order it was requested for.
- Bulk import saves every product in the batch or reports an error.
