import os
from collections import defaultdict
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import Session, joinedload, selectinload

from models import Category, Order, OrderItem, Product
from schemas import (
    CategoryCreate,
    CategoryUpdate,
    OrderCreate,
    OrderItemInput,
    OrderStatus,
    OrderUpdate,
    ProductCreate,
    ProductPatch,
    ProductUpdate,
)

LOW_STOCK_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "10"))


class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""


class ConflictError(Exception):
    """Raised when an operation violates a uniqueness or dependency constraint."""


class ValidationBusinessError(Exception):
    """Raised when business rules (e.g. stock or status transitions) are violated."""


# ---------------------------------------------------------------------------
# Helper serialization builders
# ---------------------------------------------------------------------------

def serialize_product(
    product: Product,
    low_stock_threshold: int = LOW_STOCK_THRESHOLD,
) -> dict:
    """Convert a Product ORM instance into a dict matching ProductResponse."""
    return {
        "id": product.id,
        "name": product.name,
        "description": product.description,
        "price": product.price,
        "stock_quantity": product.stock_quantity,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else None,
        "is_low_stock": product.stock_quantity <= low_stock_threshold,
        "created_at": product.created_at,
        "updated_at": product.updated_at,
    }


def serialize_order(order: Order) -> dict:
    """Convert an Order ORM instance into a dict matching OrderResponse."""
    items = [
        {
            "id": item.id,
            "product_id": item.product_id,
            "product_name": item.product.name if item.product else f"Product #{item.product_id}",
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "subtotal": item.subtotal,
        }
        for item in order.items
    ]
    return {
        "id": order.id,
        "customer_name": order.customer_name,
        "customer_email": order.customer_email,
        "customer_phone": order.customer_phone,
        "total_amount": order.total_amount,
        "status": order.status,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": items,
        "item_count": sum(item["quantity"] for item in items),
    }


# ---------------------------------------------------------------------------
# Categories CRUD
# ---------------------------------------------------------------------------

def get_categories(
    db: Session,
    search: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[dict]:
    """Return categories with product counts using a single aggregated query."""
    query = (
        db.query(
            Category,
            func.count(Product.id).label("product_count"),
        )
        .outerjoin(Product, Product.category_id == Category.id)
        .group_by(Category.id)
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Category.name.ilike(pattern),
                Category.description.ilike(pattern),
            )
        )
    rows = query.order_by(Category.name.asc()).offset(skip).limit(limit).all()
    return [
        {
            "id": cat.id,
            "name": cat.name,
            "description": cat.description,
            "product_count": int(count),
            "created_at": cat.created_at,
        }
        for cat, count in rows
    ]


def get_category(db: Session, category_id: int) -> dict:
    """Return a single category along with all its assigned products."""
    category = (
        db.query(Category)
        .options(selectinload(Category.products))
        .filter(Category.id == category_id)
        .first()
    )
    if category is None:
        raise NotFoundError(f"Category with ID {category_id} not found.")

    products = sorted(category.products, key=lambda p: p.name.lower())
    return {
        "id": category.id,
        "name": category.name,
        "description": category.description,
        "product_count": len(products),
        "created_at": category.created_at,
        "products": products,
    }


def create_category(db: Session, data: CategoryCreate) -> dict:
    existing = (
        db.query(Category)
        .filter(func.lower(Category.name) == data.name.lower())
        .first()
    )
    if existing is not None:
        raise ConflictError(f"A category named '{data.name}' already exists.")

    try:
        category = Category(**data.model_dump())
        db.add(category)
        db.commit()
        db.refresh(category)
        return {
            "id": category.id,
            "name": category.name,
            "description": category.description,
            "product_count": 0,
            "created_at": category.created_at,
        }
    except Exception:
        db.rollback()
        raise


