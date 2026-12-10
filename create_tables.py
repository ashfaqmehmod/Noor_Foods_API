from database import engine, Base
from models import Category, Product

Base.metadata.create_all(bind=engine)

print("Tables created successfully!")