import asyncio
import uuid

from tests.helpers import (
    API,
    make_chef,
    make_customer,
    make_dish,
    make_slot,
    order_body,
    remaining,
)


async def test_never_oversells_under_concurrent_orders(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=3)
    customer = await make_customer(client, balance=1_000_000)

    async def attempt():
        return await client.post(
            f"{API}/orders",
            json=order_body(slot_id, slot_dish_id),
            headers={**customer, "Idempotency-Key": str(uuid.uuid4())},
        )

    results = await asyncio.gather(*(attempt() for _ in range(15)))
    codes = [r.status_code for r in results]

    assert codes.count(201) == 3
    assert codes.count(409) == 12
    assert await remaining(client, slot_id) == 0


async def test_same_idempotency_key_creates_only_one_order(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client)
    headers = {**customer, "Idempotency-Key": "double-click-123"}

    first = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=headers
    )
    second = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert await remaining(client, slot_id) == 3  # reserved once, not twice
