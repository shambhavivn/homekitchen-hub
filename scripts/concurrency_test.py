"""Fires 200 simultaneous orders at a dish with capacity 5.
Exactly 5 must succeed. Run while the server is running."""
import asyncio
import random
import uuid
from datetime import date, datetime, timedelta, timezone

import httpx

BASE = "http://localhost:8000/api/v1"
CAPACITY = 5
REQUESTS = 200
CUSTOMERS = 10


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=120) as c:
        # Chef logs in and opens a fresh slot with capacity 5
        r = await c.post(
            "/auth/login",
            data={"username": "chef@example.com", "password": "password123"},
        )
        r.raise_for_status()
        chef_h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r = await c.get("/dishes/mine", headers=chef_h)
        r.raise_for_status()
        dish_id = r.json()[0]["id"]

        cutoff = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        slot = None
        for _ in range(30):
            slot_date = date.today() + timedelta(days=random.randint(2, 5000))
            r = await c.post(
                "/slots",
                json={
                    "slot_date": slot_date.isoformat(),
                    "meal_type": "lunch",
                    "order_cutoff_at": cutoff,
                },
                headers=chef_h,
            )
            if r.status_code == 201:
                slot = r.json()
                break
        if slot is None:
            raise SystemExit("Could not create a slot")

        r = await c.post(
            f"/slots/{slot['id']}/dishes",
            json={"dish_id": dish_id, "capacity": CAPACITY},
            headers=chef_h,
        )
        r.raise_for_status()
        slot_dish_id = r.json()["dishes"][0]["id"]
        print(f"Slot {slot['id']} ready: capacity {CAPACITY}")

        # Create customers
        async def make_customer(i: int):
            email = f"load{i}-{uuid.uuid4().hex[:6]}@example.com"
            rr = await c.post(
                "/auth/register",
                json={
                    "name": f"Load User {i}",
                    "email": email,
                    "password": "password123",
                    "role": "customer",
                },
            )
            rr.raise_for_status()
            rr = await c.post(
                "/auth/login", data={"username": email, "password": "password123"}
            )
            rr.raise_for_status()
            headers = {"Authorization": f"Bearer {rr.json()['access_token']}"}
            tp = await c.post("/wallet/topup", json={"amount_paise": 100000}, headers=headers)
            tp.raise_for_status()
            return headers

        customer_headers = await asyncio.gather(
            *(make_customer(i) for i in range(CUSTOMERS))
        )
        print(f"{CUSTOMERS} customers ready. Firing {REQUESTS} orders at once...")

        async def order(i: int):
            headers = {
                **customer_headers[i % CUSTOMERS],
                "Idempotency-Key": str(uuid.uuid4()),
            }
            return await c.post(
                "/orders",
                json={
                    "slot_id": slot["id"],
                    "delivery_address": "12 Test Street, Jayanagar, Bengaluru",
                    "items": [{"slot_dish_id": slot_dish_id, "qty": 1}],
                },
                headers=headers,
            )

        results = await asyncio.gather(*(order(i) for i in range(REQUESTS)))

        ok = sum(1 for r in results if r.status_code == 201)
        sold_out = sum(1 for r in results if r.status_code == 409)
        other = REQUESTS - ok - sold_out

        r = await c.get("/slots", params={"chef_id": slot["chef_id"]})
        mine = next(s for s in r.json() if s["id"] == slot["id"])
        booked = mine["dishes"][0]["booked"]

        print(f"Orders accepted : {ok}")
        print(f"Sold out (409)  : {sold_out}")
        print(f"Other responses : {other}")
        print(f"Booked in DB    : {booked} / {CAPACITY}")
        assert ok == CAPACITY, "Accepted orders do not match capacity!"
        assert booked == CAPACITY, "Database count does not match capacity!"
        print("PASS: no overselling.")


asyncio.run(main())
