from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import OrderCreate, OrderOut

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=OrderOut,
    status_code=201,
    summary="Place an order",
    description=(
        "Places an order and reserves stock. Orders with a subtotal of $100.00 "
        "or more receive a 10% discount."
    ),
)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)):
    return services.create_order(db, payload)


@router.get("", response_model=list[OrderOut])
def list_orders(db: Session = Depends(get_db)):
    return services.list_orders(db)


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: Session = Depends(get_db)):
    return services.get_order(db, order_id)


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(order_id: int, db: Session = Depends(get_db)):
    return services.cancel_order(db, order_id)


@router.get("/{order_id}/receipt", summary="Printable receipt for an order")
def get_receipt(order_id: int, db: Session = Depends(get_db)):
    order = services.get_order(db, order_id)
    return services.build_receipt(order)
