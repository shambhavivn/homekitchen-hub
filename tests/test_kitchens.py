from tests.helpers import API, make_chef, make_dish


async def test_search_finds_kitchen_by_dish_name(client):
    chef = await make_chef(client)
    await make_dish(client, chef)  # creates "Ragi Mudde" at Rs 120
    r = await client.get(f"{API}/chefs", params={"q": "ragi"})
    assert r.status_code == 200
    kitchens = r.json()
    assert len(kitchens) == 1
    assert kitchens[0]["starting_price_paise"] == 12000

    r = await client.get(f"{API}/chefs", params={"q": "pizza"})
    assert r.json() == []


async def test_kitchen_detail_lists_active_dishes(client):
    chef = await make_chef(client)
    await make_dish(client, chef)
    kitchen_id = (await client.get(f"{API}/chefs")).json()[0]["id"]

    r = await client.get(f"{API}/chefs/{kitchen_id}")
    assert r.status_code == 200
    assert [d["name"] for d in r.json()["dishes"]] == ["Ragi Mudde"]

    assert (await client.get(f"{API}/chefs/9999")).status_code == 404
