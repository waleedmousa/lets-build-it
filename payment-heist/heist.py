# Five robberies, each tried on the junior shop and on the senior shop. Every number printed here is measured.
import hashlib, hmac, json, os, tempfile, threading
from shop import JuniorShop, SeniorShop, PRICES, SECRET

R = {}
def fresh(Shop):
    return Shop(os.path.join(tempfile.mkdtemp(), "shop.db"))
def money(cents):
    return f"{cents / 100:,.2f}"

# ROBBERY 1: change the price in the browser. One lamp, real price 40.00, we send 0.01.
def robbery_1(Shop):
    shop, out = fresh(Shop), {}
    for name, request in (("cheap", {"item": "lamp", "price": 1, "quantity": 1}),
                          ("minus", {"item": "lamp", "price": PRICES["lamp"], "quantity": -3})):
        try:    out[name] = shop.checkout(request)
        except ValueError: out[name] = "refused"
    try:    out["honest"] = shop.checkout({"item": "lamp", "price": PRICES["lamp"], "quantity": 1})
    except ValueError: out["honest"] = "refused"
    return out

# ROBBERY 2: one real 40.00 purchase, then send the same refund request 25 times.
def robbery_2(Shop, times=25):
    shop = fresh(Shop)
    shop.checkout({"item": "lamp", "price": PRICES["lamp"], "quantity": 1})
    back = sum(shop.refund({"key": "refund-order-1", "order": 1, "amount": 4000}) for _ in range(times))
    return {"paid": 4000, "requests": times, "refunded": back, "till": shop.till}

# ROBBERY 3: a gift card with 50.00 on it. Two phones buy a 40.00 lamp at the same instant.
def robbery_3(Shop, rounds=1000):
    shop, both, lamps = fresh(Shop), 0, 0
    db = shop.db()
    for i in range(rounds):
        card = f"card{i}"
        db.execute("insert into cards values(?,?)", (card, 5000))
        start, got = threading.Barrier(2), []
        def phone():
            start.wait()
            got.append(shop.spend(card, 4000))
        pair = [threading.Thread(target=phone) for _ in range(2)]
        for t in pair: t.start()
        for t in pair: t.join()
        lamps += sum(got)
        both += sum(got) == 2
    return {"rounds": rounds, "both_went_through": both, "lamps_taken": lamps, "lamps_paid_for": rounds,
            "stolen": (lamps - rounds) * 4000}
def robbery_3_five_times(Shop):          # the same robbery five times over: the count moves, because it depends on timing
    runs = [robbery_3(Shop) for _ in range(5)]
    return dict(runs[0], five_runs=[r["both_went_through"] for r in runs])

# ROBBERY 4: no thief needed. Turn every price from 0.01 to 100.00 into cents.
def robbery_4(Shop):
    shop, short, examples = fresh(Shop), 0, []
    for cents in range(1, 10001):
        price = f"{cents // 100}.{cents % 100:02d}"
        got = shop.to_cents(float(price) if Shop is JuniorShop else price)
        if got != cents:
            short += 1
            if len(examples) < 6 or price in ("19.99", "4.35", "0.29"): examples.append([price, got])
    total = 0.0
    for _ in range(1_000_000): total += 0.10              # a million payments of ten cents, added as decimals
    return {"prices_tried": 10000, "prices_wrong": short, "examples": examples,
            "kettle_19_99_becomes": shop.to_cents(19.99 if Shop is JuniorShop else "19.99"),
            "million_dimes_as_decimals": repr(total), "million_dimes_as_cents": sum(10 for _ in range(1_000_000))}

# ROBBERY 5: never pay at all. Send the shop a message that looks like it came from the bank.
def robbery_5(Shop):
    shop = fresh(Shop)
    forged = '{"id": "message-77", "order": 77, "status": "paid"}'
    real = '{"id": "message-78", "order": 78, "status": "paid"}'
    real_signature = hmac.new(SECRET, real.encode(), hashlib.sha256).hexdigest()
    guesses = sum(shop.bank_says(forged, hashlib.sha256(str(i).encode()).hexdigest()) == "SHIPPED" for i in range(100000))
    return {"forged_no_signature": shop.bank_says(forged), "forged_100000_guessed_signatures_accepted": guesses,
            "real_message": shop.bank_says(real, real_signature),
            "real_message_sent_again": shop.bank_says(real, real_signature),
            "real_signature_on_changed_message": shop.bank_says(real.replace("78", "77"), real_signature),
            "signature_length_hex": len(real_signature), "real_message_text": real, "real_signature": real_signature}

for n, robbery in enumerate((robbery_1, robbery_2, robbery_3_five_times, robbery_4, robbery_5), 1):
    R[f"robbery_{n}"] = {"junior": robbery(JuniorShop), "senior": robbery(SeniorShop)}
    print(f"\nROBBERY {n}")
    for who in ("junior", "senior"):
        print(f"  {who}: {R[f'robbery_{n}'][who]}")
os.makedirs("logs", exist_ok=True)
json.dump(R, open("logs/results.json", "w"), indent=1)
print("\nsaved logs/results.json")
