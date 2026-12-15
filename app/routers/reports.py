from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import services
from app.database import get_db

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/summary", summary="Sales summary (excludes cancelled orders)")
def sales_summary(db: Session = Depends(get_db)):
    return services.sales_summary(db)
