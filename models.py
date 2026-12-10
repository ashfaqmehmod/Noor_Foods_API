
from sqlalchemy import Column, Integer, String, ForeignKey, Index
from sqlalchemy.orm import relationship
from database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)

    products = relationship("Product", back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    price = Column(Integer, nullable=False)
    in_stock = Column(Integer, default=0)
    category_id = Column(Integer, ForeignKey("categories.id"))
    description = Column(String(255), nullable=True)

    category = relationship("Category", back_populates="products")

    __table_args__ = (
        Index("idx_products_name", "name"),
    )