def update_category(db: Session, category_id: int, data: CategoryUpdate) -> dict:
    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise NotFoundError(f"Category with ID {category_id} not found.")

    duplicate = (
        db.query(Category)
        .filter(
            func.lower(Category.name) == data.name.lower(),
            Category.id != category_id,
        )
        .first()
    )
    if duplicate is not None:
        raise ConflictError(f"Another category named '{data.name}' already exists.")

    try:
        category.name = data.name
        category.description = data.description
        db.commit()
        db.refresh(category)
        product_count = (
            db.query(func.count(Product.id))
            .filter(Product.category_id == category_id)
            .scalar()
            or 0
        )
        return {
            "id": category.id,
            "name": category.name,
            "description": category.description,
            "product_count": int(product_count),
            "created_at": category.created_at,
        }
    except Exception:
        db.rollback()
        raise


def delete_category(db: Session, category_id: int) -> None:
    category = db.query(Category).filter(Category.id == category_id).first()
    if category is None:
        raise NotFoundError(f"Category with ID {category_id} not found.")

    linked_count = (
        db.query(func.count(Product.id))
        .filter(Product.category_id == category_id)
        .scalar()
        or 0
    )
    if linked_count > 0:
        raise ConflictError(
            f"Cannot delete category '{category.name}' because {linked_count} "
            f"product(s) are still assigned to it. Reassign or delete those products first."
        )

    try:
        db.delete(category)
        db.commit()
    except Exception:
        db.rollback()
        raise


# ---------------------------------------------------------------------------
# Products CRUD
# ---------------------------------------------------------------------------

def get_products(
    db: Session,
    search: str | None = None,
    category_id: int | None = None,
    stock_status: str | None = None,
    low_stock_threshold: int = LOW_STOCK_THRESHOLD,
    skip: int = 0,
    limit: int = 100,
) -> list[dict]:
    """Return products filtered by search term, category, and stock availability."""
    query = db.query(Product).options(joinedload(Product.category))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.description.ilike(pattern),
            )
        )

    if category_id is not None:
        query = query.filter(Product.category_id == category_id)

    if stock_status:
        status_key = stock_status.lower()
        if status_key == "in_stock":
            query = query.filter(Product.stock_quantity > 0)
        elif status_key == "low_stock":
            query = query.filter(Product.stock_quantity <= low_stock_threshold)
        elif status_key == "out_of_stock":
            query = query.filter(Product.stock_quantity == 0)
        else:
            raise ValidationBusinessError(
                "Invalid stock_status filter. Use 'in_stock', 'low_stock', or 'out_of_stock'."
            )

    products = (
        query.order_by(Product.id.desc()).offset(skip).limit(limit).all()
    )
    return [serialize_product(p, low_stock_threshold) for p in products]


def get_product(
    db: Session,
    product_id: int,
    low_stock_threshold: int = LOW_STOCK_THRESHOLD,
) -> dict:
    product = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.id == product_id)
        .first()
    )
    if product is None:
        raise NotFoundError(f"Product with ID {product_id} not found.")
    return serialize_product(product, low_stock_threshold)


def _ensure_category_exists(db: Session, category_id: int) -> None:
    exists = db.query(Category.id).filter(Category.id == category_id).first()
    if exists is None:
        raise NotFoundError(f"Category with ID {category_id} not found.")


def create_product(db: Session, data: ProductCreate) -> dict:
    _ensure_category_exists(db, data.category_id)
    try:
        product = Product(**data.model_dump())
        db.add(product)
        db.commit()
        return get_product(db, product.id)
    except Exception:
        db.rollback()
        raise


def update_product(db: Session, product_id: int, data: ProductUpdate) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise NotFoundError(f"Product with ID {product_id} not found.")

    _ensure_category_exists(db, data.category_id)
    try:
        for key, value in data.model_dump().items():
            setattr(product, key, value)
        db.commit()
        return get_product(db, product_id)
    except Exception:
        db.rollback()
        raise


