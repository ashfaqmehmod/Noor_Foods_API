from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

import crud
from database import get_db
from schemas import DashboardStatsResponse, OrderResponse, ProductResponse

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse)
def dashboard_stats(db: Session = Depends(get_db)):
    return crud.get_dashboard_stats(db)


@router.get("/recent-orders", response_model=list[OrderResponse])
def recent_orders(
    limit: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return crud.get_recent_orders(db, limit=limit)


@router.get("/low-stock", response_model=list[ProductResponse])
def low_stock_products(
    threshold: int = Query(default=crud.LOW_STOCK_THRESHOLD, ge=0, le=1000),
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return crud.get_low_stock_products(db, threshold=threshold, limit=limit)
