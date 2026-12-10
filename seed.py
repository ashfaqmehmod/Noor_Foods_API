from decimal import Decimal

import crud
from database import SessionLocal
from models import Category, Order, Product
from schemas import OrderCreate, OrderItemInput


SEED_CATEGORIES = [
    ("Rice", "Premium aged basmati, sella, and everyday rice varieties."),
    ("Oil", "Refined cooking oils, sunflower oil, and pure desi ghee."),
    ("Spices & Masalas", "Whole and ground aromatic spices, chili, turmeric, and blends."),
    ("Flour & Grains", "Stone-ground chakki atta, besan, and whole grains."),
    ("Pulses & Lentils", "Cleaned daal chana, masoor, moong, and chickpeas."),
    ("Tea & Beverages", "Rich black tea blends, green tea, and pantry beverages."),
]

SEED_PRODUCTS = [
    ("Basmati Rice", "Rice", Decimal("2500.00"), 20, "Extra-long grain aged Super Kernel Basmati rice (5 kg bag)."),
    ("Cooking Oil", "Oil", Decimal("1200.00"), 15, "Cholesterol-free refined vegetable cooking oil (2 L pouch)."),
    ("Sella Golden Rice", "Rice", Decimal("2200.00"), 8, "Parboiled golden sella rice ideal for biryani and pulao (5 kg)."),
    ("Pure Desi Ghee", "Oil", Decimal("3400.00"), 6, "Traditional clarified butter made from fresh dairy cream (1 kg jar)."),
    ("Kashmiri Red Chili Powder", "Spices & Masalas", Decimal("480.00"), 28, "Vibrant, finely milled red chili powder (200 g pack)."),
    ("Turmeric (Haldi) Powder", "Spices & Masalas", Decimal("390.00"), 5, "High-curcumin pure ground turmeric (200 g pack)."),
    ("Chakki Whole Wheat Atta", "Flour & Grains", Decimal("1650.00"), 32, "100% whole wheat stone-milled flour (10 kg bag)."),
    ("Premium Besan (Gram Flour)", "Flour & Grains", Decimal("540.00"), 9, "Fine chickpea flour for pakoras and sweets (1 kg pack)."),
    ("Daal Masoor Washed", "Pulses & Lentils", Decimal("460.00"), 25, "Split red lentils, cleaned and ready to cook (1 kg pack)."),
    ("Cardamom Black Tea", "Tea & Beverages", Decimal("980.00"), 0, "Aromatic Kenyan black tea infused with green cardamom (450 g)."),
]


def seed_database() -> None:
    db = SessionLocal()
    try:
        category_map: dict[str, Category] = {}

        # 1. Upsert categories without overwriting existing records destructively
        for name, description in SEED_CATEGORIES:
            existing = db.query(Category).filter(Category.name == name).first()
            if existing is None:
                cat = Category(name=name, description=description)
                db.add(cat)
                db.flush()
                category_map[name] = cat
            else:
                if not existing.description:
                    existing.description = description
                category_map[name] = existing

        db.commit()

        # 2. Seed missing products and enrich missing descriptions on existing ones
        for name, cat_name, price, stock_qty, description in SEED_PRODUCTS:
            cat = category_map[cat_name]
            existing = db.query(Product).filter(Product.name == name).first()
            if existing is None:
                db.add(
                    Product(
                        name=name,
                        description=description,
                        price=price,
                        stock_quantity=stock_qty,
                        category_id=cat.id,
                    )
                )
            elif not existing.description:
                existing.description = description

        db.commit()

        # 3. Seed sample orders only if the orders table is currently empty
        existing_orders = db.query(Order).count()
        if existing_orders == 0:
            products_by_name = {
                p.name: p for p in db.query(Product).all()
            }
            sample_orders = [
                OrderCreate(
                    customer_name="Ayesha Siddiqui",
                    customer_email="ayesha.siddiqui@example.com",
                    customer_phone="+92 300 4128890",
                    status="Delivered",
                    items=[
                        OrderItemInput(product_id=products_by_name["Basmati Rice"].id, quantity=2),
                        OrderItemInput(product_id=products_by_name["Cooking Oil"].id, quantity=1),
                    ],
                ),
                OrderCreate(
                    customer_name="Bilal Ahmed",
                    customer_email="bilal.ahmed@example.com",
                    customer_phone="+92 321 7781204",
                    status="Processing",
                    items=[
                        OrderItemInput(product_id=products_by_name["Chakki Whole Wheat Atta"].id, quantity=2),
                        OrderItemInput(product_id=products_by_name["Kashmiri Red Chili Powder"].id, quantity=3),
                    ],
                ),
                OrderCreate(
                    customer_name="Fatima Tariq",
                    customer_email="fatima.tariq@example.com",
                    customer_phone="+92 333 9054321",
                    status="Pending",
                    items=[
                        OrderItemInput(product_id=products_by_name["Pure Desi Ghee"].id, quantity=1),
                        OrderItemInput(product_id=products_by_name["Daal Masoor Washed"].id, quantity=2),
                    ],
                ),
                OrderCreate(
                    customer_name="Usman Raza",
                    customer_email="usman.raza@example.com",
                    customer_phone="+92 345 6120987",
                    status="Shipped",
                    items=[
                        OrderItemInput(product_id=products_by_name["Sella Golden Rice"].id, quantity=1),
                        OrderItemInput(product_id=products_by_name["Premium Besan (Gram Flour)"].id, quantity=2),
                    ],
                ),
            ]
            for order_payload in sample_orders:
                crud.create_order(db, order_payload)

        print("Database seeded successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
