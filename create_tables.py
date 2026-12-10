from database import Base, engine
from models import Category, Order, OrderItem, Product

__all__ = ["Category", "Product", "Order", "OrderItem"]

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")
