from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from schemas import ProductCreate, ProductUpdate, ProductPatch, ProductResponse
from crud import (
    create_product,
    get_products,
    get_product,
    update_product,
    patch_product,
    delete_product
)
from queries import get_products_with_category_eagerly
from schemas import ProductWithCategoryResponse
from models import Product
app = FastAPI(title="Noor Foods API")


@app.get("/")
def home():
    return {"message": "Noor Foods API is running"}


@app.post("/products", response_model=ProductResponse, status_code=201)
def add_product(product: ProductCreate, db: Session = Depends(get_db)):
    return create_product(db, product)


@app.get("/products", response_model=list[ProductResponse])
def list_products(db: Session = Depends(get_db)):
    return get_products(db)


@app.get("/products/{product_id}", response_model=ProductResponse)
def product_details(product_id: int, db: Session = Depends(get_db)):
    product = get_product(db, product_id)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@app.put("/products/{product_id}", response_model=ProductResponse)
def replace_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db)
):
    product = update_product(db, product_id, data)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@app.patch("/products/{product_id}", response_model=ProductResponse)
def edit_product(
    product_id: int,
    data: ProductPatch,
    db: Session = Depends(get_db)
):
    product = patch_product(db, product_id, data)

    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@app.delete("/products/{product_id}", status_code=204)
def remove_product(product_id: int, db: Session = Depends(get_db)):
    deleted = delete_product(db, product_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Product not found")

    return None

@app.get(
    "/products/with-categories",
    response_model=list[ProductWithCategoryResponse]
)
def products_with_categories(db: Session = Depends(get_db)):

    products = get_products_with_category_eagerly(db)

    return [
        {
            "id": product.id,
            "name": product.name,
            "price": product.price,
            "in_stock": product.in_stock,
            "category_name": (
                product.category.name if product.category else None
            )
        }
        for product in products
    ]

@app.get("/products/paginated")
def get_paginated_products(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    products = (
        db.query(Product)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return products
