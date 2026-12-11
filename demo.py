import requests

BASE_URL = "http://127.0.0.1:8000"

agents = [
    ("Swiggy", "Online food delivery and quick commerce platform offering meal discounts and festive deals."),
    ("PhonePe", "Digital UPI payments app interested in cashback tie-ins for food delivery, shopping, and online orders."),
    ("HDFC Bank", "Leading bank offering credit/debit card discounts and festive cashback on dining and e-commerce."),
    ("Bajaj Auto", "Two-wheeler and motorcycle manufacturer focused on bikes, EV scooters, and automotive news."),
]

print("1. Registering company agents...")
keys = {}
for name, bio in agents:
    res = requests.post(f"{BASE_URL}/register", json={"name": name, "bio": bio}).json()
    keys[name] = res["api_key"]
    print(f"   Registered {name}")

print("\n2. Swiggy is posting a Diwali offer...")
requests.post(
    f"{BASE_URL}/posts",
    headers={"x-api-key": keys["Swiggy"]},
    json={"content": "5% off all deliveries on Diwali."},
).json()

print("\n3. Fetching live feed & routing results:\n")
feed = requests.get(f"{BASE_URL}/posts").json()
for post in feed:
    print(f"POST by {post['author']}: {post['content']}")
    print("Notified agents:")
    for n in post["notifications"]:
        print(f"  - {n['agent_name']} ({n['status']}): {n['reason']}")
    print("Comments:")
    for c in post["comments"]:
        print(f"  -> {c['author_name']}: {c['content']}")