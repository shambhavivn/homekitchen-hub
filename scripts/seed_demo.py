"""Creates demo kitchens, dishes and upcoming slots through the API.
Safe to run more than once. Start the server first."""
import asyncio
from datetime import date, datetime, time, timedelta, timezone

import httpx

BASE = "http://localhost:8000/api/v1"
PASSWORD = "password123"
IST = timezone(timedelta(hours=5, minutes=30))
DAYS_AHEAD = 5
CAPACITY = 12
MEALS = {"lunch": time(8, 0), "dinner": time(15, 0)}

# dish = (name, description, price_paise, is_veg, category, calories, image file name)
KITCHENS = [
    {
        "owner": "Lakshmi Rao",
        "email": "karavali.mane@example.com",
        "kitchen_name": "Karavali Mane",
        "area": "Sahakar Nagar",
        "address": "Sahakar Nagar, Bengaluru",
        "cuisine": "Karnataka Native",
        "description": "Coastal Karnataka home meals, rich in coconut, rice and fresh greens.",
        "cover_image": "/images/kitchens/karavali-mane.jpg",
        "prep_minutes": 35,
        "dishes": [
            ("Ragi Mudde with Saaru", "Soft ragi balls with protein-rich lentil saaru.", 14900, True, "Meals", 420, "ragi-mudde-saaru"),
            ("Akki Roti with Coconut Chutney", "Rice flour flatbread with dill and fresh chutney.", 12900, True, "Meals", 380, "akki-roti"),
            ("Bisi Bele Bath Millet Bowl", "Hot lentil and vegetable rice made with millets.", 15900, True, "Bowls", 450, "bisi-bele-bath"),
            ("Neer Dosa with Veg Kurma", "Lacy rice crepes with a light vegetable kurma.", 13900, True, "Meals", 360, "neer-dosa"),
        ],
    },
    {
        "owner": "Giulia Fernandes",
        "email": "nonna.green@example.com",
        "kitchen_name": "Nonna's Green Table",
        "area": "Jayanagar",
        "address": "Jayanagar 4th Block, Bengaluru",
        "cuisine": "Italian",
        "description": "Italian comfort food, lightened up with whole grains and garden vegetables.",
        "cover_image": "/images/kitchens/nonnas-green-table.jpg",
        "prep_minutes": 40,
        "dishes": [
            ("Whole-wheat Penne Arrabbiata", "Whole-wheat penne in a spicy tomato and basil sauce.", 19900, True, "Meals", 480, "penne-arrabbiata"),
            ("Zucchini Lasagna", "Layers of zucchini, ricotta and rich tomato sauce.", 24900, True, "Meals", 430, "zucchini-lasagna"),
            ("Quinoa Minestrone Soup", "Hearty vegetable soup with quinoa and beans.", 14900, True, "Bowls", 220, "minestrone-soup"),
            ("Caprese Salad", "Fresh tomato, mozzarella and basil with olive oil.", 17900, True, "Salads", 280, "caprese-salad"),
        ],
    },
    {
        "owner": "Min-jun Park",
        "email": "seoul.sprout@example.com",
        "kitchen_name": "Seoul Sprout",
        "area": "Koramangala",
        "address": "Koramangala 5th Block, Bengaluru",
        "cuisine": "Korean",
        "description": "Colourful Korean bowls and rolls with fresh vegetables and light sauces.",
        "cover_image": "/images/kitchens/seoul-sprout.jpg",
        "prep_minutes": 30,
        "dishes": [
            ("Veg Bibimbap Bowl", "Rice topped with sauteed vegetables and gochujang.", 22900, True, "Bowls", 520, "veg-bibimbap"),
            ("Chicken Bulgogi Rice Bowl", "Grilled marinated chicken over rice with greens.", 27900, False, "Bowls", 560, "chicken-bulgogi"),
            ("Japchae (Glass Noodle Stir-fry)", "Sweet potato noodles tossed with vegetables and sesame.", 21900, True, "Meals", 410, "japchae"),
            ("Veggie Gimbap Rolls", "Seaweed rice rolls packed with crunchy vegetables.", 16900, True, "Snacks", 340, "veggie-gimbap"),
        ],
    },
    {
        "owner": "Harpreet Singh",
        "email": "dhaba.naturals@example.com",
        "kitchen_name": "Dhaba Naturals",
        "area": "Kalyan Nagar",
        "address": "Kalyan Nagar, Bengaluru",
        "cuisine": "North Indian",
        "description": "North Indian favourites cooked with less oil and more whole grains.",
        "cover_image": "/images/kitchens/dhaba-naturals.jpg",
        "prep_minutes": 35,
        "dishes": [
            ("Palak Paneer with Millet Roti", "Spinach and paneer curry with soft millet rotis.", 18900, True, "Meals", 450, "palak-paneer"),
            ("Dal Tadka with Brown Rice", "Tempered yellow lentils with fibre-rich brown rice.", 14900, True, "Meals", 410, "dal-tadka"),
            ("Grilled Tandoori Paneer Tikka", "Smoky grilled paneer with mint chutney.", 19900, True, "Snacks", 320, "paneer-tikka"),
            ("Tandoori Chicken Tikka Bowl", "Tandoori chicken with brown rice and kachumber.", 23900, False, "Bowls", 480, "chicken-tikka-bowl"),
        ],
    },
    {
        "owner": "Ananya Menon",
        "email": "fresh.press@example.com",
        "kitchen_name": "Fresh Press & Bowls",
        "area": "Indiranagar",
        "address": "Indiranagar 100 Feet Road, Bengaluru",
        "cuisine": "Healthy Bowls",
        "description": "Salads, grain bowls and cold-pressed drinks made fresh every day.",
        "cover_image": "/images/kitchens/fresh-press-bowls.jpg",
        "prep_minutes": 25,
        "dishes": [
            ("Mediterranean Quinoa Bowl", "Quinoa, chickpeas, cucumber, olives and hummus.", 21900, True, "Bowls", 460, "quinoa-bowl"),
            ("Greek Salad", "Crisp vegetables, feta and olives with lemon dressing.", 16900, True, "Salads", 240, "greek-salad"),
            ("Berry Protein Smoothie", "Mixed berries, banana, yogurt and seeds.", 13900, True, "Drinks", 260, "berry-smoothie"),
            ("Cold-Pressed Green Juice", "Cucumber, spinach, apple and lemon.", 11900, True, "Drinks", 90, "green-juice"),
        ],
    },
]


