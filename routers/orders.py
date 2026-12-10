from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

import crud
from database import get_db
from schemas import (
    OrderCreate,
    OrderResponse,
    OrderStatus,
    OrderStatusUpdate,
    OrderUpdate,
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("", response_model=list[OrderResponse])
def list_orders(
    search: str | None = Query(
        default=None,
        description="Search by order ID, customer name, email, or phone",
    ),
    status_filter: OrderStatus | None = Query(
        default=None,
        alias="status",
        description="Filter by order status",
    ),
    date_from: date | None = Query(default=None, description="Start date (YYYY-MM-DD)"),
    date_to: date | None = Query(default=None, description="End date (YYYY-MM-DD)"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return crud.get_orders(
        db,
        search=search,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: int, db: Session = Depends(get_db)):
    return crud.get_order(db, order_id)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(data: OrderCreate, db: Session = Depends(get_db)):
    return crud.create_order(db, data)


@router.put("/{order_id}", response_model=OrderResponse)
def update_order(
    order_id: int,
    data: OrderUpdate,
    db: Session = Depends(get_db),
):
    return crud.update_order(db, order_id, data)


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    return crud.update_order_status(db, order_id, data.status)


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order_id: int, db: Session = Depends(get_db)):
    crud.delete_order(db, order_id)
    return None
