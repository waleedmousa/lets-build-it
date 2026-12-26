"""Runtime Labs 14 - the expert bench. Six things that only show up in production, measured on the same shop."""
import random, statistics, sys, threading, time
from collections import OrderedDict, Counter
import shop
from lab import LRU, BEST, con, ms

# ------------------------------------------------------------------ A. the average lies: look at the slowest 1%
def bench_a():
    print("\nA. THE AVERAGE LIES")
    views = shop.traffic(2000, 1); cache, waits = {}, []
    for pid in views:
        t = time.perf_counter()
        if pid not in cache: cache[pid] = shop.page(con, pid)
        cache[pid]; waits.append(ms(t))
    waits.sort()
    print(f"   2,000 views with the cache: average {statistics.mean(waits):.1f} ms | middle view {waits[1000] * 1000:.1f} microseconds | slowest 1% wait {waits[1980]:.0f} ms or more")
    print(f"   {sum(w > 5 for w in waits)} of 2,000 views ({100 * sum(w > 5 for w in waits) / 2000:.1f}%) still paid the full trip")

# ------------------------------------------------------------------ B. the dead link: asking for something that is not there
def bench_b():
    print("\nB. THE DEAD LINK")
    def find(pid):
        row = con.execute("select name, price from products where id = ?", (pid,)).fetchone()
        return None if row is None else {"name": row[0], "price": row[1]}
    dead = [20_001 + i for i in range(20)]; rng = random.Random(3); asks = [rng.choice(dead) for _ in range(2000)]   # 20 deleted products, still linked from an old ad
    cache, trips = {}, 0
    for pid in asks:
        if pid not in cache:
            trips += 1; page = find(pid)
            if page is not None: cache[pid] = page                # the usual code: only keep real answers
    print(f"   2,000 clicks on 20 dead links, keeping only real answers: {trips:,} trips to the database, hit rate 0.0%")
    cache, trips = {}, 0
    for pid in asks:
        if pid not in cache: trips += 1; cache[pid] = find(pid)   # keep "not there" too (give it a short lifetime in real code)
    print(f"   2,000 clicks on 20 dead links, keeping 'not there' too:  {trips:,} trips to the database")

# ------------------------------------------------------------------ C. everything expires together
def bench_c(rate=1000, seconds=600, ttl=300):
    print("\nC. EVERYTHING EXPIRES TOGETHER")
    hot = shop.by_popularity()[:1000]; views = shop.traffic(rate * seconds, 5)
    for label, spread in (("every lifetime exactly 5 minutes", 0.0), ("lifetimes between 4 and 6 minutes", 0.2)):
        rng = random.Random(9); life = lambda: ttl * (1 + rng.uniform(-spread, spread))
        expires = {pid: life() for pid in hot}                      # the warm-up script loads the 1,000 best sellers at second 0
        per_second = Counter()
        for i, pid in enumerate(views):
            now = i / rate
            if expires.get(pid, -1) <= now: per_second[int(now)] += 1; expires[pid] = now + life()
        after = range(60, seconds)                                  # skip the first minute, while the shelf is still filling
        worst = max(after, key=lambda s: per_second[s]); calm = statistics.median(per_second[s] for s in after)
        print(f"   {label:34s}: a normal second {calm:.0f} trips | worst second {per_second[worst]:,} trips (second {worst}) | {per_second[worst] / calm:.0f}x a normal second")

# ------------------------------------------------------------------ D. the crawler: a visitor who reads every page once
class Doorkeeper(LRU):                                               # only shelve a product the second time somebody asks for it
    def __init__(self, size, memory=1000): super().__init__(size); self.seen = OrderedDict(); self.memory = memory
    def get(self, key, load):
        self.asks += 1
        if key in self.d: self.hits += 1; self.d.move_to_end(key); return self.d[key]
        if key in self.seen:
            self.d[key] = load(key)
            if len(self.d) > self.size: self.d.popitem(last=False)
        else:
            self.seen[key] = 1
            if len(self.seen) > self.memory: self.seen.popitem(last=False)
        return load(key)

def bench_d():
    print("\nD. THE CRAWLER")
    views = shop.traffic(100_000, 2); every = list(range(1, 10_001)); fake = lambda pid: pid
    def run(cache, crawler):
        hits = 0
        for i, pid in enumerate(views):
            before = cache.hits; cache.get(pid, fake); hits += cache.hits - before
            if crawler: cache.get(every[i % 10_000], fake)             # one crawler page between every two customers
        return 100 * hits / len(views)
    print(f"   100 slots, customers only:                         {run(LRU(100), False):.1f}% of customer views answered")
    print(f"   100 slots, plus a crawler reading every page:      {run(LRU(100), True):.1f}%")
    print(f"   100 slots, crawler, shelve only on the second ask: {run(Doorkeeper(100), True):.1f}%")
    print(f"   100 slots, no crawler, shelve only on the second ask: {run(Doorkeeper(100), False):.1f}%")

# ------------------------------------------------------------------ E. the key that is too short: someone else's page
def bench_e():
    print("\nE. SOMEONE ELSE'S PAGE")
    views = shop.traffic(2000, 1); rng = random.Random(4); visitors = [f"visitor-{rng.randrange(500)}" for _ in views]
    render = lambda pid, who: f"Hello {who}, product-{pid}"            # the page now greets the visitor by name
    cache, wrong = {}, 0
    for pid, who in zip(views, visitors):
        if pid not in cache: cache[pid] = render(pid, who)             # the bug: the page depends on the visitor, the key does not
        if who not in cache[pid].split(",")[0].split(): wrong += 1
    print(f"   key = product, page greets the visitor: {wrong:,} of 2,000 visitors were greeted with someone else's name ({100 * wrong / 2000:.1f}%)")
    print(f"   hit rate stayed at {100 * (1 - len(cache) / 2000):.1f}%. The speed chart cannot see this one either.")

# ------------------------------------------------------------------ F. serve the old answer while one request refreshes it
def bench_f(crowd=50):
    print("\nF. SERVE THE OLD ONE WHILE YOU FETCH THE NEW ONE")
    rounds = []
    for _ in range(5):
        cache = {BEST: (shop.page(con, BEST), "expired")}; refreshing = threading.Lock(); waits = []; ran = [0]
        def request(start):
            start.wait(); t = time.perf_counter(); value, state = cache[BEST]
            if state == "expired" and refreshing.acquire(blocking=False):     # one request goes; nobody waits for it
                mine = shop.connect(); ran[0] += 1; cache[BEST] = (shop.page(mine, BEST), "fresh"); mine.close()
            waits.append(ms(t))
        start = threading.Event(); ths = [threading.Thread(target=request, args=(start,)) for _ in range(crowd)]
        for th in ths: th.start()
        start.set()
        for th in ths: th.join()
        waits.sort(); rounds.append((ran[0], waits[crowd - 2], waits[-1]))
    ran = rounds[0][0]; others = statistics.median(r[1] for r in rounds); one = statistics.median(r[2] for r in rounds)
    print(f"   {crowd} requests on an expired best seller: slow query ran {ran} time | 49 were answered within {others:.2f} ms with the old page | the one that refreshed took {one:.0f} ms")

if __name__ == "__main__":
    for n in (sys.argv[1:] or "abcdef"): globals()["bench_" + n]()
