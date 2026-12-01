from tests.helpers import (
    API,
    ledger_totals,
    make_chef,
    make_customer,
    make_dish,
    make_rider,
    make_slot,
    order_body,
    remaining,
    system_balance,
    wallet_balance,
)


async def test_order_without_money_fails_and_releases_portions(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client, balance=0)

    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=customer
    )
    assert r.status_code == 402
    assert await remaining(client, slot_id) == 5  # nothing stayed reserved


async def test_cancel_refunds_money_and_portions(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)  # Rs 120 each
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client, balance=50000)

    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=customer
    )
    assert r.status_code == 201
    assert await wallet_balance(client, customer) == 26000
    assert await remaining(client, slot_id) == 3

    r = await client.post(f"{API}/orders/{r.json()['id']}/cancel", headers=customer)
    assert r.status_code == 200
    assert await wallet_balance(client, customer) == 50000
    assert await remaining(client, slot_id) == 5


async def test_delivery_pays_chef_90_and_platform_10(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client, balance=50000)
    rider = await make_rider(client)

    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=customer
    )
    order_id = r.json()["id"]
    assert await system_balance("escrow") == 24000  # held until delivery

    for step in ("accepted", "cooking", "ready"):
        r = await client.patch(
            f"{API}/orders/{order_id}/status", json={"status": step}, headers=chef
        )
        assert r.status_code == 200, r.text

    r = await client.get(f"{API}/deliveries/mine", headers=rider)
    deliveries = r.json()
    assert len(deliveries) == 1  # auto-assigned to our rider
    delivery_id = deliveries[0]["id"]

    r = await client.post(f"{API}/deliveries/{delivery_id}/pickup", headers=rider)
    assert r.status_code == 200, r.text
    r = await client.post(f"{API}/deliveries/{delivery_id}/deliver", headers=rider)
    assert r.status_code == 200, r.text

    assert await wallet_balance(client, chef) == 21600
    assert await system_balance("platform") == 2400
    assert await system_balance("escrow") == 0

    balances, external = await ledger_totals()
    assert balances == external == 50000  # no money created or lost


async def test_chef_can_withdraw_but_not_more_than_balance(client):
    chef = await make_chef(client)
    dish_id = await make_dish(client, chef)
    slot_id, slot_dish_id = await make_slot(client, chef, dish_id, capacity=5)
    customer = await make_customer(client, balance=50000)
    rider = await make_rider(client)

    r = await client.post(
        f"{API}/orders", json=order_body(slot_id, slot_dish_id, 2), headers=customer
    )
    order_id = r.json()["id"]
    for step in ("accepted", "cooking", "ready"):
        await client.patch(
            f"{API}/orders/{order_id}/status", json={"status": step}, headers=chef
        )
    delivery_id = (await client.get(f"{API}/deliveries/mine", headers=rider)).json()[0]["id"]
    await client.post(f"{API}/deliveries/{delivery_id}/pickup", headers=rider)
    await client.post(f"{API}/deliveries/{delivery_id}/deliver", headers=rider)

    r = await client.post(
        f"{API}/wallet/withdraw", json={"amount_paise": 10000}, headers=chef
    )
    assert r.status_code == 200
    assert await wallet_balance(client, chef) == 11600

    r = await client.post(
        f"{API}/wallet/withdraw", json={"amount_paise": 500000}, headers=chef
    )
    assert r.status_code == 402
    assert await wallet_balance(client, chef) == 11600  # unchanged
