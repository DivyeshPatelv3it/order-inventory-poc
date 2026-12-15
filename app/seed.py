from sqlalchemy.orm import Session

from app.models import Product

DEMO_PRODUCTS = [
    dict(name="Blue Widget", sku="WID-001", category="widgets", price=25.00, stock=50),
    dict(name="Red Widget", sku="WID-002", category="widgets", price=27.50, stock=30),
    dict(name="Turbo Gadget", sku="GAD-001", category="gadgets", price=40.00, stock=20),
    dict(name="Mini Gizmo", sku="GIZ-001", category="gizmos", price=12.50, stock=4),
    dict(
        name="Legacy Gizmo Mk1",
        sku="GIZ-000",
        category="gizmos",
        price=9.99,
        stock=7,
        is_active=False,
    ),
]


def seed_demo_data(db: Session) -> None:
    if db.query(Product).count() > 0:
        return
    db.add_all(Product(**row) for row in DEMO_PRODUCTS)
    db.commit()
