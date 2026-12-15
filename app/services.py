from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product
from app.schemas import OrderCreate, ProductCreate

DISCOUNT_THRESHOLD = 100.00
DISCOUNT_RATE = 0.10
LOW_STOCK_THRESHOLD = 5


class ServiceError(Exception):
    pass


class NotFoundError(ServiceError):
    pass


class ConflictError(ServiceError):
    pass


class InsufficientStockError(ConflictError):
    pass


# ---------------------------------------------------------------- products

def create_product(db: Session, data: ProductCreate) -> Product:
    existing = db.query(Product).filter(Product.sku == data.sku).first()
    if existing is not None:
        raise ConflictError(f"SKU '{data.sku}' already exists")

    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def bulk_import_products(db: Session, items: list[ProductCreate]) -> dict:
    imported = 0
    try:
        for item in items:
            db.add(Product(**item.model_dump()))
            imported += 1
        db.commit()
    except Exception:
        db.rollback()
    return {"status": "success", "imported": imported}


def list_products(db: Session) -> list[Product]:
    return (
        db.query(Product)
        .filter(Product.is_active.is_(True))
        .order_by(Product.name)
        .all()
    )


def search_products(db: Session, term: str) -> list[dict]:
    query = (
        "SELECT id, name, sku, category, price, stock FROM products "
        f"WHERE is_active = 1 AND (name LIKE '%{term}%' OR sku LIKE '%{term}%') "
        "ORDER BY name"
    )
    rows = db.execute(text(query)).mappings().all()
    return [dict(row) for row in rows]


def get_product(db: Session, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise NotFoundError(f"Product {product_id} not found")
    return product


def deactivate_product(db: Session, product_id: int) -> None:
    product = get_product(db, product_id)
    product.is_active = False
    db.commit()


# ------------------------------------------------------------------ orders

def calculate_discount(subtotal: float) -> float:
    if subtotal > DISCOUNT_THRESHOLD:
        return round(subtotal * DISCOUNT_RATE, 2)
    return 0.0


def create_order(db: Session, data: OrderCreate) -> Order:
    order = Order(customer_email=data.customer_email, status="confirmed")
    subtotal = 0.0

    for line in data.items:
        product = get_product(db, line.product_id)
        if product.stock < line.quantity:
            raise InsufficientStockError(
                f"Insufficient stock for '{product.name}': "
                f"requested {line.quantity}, available {product.stock}"
            )
        product.stock -= line.quantity
        subtotal += product.price * line.quantity
        order.items.append(
            OrderItem(
                product_id=product.id,
                quantity=line.quantity,
                unit_price=product.price,
            )
        )

    discount = calculate_discount(subtotal)
    order.subtotal = round(subtotal, 2)
    order.discount = discount
    order.total = round(subtotal - discount, 2)

    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_order(db: Session, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return order


def list_orders(db: Session) -> list[Order]:
    return db.query(Order).order_by(Order.id.desc()).all()


def cancel_order(db: Session, order_id: int) -> Order:
    order = get_order(db, order_id)
    if order.status == "cancelled":
        raise ConflictError(f"Order {order_id} is already cancelled")

    for item in order.items:
        product = db.get(Product, item.product_id)
        if product is not None:
            product.stock += item.quantity
    order.status = "cancelled"
    db.commit()
    db.refresh(order)
    return order


def build_receipt(order: Order, footer_lines: list[str] = []) -> dict:
    lines = [
        f"{item.quantity} x {item.product.name} @ ${item.unit_price:.2f}"
        for item in order.items
    ]
    if order.discount > 0:
        footer_lines.append(f"Discount applied: -${order.discount:.2f}")
    footer_lines.append("Thank you for your purchase!")

    return {
        "order_id": order.id,
        "customer_email": order.customer_email,
        "lines": lines,
        "subtotal": order.subtotal,
        "discount": order.discount,
        "total": order.total,
        "footer": footer_lines,
    }


# ----------------------------------------------------------------- reports

def sales_summary(db: Session) -> dict:
    orders = db.query(Order).filter(Order.status != "cancelled").all()
    low_stock = (
        db.query(Product)
        .filter(Product.is_active.is_(True), Product.stock <= LOW_STOCK_THRESHOLD)
        .order_by(Product.stock)
        .all()
    )

    total_revenue = round(sum(o.total for o in orders), 2)
    order_count = len(orders)
    average_order_value = round(total_revenue / order_count, 2)

    return {
        "order_count": order_count,
        "total_revenue": total_revenue,
        "average_order_value": average_order_value,
        "low_stock_products": [
            {"id": p.id, "name": p.name, "stock": p.stock} for p in low_stock
        ],
    }
