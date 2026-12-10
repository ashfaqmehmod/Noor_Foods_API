from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

import crud
from database import get_db
from schemas import ProductCreate, ProductPatch, ProductResponse, ProductUpdate

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[ProductResponse])
def list_products(
    search: str | None = Query(default=None, description="Search by product name or description"),
    category_id: int | None = Query(default=None, gt=0, description="Filter by category ID"),
    stock_status: str | None = Query(
        default=None,
        description="Filter by stock status: in_stock, low_stock, or out_of_stock",
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return crud.get_products(
        db,
        search=search,
        category_id=category_id,
        stock_status=stock_status,
        skip=skip,
        limit=limit,
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return crud.get_product(db, product_id)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    return crud.create_product(db, data)


@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
):
    return crud.update_product(db, product_id, data)


@router.patch("/{product_id}", response_model=ProductResponse)
def patch_product(
    product_id: int,
    data: ProductPatch,
    db: Session = Depends(get_db),
):
    return crud.patch_product(db, product_id, data)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    crud.delete_product(db, product_id)
    return None
