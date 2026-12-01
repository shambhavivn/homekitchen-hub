from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select

from app.core.db import SessionLocal
from app.models.wallet import Wallet, WalletTransaction

API = "/api/v1"


async def login_headers(client, email, password="password123"):
    r = await client.post(
        f"{API}/auth/login", data={"username": email, "password": password}
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def register_login(client, email, role, password="password123"):
    r = await client.post(
        f"{API}/auth/register",
        json={"name": "Test User", "email": email, "password": password, "role": role},
    )
    assert r.status_code == 201, r.text
    return await login_headers(client, email, password)


async def make_chef(client, email="chef@example.com", area="Jayanagar"):
    headers = await register_login(client, email, "chef")
    r = await client.post(
        f"{API}/chefs/profile",
        json={"kitchen_name": "Test Kitchen", "area": area, "address": "1 Main Road"},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return headers


async def make_dish(client, chef_headers, price_paise=12000):
    r = await client.post(
        f"{API}/dishes",
        json={
            "name": "Ragi Mudde",
            "description": "Lunch",
            "price_paise": price_paise,
            "is_veg": True,
        },
        headers=chef_headers,
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


async def make_slot(client, chef_headers, dish_id, capacity):
    slot_date = date.today() + timedelta(days=2)
    cutoff = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    r = await client.post(
        f"{API}/slots",
        json={
            "slot_date": slot_date.isoformat(),
            "meal_type": "lunch",
            "order_cutoff_at": cutoff,
        },
        headers=chef_headers,
    )
    assert r.status_code == 201, r.text
    slot_id = r.json()["id"]
    r = await client.post(
        f"{API}/slots/{slot_id}/dishes",
        json={"dish_id": dish_id, "capacity": capacity},
        headers=chef_headers,
    )
    assert r.status_code == 201, r.text
    return slot_id, r.json()["dishes"][0]["id"]


async def make_customer(client, email="customer@example.com", balance=100000):
    headers = await register_login(client, email, "customer")
    if balance:
        r = await client.post(
            f"{API}/wallet/topup", json={"amount_paise": balance}, headers=headers
        )
        assert r.status_code == 200, r.text
    return headers


async def make_rider(client, email="rider@example.com", area="Jayanagar"):
    headers = await register_login(client, email, "rider")
    r = await client.post(f"{API}/riders/profile", json={"area": area}, headers=headers)
    assert r.status_code == 201, r.text
    return headers


def order_body(slot_id, slot_dish_id, qty=1):
    return {
        "slot_id": slot_id,
        "delivery_address": "12 Test Street, Jayanagar",
        "items": [{"slot_dish_id": slot_dish_id, "qty": qty}],
    }


async def remaining(client, slot_id):
    r = await client.get(f"{API}/slots")
    slot = next(s for s in r.json() if s["id"] == slot_id)
    return slot["dishes"][0]["remaining"]


async def wallet_balance(client, headers):
    r = await client.get(f"{API}/wallet", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["balance_paise"]


async def system_balance(owner_key):
    async with SessionLocal() as session:
        value = await session.scalar(
            select(Wallet.balance_paise).where(Wallet.owner_key == owner_key)
        )
    return value or 0


async def ledger_totals():
    """(sum of all wallet balances, net money that entered from outside)."""
    async with SessionLocal() as session:
        balances = await session.scalar(
            select(func.coalesce(func.sum(Wallet.balance_paise), 0))
        )
        external = await session.scalar(
            select(func.coalesce(func.sum(WalletTransaction.amount_paise), 0)).where(
                WalletTransaction.kind.in_(("topup", "withdrawal"))
            )
        )
    return balances, external
