def make_product(client, **overrides):
    payload = {
        "name": "Blue Widget",
        "sku": "WID-001",
        "category": "widgets",
        "price": 25.0,
        "stock": 50,
    }
    payload.update(overrides)
    resp = client.post("/products", json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_create_and_fetch_product(client):
    created = make_product(client)
    assert created["id"] > 0
    assert created["stock"] == 50

    fetched = client.get(f"/products/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["sku"] == "WID-001"

    duplicate = client.post(
        "/products",
        json={"name": "Dup", "sku": "WID-001", "price": 1.0, "stock": 1},
    )
    assert duplicate.status_code == 409
    assert client.get("/products/9999").status_code == 404


def test_list_search_and_deactivate(client):
    widget = make_product(client)
    make_product(client, name="Turbo Gadget", sku="GAD-001", price=40.0)

    assert len(client.get("/products").json()) == 2

    found = client.get("/products", params={"search": "widget"}).json()
    assert [p["sku"] for p in found] == ["WID-001"]

    assert client.delete(f"/products/{widget['id']}").status_code == 204
    remaining = client.get("/products").json()
    assert [p["sku"] for p in remaining] == ["GAD-001"]


def test_bulk_import_valid_batch(client):
    resp = client.post(
        "/products/bulk",
        json={
            "items": [
                {"name": "A", "sku": "BULK-1", "price": 5.0, "stock": 10},
                {"name": "B", "sku": "BULK-2", "price": 6.0, "stock": 20},
            ]
        },
    )
    assert resp.status_code == 200
    assert resp.json() == {"status": "success", "imported": 2}
    assert len(client.get("/products").json()) == 2


def test_place_order_applies_discount_and_cancel_restores_stock(client):
    product = make_product(client, price=25.0, stock=50)

    small = client.post(
        "/orders",
        json={"customer_email": "a@example.com", "items": [{"product_id": product["id"], "quantity": 2}]},
    )
    assert small.status_code == 201
    assert small.json()["total"] == 50.0
    assert small.json()["discount"] == 0.0

    big = client.post(
        "/orders",
        json={"customer_email": "b@example.com", "items": [{"product_id": product["id"], "quantity": 5}]},
    )
    body = big.json()
    assert big.status_code == 201
    assert body["subtotal"] == 125.0
    assert body["discount"] == 12.5
    assert body["total"] == 112.5
    assert client.get(f"/products/{product['id']}").json()["stock"] == 43

    too_many = client.post(
        "/orders",
        json={"customer_email": "c@example.com", "items": [{"product_id": product["id"], "quantity": 500}]},
    )
    assert too_many.status_code == 409

    cancelled = client.post(f"/orders/{body['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get(f"/products/{product['id']}").json()["stock"] == 48


def test_sales_summary_and_receipt(client):
    product = make_product(client, price=20.0, stock=100)
    order_ids = []
    for qty in (2, 3):
        resp = client.post(
            "/orders",
            json={"customer_email": "buyer@example.com", "items": [{"product_id": product["id"], "quantity": qty}]},
        )
        assert resp.status_code == 201
        order_ids.append(resp.json()["id"])

    summary = client.get("/reports/summary")
    assert summary.status_code == 200
    data = summary.json()
    assert data["order_count"] == 2
    assert data["total_revenue"] == 100.0
    assert data["average_order_value"] == 50.0

    receipt = client.get(f"/orders/{order_ids[0]}/receipt")
    assert receipt.status_code == 200
    assert "Thank you for your purchase!" in receipt.json()["footer"]
    assert receipt.json()["lines"] == ["2 x Blue Widget @ $20.00"]
