from sqlalchemy.orm import Session, joinedload, selectinload

from models import Category, Order, OrderItem, Product


def get_products_with_categories(db: Session):
    """Return (Product, Category) tuples joined on category_id."""
    return (
        db.query(Product, Category)
        .join(Category, Product.category_id == Category.id)
        .all()
    )


def get_products_by_category(db: Session, category_name: str):
    """Return products belonging to the given category name."""
    return (
        db.query(Product)
        .join(Category)
        .filter(Category.name == category_name)
        .all()
    )


def get_products_with_category_eagerly(db: Session):
    """Return products with their category eagerly loaded via joinedload."""
    return (
        db.query(Product)
        .options(joinedload(Product.category))
        .all()
    )


def get_products_with_selectinload(db: Session):
    """Return products with their category loaded via selectinload."""
    return (
        db.query(Product)
        .options(selectinload(Product.category))
        .all()
    )


def get_orders_with_items_and_products(db: Session):
    """Return orders with eagerly loaded line items and products."""
    return (
        db.query(Order)
        .options(selectinload(Order.items).joinedload(OrderItem.product))
        .order_by(Order.created_at.desc())
        .all()
    )
