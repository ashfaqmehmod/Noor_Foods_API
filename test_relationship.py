from sqlalchemy.orm import selectinload

from database import SessionLocal
from models import Category, Order, OrderItem


def main():
    db = SessionLocal()
    try:
        category = (
            db.query(Category)
            .options(selectinload(Category.products))
            .filter(Category.name == "Rice")
            .first()
        )
        if category:
            print(f"Category: {category.name}")
            for product in category.products:
                print(f"  - {product.name} | Price: {product.price} | Stock: {product.stock_quantity}")

        orders = (
            db.query(Order)
            .options(selectinload(Order.items).joinedload(OrderItem.product))
            .limit(3)
            .all()
        )
        print(f"\nSample Orders ({len(orders)}):")
        for order in orders:
            print(f"  Order #{order.id} ({order.status}) - {order.customer_name} - Total: {order.total_amount}")
            for item in order.items:
                print(f"    * {item.product.name} x{item.quantity} = {item.subtotal}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
