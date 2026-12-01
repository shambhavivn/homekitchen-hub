from tests.helpers import (
    API,
    login_headers,
    make_chef,
    make_customer,
    make_dish,
    make_slot,
    order_body,
    register_login,
)


async def test_register_login_and_me(client):
    headers = await register_login(client, "a@example.com", "customer")
    r = await client.get(f"{API}/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["role"] == "customer"
    assert "password" not in r.text


async def test_duplicate_email_is_rejected(client):
    await register_login(client, "a@example.com", "customer")
    r = await client.post(
        f"{API}/auth/register",
        json={
            "name": "Other",
            "email": "A@example.com",
            "password": "password123",
            "role": "customer",
        },
    )
    assert r.status_code == 409


async def test_wrong_password_is_rejected(client):
    await register_login(client, "a@example.com", "customer")
    r = await client.post(
        f"{API}/auth/login", data={"username": "a@example.com", "password": "wrong-pass"}
    )
    assert r.status_code == 401


async def test_customer_cannot_create_dish(client):
    headers = await register_login(client, "a@example.com", "customer")
    r = await client.post(
        f"{API}/dishes",
        json={"name": "Hack", "price_paise": 100, "is_veg": True},
        headers=headers,
    )
    assert r.status_code == 403


async def test_chef_cannot_skip_the_rider(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client)
    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id), headers=customer
    )
    assert r.status_code == 201
    order_id = r.json()["id"]

    r = await client.patch(
        f"{API}/orders/{order_id}/status", json={"status": "delivered"}, headers=chef
    )
    assert r.status_code == 403  # only riders can deliver

    r = await client.patch(
        f"{API}/orders/{order_id}/status", json={"status": "ready"}, headers=chef
    )
    assert r.status_code == 400  # cannot jump from placed to ready


async def test_customer_cannot_cancel_after_chef_accepts(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client)
    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id), headers=customer
    )
    order_id = r.json()["id"]

    await client.patch(
        f"{API}/orders/{order_id}/status", json={"status": "accepted"}, headers=chef
    )
    r = await client.post(f"{API}/orders/{order_id}/cancel", headers=customer)
    assert r.status_code == 400


async def test_customer_cannot_see_someone_elses_order(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    owner = await make_customer(client, "owner@example.com")
    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id), headers=owner
    )
    order_id = r.json()["id"]

    await register_login(client, "other@example.com", "customer")
    other = await login_headers(client, "other@example.com")
    r = await client.get(f"{API}/orders/{order_id}", headers=other)
    assert r.status_code == 404