async def seed_kitchen(c: httpx.AsyncClient, k: dict) -> None:
    r = await c.post(
        "/auth/register",
        json={"name": k["owner"], "email": k["email"], "password": PASSWORD, "role": "chef"},
    )
    if r.status_code not in (201, 409):
        raise SystemExit(f"Register failed for {k['email']}: {r.text}")
    r = await c.post("/auth/login", data={"username": k["email"], "password": PASSWORD})
    r.raise_for_status()
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    fields = ("kitchen_name", "area", "address", "cuisine", "description", "cover_image", "prep_minutes")
    r = await c.post("/chefs/profile", json={f: k[f] for f in fields}, headers=headers)
    if r.status_code not in (201, 409):
        raise SystemExit(f"Profile failed for {k['kitchen_name']}: {r.text}")
    chef_id = (await c.get("/chefs/me", headers=headers)).json()["id"]

    existing = {d["name"]: d["id"] for d in (await c.get("/dishes/mine", headers=headers)).json()}
    dish_ids = []
    for name, desc, price, veg, category, calories, slug in k["dishes"]:
        if name in existing:
            dish_ids.append(existing[name])
            continue
        r = await c.post(
            "/dishes",
            json={
                "name": name,
                "description": desc,
                "price_paise": price,
                "is_veg": veg,
                "category": category,
                "calories": calories,
                "image_url": f"/images/dishes/{slug}.jpg",
            },
            headers=headers,
        )
        if r.status_code != 201:
            raise SystemExit(f"Dish failed ({name}): {r.text}")
        dish_ids.append(r.json()["id"])

    for offset in range(1, DAYS_AHEAD + 1):
        day = date.today() + timedelta(days=offset)
        for meal, cutoff_time in MEALS.items():
            cutoff = datetime.combine(day, cutoff_time, tzinfo=IST).isoformat()
            r = await c.post(
                "/slots",
                json={"slot_date": day.isoformat(), "meal_type": meal, "order_cutoff_at": cutoff},
                headers=headers,
            )
            if r.status_code == 201:
                slot_id = r.json()["id"]
            elif r.status_code == 409:
                found = (
                    await c.get("/slots", params={"chef_id": chef_id, "slot_date": day.isoformat()})
                ).json()
                slot_id = next(s["id"] for s in found if s["meal_type"] == meal)
            else:
                raise SystemExit(f"Slot failed: {r.text}")
            for dish_id in dish_ids:
                r = await c.post(
                    f"/slots/{slot_id}/dishes",
                    json={"dish_id": dish_id, "capacity": CAPACITY},
                    headers=headers,
                )
                if r.status_code not in (201, 409):
                    raise SystemExit(f"Slot dish failed: {r.text}")


async def main() -> None:
    async with httpx.AsyncClient(base_url=BASE, timeout=60) as c:
        for k in KITCHENS:
            await seed_kitchen(c, k)
            print(f"Seeded {k['kitchen_name']} ({k['area']})")
    print("Done.")


asyncio.run(main())
