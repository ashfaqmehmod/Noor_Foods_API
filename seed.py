from database import SessionLocal
from models import Category, Product

db = SessionLocal()

rice = Category(name="Rice")
oil = Category(name="Oil")

db.add_all([rice, oil])
db.commit()

product1 = Product(
    name="Basmati Rice",
    price=2500,
    in_stock=20,
    category=rice
)

product2 = Product(
    name="Cooking Oil",
    price=1200,
    in_stock=15,
    category=oil
)

db.add_all([product1, product2])
db.commit()

print("Products and categories created!")

db.close()