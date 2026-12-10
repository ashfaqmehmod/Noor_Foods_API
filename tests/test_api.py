from datetime import date
from decimal import Decimal


def _create_category(client, name="Test Dairy", description="Fresh dairy items"):
    resp = client.post(
        "/api/categories",
        json={"name": name, "description": description},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_product(
    client,
    category_id: int,
    name="Test Desi Butter",
    price="850.00",
    stock_quantity=25,
    description="Unsalted pure butter",
):
    resp = client.post(
        "/api/products",
        json={
            "name": name,
            "description": description,
            "price": price,
            "stock_quantity": stock_quantity,
            "category_id": category_id,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_health_and_root(client):
    root = client.get("/")
    assert root.status_code == 200
    assert "Noor Foods API" in root.json()["message"]

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "healthy", "database": "connected"}


def test_category_crud_and_delete_protection(client):
    cat = _create_category(client, name="Test Condiments", description="Pickles and sauces")
    cat_id = cat["id"]
    assert cat["product_count"] == 0

    # Duplicate name rejected (case-insensitive)
    dup = client.post("/api/categories", json={"name": "test condiments"})
    assert dup.status_code == 409

    # Update category
    upd = client.put(
        f"/api/categories/{cat_id}",
        json={"name": "Test Sauces", "description": "Updated desc"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Test Sauces"

    # Search categories
    listed = client.get("/api/categories", params={"search": "Sauces"})
    assert listed.status_code == 200
    assert any(c["id"] == cat_id for c in listed.json())

    # Attach product -> deleting category must be blocked with 409
    prod = _create_product(client, cat_id, name="Test Mango Pickle")
    blocked = client.delete(f"/api/categories/{cat_id}")
    assert blocked.status_code == 409
    assert "assigned" in blocked.json()["detail"].lower()

    # Category detail includes nested product
    detail = client.get(f"/api/categories/{cat_id}")
    assert detail.status_code == 200
    assert detail.json()["product_count"] == 1
    assert detail.json()["products"][0]["id"] == prod["id"]

    # Delete product first, then category succeeds
    assert client.delete(f"/api/products/{prod['id']}").status_code == 204
    assert client.delete(f"/api/categories/{cat_id}").status_code == 204
    assert client.get(f"/api/categories/{cat_id}").status_code == 404


def test_product_crud_filtering_and_validation(client):
    cat = _create_category(client, name="Test Dry Fruits")
    p_high = _create_product(client, cat["id"], name="Test Almonds", price="1500.50", stock_quantity=30)
    p_low = _create_product(client, cat["id"], name="Test Pistachios", price="2100.00", stock_quantity=4)
    p_zero = _create_product(client, cat["id"], name="Test Walnuts", price="1800.00", stock_quantity=0)

    assert p_high["category_name"] == "Test Dry Fruits"
    assert p_high["is_low_stock"] is False
    assert p_low["is_low_stock"] is True
    assert p_zero["is_low_stock"] is True

    # Filter by category and search
    res = client.get("/api/products", params={"category_id": cat["id"], "search": "Almonds"})
    assert res.status_code == 200
    assert [p["id"] for p in res.json()] == [p_high["id"]]

    # Filter by stock_status
    low_items = client.get("/api/products", params={"category_id": cat["id"], "stock_status": "low_stock"}).json()
    assert {p["id"] for p in low_items} == {p_low["id"], p_zero["id"]}

    out_items = client.get("/api/products", params={"category_id": cat["id"], "stock_status": "out_of_stock"}).json()
    assert [p["id"] for p in out_items] == [p_zero["id"]]

    in_items = client.get("/api/products", params={"category_id": cat["id"], "stock_status": "in_stock"}).json()
    assert {p["id"] for p in in_items} == {p_high["id"], p_low["id"]}

    # Patch product
    patched = client.patch(f"/api/products/{p_low['id']}", json={"stock_quantity": 12})
    assert patched.status_code == 200
    assert patched.json()["stock_quantity"] == 12
    assert patched.json()["is_low_stock"] is False

    # Invalid payloads rejected
    assert client.post("/api/products", json={"name": "X", "price": -5, "stock_quantity": 1, "category_id": cat["id"]}).status_code == 422
    assert client.post("/api/products", json={"name": "Bad Cat", "price": 100, "stock_quantity": 1, "category_id": 999999}).status_code == 404


def test_order_lifecycle_totals_and_stock_consistency(client):
    cat = _create_category(client, name="Test Bakery")
    p1 = _create_product(client, cat["id"], name="Test Rusk", price="300.00", stock_quantity=10)
    p2 = _create_product(client, cat["id"], name="Test Honey", price="1250.50", stock_quantity=5)

    # Insufficient stock fails atomically without deducting any product
    fail_order = client.post(
        "/api/orders",
        json={
            "customer_name": "Zainab Ali",
            "customer_email": "zainab@example.com",
            "customer_phone": "+92 300 0000001",
            "items": [
                {"product_id": p1["id"], "quantity": 2},
                {"product_id": p2["id"], "quantity": 99},
            ],
        },
    )
    assert fail_order.status_code == 400
    assert client.get(f"/api/products/{p1['id']}").json()["stock_quantity"] == 10

    # Create order with duplicate product rows -> merged & totals calculated
    order_resp = client.post(
        "/api/orders",
        json={
            "customer_name": "Zainab Ali",
            "customer_email": "zainab@example.com",
            "customer_phone": "+92 300 0000001",
            "items": [
                {"product_id": p1["id"], "quantity": 2},
                {"product_id": p1["id"], "quantity": 1},
                {"product_id": p2["id"], "quantity": 2},
            ],
        },
    )
    assert order_resp.status_code == 201, order_resp.text
    order = order_resp.json()
    order_id = order["id"]

    # 3 * 300.00 + 2 * 1250.50 = 900.00 + 2501.00 = 3401.00
    assert Decimal(order["total_amount"]) == Decimal("3401.00")
    assert order["status"] == "Pending"
    assert order["item_count"] == 5

    # Stock deducted properly
    assert client.get(f"/api/products/{p1['id']}").json()["stock_quantity"] == 7
    assert client.get(f"/api/products/{p2['id']}").json()["stock_quantity"] == 3

    # Product referenced in order cannot be deleted
    assert client.delete(f"/api/products/{p1['id']}").status_code == 409

    # Update order items -> adjusts stock deltas (p1: 3 -> 5, p2: 2 -> 1)
    upd_order = client.put(
        f"/api/orders/{order_id}",
        json={
            "customer_name": "Zainab Ali Updated",
            "customer_email": "zainab@example.com",
            "customer_phone": "+92 300 0000001",
            "status": "Processing",
            "items": [
                {"product_id": p1["id"], "quantity": 5},
                {"product_id": p2["id"], "quantity": 1},
            ],
        },
    )
    assert upd_order.status_code == 200, upd_order.text
    assert Decimal(upd_order.json()["total_amount"]) == Decimal("2750.50")
    assert upd_order.json()["status"] == "Processing"
    assert client.get(f"/api/products/{p1['id']}").json()["stock_quantity"] == 5
    assert client.get(f"/api/products/{p2['id']}").json()["stock_quantity"] == 4

    # Cancel order -> restores stock
    cancel_resp = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "Cancelled"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "Cancelled"
    assert client.get(f"/api/products/{p1['id']}").json()["stock_quantity"] == 10
    assert client.get(f"/api/products/{p2['id']}").json()["stock_quantity"] == 5

    # Re-cancelling is idempotent (no double-restore)
    recancel = client.patch(f"/api/orders/{order_id}/status", json={"status": "Cancelled"})
    assert recancel.status_code == 200
    assert client.get(f"/api/products/{p1['id']}").json()["stock_quantity"] == 10

    # Reopening cancelled order is rejected
    reopen = client.patch(f"/api/orders/{order_id}/status", json={"status": "Pending"})
    assert reopen.status_code == 400


def test_delivered_order_cannot_be_cancelled_and_delete_restores_active_only(client):
    cat = _create_category(client, name="Test Beverages")
    prod = _create_product(client, cat["id"], name="Test Green Tea", price="500.00", stock_quantity=20)

    delivered = client.post(
        "/api/orders",
        json={
            "customer_name": "Hamza Khan",
            "customer_email": "hamza@example.com",
            "customer_phone": "+92 311 1112223",
            "status": "Delivered",
            "items": [{"product_id": prod["id"], "quantity": 4}],
        },
    ).json()
    assert client.get(f"/api/products/{prod['id']}").json()["stock_quantity"] == 16

    # Cannot cancel delivered order
    bad_cancel = client.patch(
        f"/api/orders/{delivered['id']}/status",
        json={"status": "Cancelled"},
    )
    assert bad_cancel.status_code == 400

    # Active pending order restores stock when deleted
    pending = client.post(
        "/api/orders",
        json={
            "customer_name": "Sara Noor",
            "customer_email": "sara@example.com",
            "customer_phone": "+92 312 4445556",
            "status": "Pending",
            "items": [{"product_id": prod["id"], "quantity": 6}],
        },
    ).json()
    assert client.get(f"/api/products/{prod['id']}").json()["stock_quantity"] == 10

    assert client.delete(f"/api/orders/{pending['id']}").status_code == 204
    assert client.get(f"/api/products/{prod['id']}").json()["stock_quantity"] == 16


def test_orders_filtering_and_dashboard_endpoints(client):
    stats_before = client.get("/api/dashboard/stats").json()

    cat = _create_category(client, name="Test Grains")
    prod = _create_product(client, cat["id"], name="Test Oats", price="400.00", stock_quantity=5)

    order = client.post(
        "/api/orders",
        json={
            "customer_name": "Dashboard Probe",
            "customer_email": "probe@example.com",
            "customer_phone": "+92 301 9998877",
            "status": "Pending",
            "items": [{"product_id": prod["id"], "quantity": 2}],
        },
    ).json()

    today = date.today().isoformat()
    filtered = client.get(
        "/api/orders",
        params={"search": "Dashboard Probe", "status": "Pending", "date_from": today, "date_to": today},
    )
    assert filtered.status_code == 200
    assert any(o["id"] == order["id"] for o in filtered.json())

    stats_after = client.get("/api/dashboard/stats").json()
    assert stats_after["total_categories"] == stats_before["total_categories"] + 1
    assert stats_after["total_products"] == stats_before["total_products"] + 1
    assert stats_after["total_orders"] == stats_before["total_orders"] + 1
    assert stats_after["pending_orders"] == stats_before["pending_orders"] + 1
    assert stats_after["low_stock_count"] == stats_before["low_stock_count"] + 1
    assert Decimal(stats_after["total_revenue"]) == Decimal(stats_before["total_revenue"]) + Decimal("800.00")

    recent = client.get("/api/dashboard/recent-orders", params={"limit": 5})
    assert recent.status_code == 200
    assert recent.json()[0]["id"] == order["id"]

    low_stock = client.get("/api/dashboard/low-stock", params={"limit": 20})
    assert low_stock.status_code == 200
    assert any(p["id"] == prod["id"] for p in low_stock.json())