def patch_product(db: Session, product_id: int, data: ProductPatch) -> dict:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise NotFoundError(f"Product with ID {product_id} not found.")

    updates = data.model_dump(exclude_unset=True)
    if "category_id" in updates and updates["category_id"] is not None:
        _ensure_category_exists(db, updates["category_id"])

    try:
        for key, value in updates.items():
            setattr(product, key, value)
        db.commit()
        return get_product(db, product_id)
    except Exception:
        db.rollback()
        raise


def delete_product(db: Session, product_id: int) -> None:
    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        raise NotFoundError(f"Product with ID {product_id} not found.")

    order_ref_count = (
        db.query(func.count(OrderItem.id))
        .filter(OrderItem.product_id == product_id)
        .scalar()
        or 0
    )
    if order_ref_count > 0:
        raise ConflictError(
            f"Cannot delete '{product.name}' because it is referenced in {order_ref_count} "
            f"order item(s). Historical order records depend on this product."
        )

    try:
        db.delete(product)
        db.commit()
    except Exception:
        db.rollback()
        raise


# ---------------------------------------------------------------------------
# Orders CRUD & Transactional Stock Management
# ---------------------------------------------------------------------------

def _aggregate_order_items(items: list[OrderItemInput]) -> dict[int, int]:
    """Merge duplicate product IDs in an order request by summing quantities."""
    aggregated: dict[int, int] = defaultdict(int)
    for item in items:
        aggregated[item.product_id] += item.quantity
    return dict(aggregated)


def _lock_products(db: Session, product_ids: list[int]) -> dict[int, Product]:
    """Acquire row-level locks on products ordered by ID to avoid deadlocks."""
    if not product_ids:
        return {}
    sorted_ids = sorted(set(product_ids))
    products = (
        db.query(Product)
        .filter(Product.id.in_(sorted_ids))
        .order_by(Product.id.asc())
        .with_for_update()
        .all()
    )
    product_map = {p.id: p for p in products}
    missing = [pid for pid in sorted_ids if pid not in product_map]
    if missing:
        raise NotFoundError(f"Product(s) with ID {missing} not found.")
    return product_map


