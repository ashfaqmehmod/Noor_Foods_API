
from sqlalchemy.orm import Session, joinedload
from models import Product, Category


# 1. Get all products with their categories
def get_products_with_categories(db: Session):

    products = (
        db.query(Product, Category)
        .join(Category, Product.category_id == Category.id)
        .all()
    )

    return products


# 2. Get products by category name
def get_products_by_category(db: Session, category_name: str):

    products = (
        db.query(Product)
        .join(Category)
        .filter(Category.name == category_name)
        .all()
    )

    return products


# 3. Get products with eager-loaded categories
def get_products_with_category_eagerly(db: Session):
    return (
        db.query(Product)
        .options(joinedload(Product.category))
        .all()
    )


    return products
def get_products_with_selectinload(db: Session):
    return (
        db.query(Product)
        .options(selectinload(Product.category))
        .all()
    )
