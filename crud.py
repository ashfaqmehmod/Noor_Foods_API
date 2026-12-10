
from sqlalchemy.orm import Session

from models import Product
from schemas import ProductCreate, ProductUpdate, ProductPatch


# CREATE PRODUCT
def create_product(db: Session, product: ProductCreate):
    try:
        new_product = Product(**product.model_dump())

        db.add(new_product)
        db.commit()
        db.refresh(new_product)

        return new_product

    except Exception:
        db.rollback()
        raise


# GET ALL PRODUCTS
def get_products(db: Session):
    return db.query(Product).all()


# GET PRODUCT BY ID
def get_product(db: Session, product_id: int):
    return db.query(Product).filter(
        Product.id == product_id
    ).first()


# UPDATE PRODUCT
def update_product(
    db: Session,
    product_id: int,
    data: ProductUpdate
):
    product = get_product(db, product_id)

    if product is None:
        return None

    try:
        for key, value in data.model_dump().items():
            setattr(product, key, value)

        db.commit()
        db.refresh(product)

        return product

    except Exception:
        db.rollback()
        raise


# PARTIAL UPDATE PRODUCT
def patch_product(
    db: Session,
    product_id: int,
    data: ProductPatch
):
    product = get_product(db, product_id)

    if product is None:
        return None

    try:
        updates = data.model_dump(exclude_unset=True)

        for key, value in updates.items():
            setattr(product, key, value)

        db.commit()
        db.refresh(product)

        return product

    except Exception:
        db.rollback()
        raise


# DELETE PRODUCT
def delete_product(db: Session, product_id: int):
    product = get_product(db, product_id)

    if product is None:
        return None

    try:
        db.delete(product)
        db.commit()

        return product

    except Exception:
        db.rollback()
        raise