def get_orders(
    db: Session,
    search: str | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[dict]:
    query = db.query(Order).options(
        selectinload(Order.items).joinedload(OrderItem.product)
    )

    if search:
        term = search.strip()
        pattern = f"%{term}%"
        clean_id = term.lstrip("#")
        filters = [
            Order.customer_name.ilike(pattern),
            Order.customer_email.ilike(pattern),
            Order.customer_phone.ilike(pattern),
            cast(Order.id, String).ilike(pattern),
        ]
        if clean_id.isdigit():
            filters.append(Order.id == int(clean_id))
        query = query.filter(or_(*filters))

    if status:
        query = query.filter(Order.status == status)

    if date_from:
        start_dt = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        query = query.filter(Order.created_at >= start_dt)

    if date_to:
        end_dt = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        query = query.filter(Order.created_at <= end_dt)

    orders = (
        query.order_by(Order.created_at.desc(), Order.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_order(o) for o in orders]


def get_order(db: Session, order_id: int) -> dict:
    order = (
        db.query(Order)
        .options(selectinload(Order.items).joinedload(OrderItem.product))
        .filter(Order.id == order_id)
        .first()
    )
    if order is None:
        raise NotFoundError(f"Order #{order_id} not found.")
    return serialize_order(order)


def create_order(db: Session, data: OrderCreate) -> dict:
    if data.status == "Cancelled":
        raise ValidationBusinessError(
            "New orders cannot be created with Cancelled status."
        )

    qty_by_product = _aggregate_order_items(data.items)

    try:
        product_map = _lock_products(db, list(qty_by_product.keys()))

        total_amount = Decimal("0.00")
        order_items: list[OrderItem] = []

        for product_id, qty in qty_by_product.items():
            product = product_map[product_id]
            if product.stock_quantity < qty:
                raise ValidationBusinessError(
                    f"Insufficient stock for '{product.name}'. "
                    f"Available: {product.stock_quantity}, requested: {qty}."
                )

            unit_price = Decimal(product.price).quantize(Decimal("0.01"))
            subtotal = (unit_price * qty).quantize(Decimal("0.01"))
            total_amount += subtotal

            # Deduct inventory atomically within this transaction
            product.stock_quantity -= qty

            order_items.append(
                OrderItem(
                    product_id=product_id,
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
            )

        order = Order(
            customer_name=data.customer_name,
            customer_email=str(data.customer_email),
            customer_phone=data.customer_phone,
            total_amount=total_amount.quantize(Decimal("0.01")),
            status=data.status,
            items=order_items,
        )
        db.add(order)
        db.commit()
        return get_order(db, order.id)
    except Exception:
        db.rollback()
        raise


def _apply_status_transition(
    db: Session,
    order: Order,
    new_status: OrderStatus,
) -> None:
    """Validate status transition and restore stock when cancelling an active order."""
    current_status = order.status
    if current_status == new_status:
        return

    if current_status == "Delivered" and new_status == "Cancelled":
        raise ValidationBusinessError("Delivered orders cannot be cancelled.")

    if current_status == "Cancelled":
        raise ValidationBusinessError(
            "Cancelled orders cannot be reopened. Create a new order instead."
        )

    if new_status == "Cancelled":
        product_ids = [item.product_id for item in order.items]
        product_map = _lock_products(db, product_ids)
        for item in order.items:
            product_map[item.product_id].stock_quantity += item.quantity

    order.status = new_status


def update_order_status(
    db: Session,
    order_id: int,
    new_status: OrderStatus,
) -> dict:
    try:
        order = (
            db.query(Order)
            .options(selectinload(Order.items))
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )
        if order is None:
            raise NotFoundError(f"Order #{order_id} not found.")

        _apply_status_transition(db, order, new_status)
        db.commit()
        return get_order(db, order_id)
    except Exception:
        db.rollback()
        raise


def update_order(db: Session, order_id: int, data: OrderUpdate) -> dict:
    try:
        order = (
            db.query(Order)
            .options(selectinload(Order.items))
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )
        if order is None:
            raise NotFoundError(f"Order #{order_id} not found.")

        order.customer_name = data.customer_name
        order.customer_email = str(data.customer_email)
        order.customer_phone = data.customer_phone

        if data.items is not None:
            if order.status in ("Delivered", "Cancelled"):
                raise ValidationBusinessError(
                    f"Cannot modify items of a {order.status} order."
                )
            if data.status == "Cancelled":
                raise ValidationBusinessError(
                    "Cannot simultaneously modify order items and cancel the order."
                )

            old_qty_by_product: dict[int, int] = defaultdict(int)
            for item in order.items:
                old_qty_by_product[item.product_id] += item.quantity

            new_qty_by_product = _aggregate_order_items(data.items)
            all_product_ids = list(
                set(old_qty_by_product.keys()) | set(new_qty_by_product.keys())
            )
            product_map = _lock_products(db, all_product_ids)

            # Apply net inventory deltas
            for pid in all_product_ids:
                old_qty = old_qty_by_product.get(pid, 0)
                new_qty = new_qty_by_product.get(pid, 0)
                delta = new_qty - old_qty  # positive => deduct more, negative => restore
                product = product_map[pid]
                if product.stock_quantity - delta < 0:
                    max_allowed = product.stock_quantity + old_qty
                    raise ValidationBusinessError(
                        f"Insufficient stock for '{product.name}'. "
                        f"Maximum allowed quantity for this order is {max_allowed}."
                    )
                product.stock_quantity -= delta

            # Rebuild order items and recalculate total
            order.items.clear()
            db.flush()

            total_amount = Decimal("0.00")
            for pid, qty in new_qty_by_product.items():
                product = product_map[pid]
                unit_price = Decimal(product.price).quantize(Decimal("0.01"))
                subtotal = (unit_price * qty).quantize(Decimal("0.01"))
                total_amount += subtotal
                order.items.append(
                    OrderItem(
                        product_id=pid,
                        quantity=qty,
                        unit_price=unit_price,
                        subtotal=subtotal,
                    )
                )
            order.total_amount = total_amount.quantize(Decimal("0.01"))

        if data.status is not None and data.status != order.status:
            _apply_status_transition(db, order, data.status)

        db.commit()
        return get_order(db, order_id)
    except Exception:
        db.rollback()
        raise


def delete_order(db: Session, order_id: int) -> None:
    try:
        order = (
            db.query(Order)
            .options(selectinload(Order.items))
            .filter(Order.id == order_id)
            .with_for_update()
            .first()
        )
        if order is None:
            raise NotFoundError(f"Order #{order_id} not found.")

        # Restore stock only for unfulfilled/active orders; Delivered/Cancelled stay untouched
        if order.status in ("Pending", "Processing", "Shipped"):
            product_ids = [item.product_id for item in order.items]
            product_map = _lock_products(db, product_ids)
            for item in order.items:
                product_map[item.product_id].stock_quantity += item.quantity

        db.delete(order)
        db.commit()
    except Exception:
        db.rollback()
        raise


# ---------------------------------------------------------------------------
# Dashboard Aggregates
# ---------------------------------------------------------------------------

def get_dashboard_stats(
    db: Session,
    low_stock_threshold: int = LOW_STOCK_THRESHOLD,
) -> dict:
    total_products = db.query(func.count(Product.id)).scalar() or 0
    total_categories = db.query(func.count(Category.id)).scalar() or 0
    total_inventory_quantity = (
        db.query(func.coalesce(func.sum(Product.stock_quantity), 0)).scalar() or 0
    )
    low_stock_count = (
        db.query(func.count(Product.id))
        .filter(Product.stock_quantity <= low_stock_threshold)
        .scalar()
        or 0
    )

    status_rows = (
        db.query(Order.status, func.count(Order.id))
        .group_by(Order.status)
        .all()
    )
    counts_by_status = {status: int(count) for status, count in status_rows}
    total_orders = sum(counts_by_status.values())

    total_revenue = (
        db.query(func.coalesce(func.sum(Order.total_amount), Decimal("0.00")))
        .filter(Order.status != "Cancelled")
        .scalar()
        or Decimal("0.00")
    )

    return {
        "total_products": int(total_products),
        "total_categories": int(total_categories),
        "total_orders": int(total_orders),
        "pending_orders": counts_by_status.get("Pending", 0),
        "processing_orders": counts_by_status.get("Processing", 0),
        "shipped_orders": counts_by_status.get("Shipped", 0),
        "delivered_orders": counts_by_status.get("Delivered", 0),
        "cancelled_orders": counts_by_status.get("Cancelled", 0),
        "total_inventory_quantity": int(total_inventory_quantity),
        "total_revenue": Decimal(total_revenue).quantize(Decimal("0.01")),
        "low_stock_count": int(low_stock_count),
        "low_stock_threshold": low_stock_threshold,
    }


def get_recent_orders(db: Session, limit: int = 5) -> list[dict]:
    orders = (
        db.query(Order)
        .options(selectinload(Order.items).joinedload(OrderItem.product))
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(limit)
        .all()
    )
    return [serialize_order(o) for o in orders]


def get_low_stock_products(
    db: Session,
    threshold: int = LOW_STOCK_THRESHOLD,
    limit: int = 10,
) -> list[dict]:
    products = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.stock_quantity <= threshold)
        .order_by(Product.stock_quantity.asc(), Product.name.asc())
        .limit(limit)
        .all()
    )
    return [serialize_product(p, threshold) for p in products]
