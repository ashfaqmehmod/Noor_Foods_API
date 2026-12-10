from database import SessionLocal
from models import Category

db = SessionLocal()

category = db.query(Category).filter(
    Category.name == "Rice"
).first()

print(category.name)

for product in category.products:
    print(product.name, product.price)

db.close()