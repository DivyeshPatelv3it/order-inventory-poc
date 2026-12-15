from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import BulkProductImport, ProductCreate, ProductOut

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    return services.create_product(db, payload)


@router.post("/bulk", summary="Bulk import products")
def bulk_import(payload: BulkProductImport, db: Session = Depends(get_db)):
    return services.bulk_import_products(db, payload.items)


@router.get("", response_model=list[ProductOut], summary="List or search active products")
def list_products(
    search: str | None = Query(default=None, description="Match on name or SKU"),
    db: Session = Depends(get_db),
):
    if search:
        return services.search_products(db, search)
    return services.list_products(db)


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return services.get_product(db, product_id)


@router.delete("/{product_id}", status_code=204, summary="Deactivate a product")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    services.deactivate_product(db, product_id)
    return Response(status_code=204)
