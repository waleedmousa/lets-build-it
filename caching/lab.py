"""Runtime Labs 14 - caching. Five experiments on one shop: the win, the size, the stale price, the stampede, the speed bump."""
import socket, socketserver, statistics, sys, threading, time
from collections import OrderedDict
from multiprocessing import Process
import shop

con = shop.connect()
BEST = shop.by_popularity()[0]                             # the best seller: the product at the top of the popularity curve
ms = lambda t: (time.perf_counter() - t) * 1000

# ------------------------------------------------------------------ 1. the win: don't ask twice
def experiment_1():
    print("\n1. THE WIN: DON'T ASK TWICE")
    slow = []
    for _ in range(5): t = time.perf_counter(); first = shop.page(con, BEST); slow.append(ms(t))
    slow = statistics.median(slow)
    cache = {BEST: first}; n = 1_000_000; t = time.perf_counter()
    for _ in range(n): cache[BEST]
    fast = ms(t) / n
    print(f"   the product page, asked the database: {slow:.1f} ms   {first}")
    print(f"   the same page, read back from a dict:  {fast * 1e6:.0f} ns   ({slow / fast:,.0f}x faster)")
    views = shop.traffic(2000, 1)
    t = time.perf_counter()
    for pid in views: shop.page(con, pid)
    no_cache = ms(t) / 1000
    cache, asked = {}, 0; t = time.perf_counter()
    for pid in views:
        if pid not in cache: cache[pid] = shop.page(con, pid); asked += 1
    with_cache = ms(t) / 1000
    print(f"   2,000 page views, no cache:   2,000 database queries, {no_cache:.1f} s")
    print(f"   2,000 page views, with cache: {asked:,} database queries, {with_cache:.1f} s  (hit rate {100 * (1 - asked / 2000):.1f}%, {no_cache / with_cache:.1f}x faster)")
    print(f"   {asked} different products were asked for the first time. A cache only helps the second time.")

# ------------------------------------------------------------------ 2. the size: what to keep, what to throw out
class LRU:                                                   # least recently used: throw out whatever nobody asked for the longest
    def __init__(self, size): self.size, self.d, self.hits, self.asks = size, OrderedDict(), 0, 0
    def get(self, key, load):
        self.asks += 1
        if key in self.d: self.hits += 1; self.d.move_to_end(key); return self.d[key]
        self.d[key] = value = load(key)
        if len(self.d) > self.size: self.d.popitem(last=False)
        return value

class FIFO(LRU):                                             # first in, first out: throw out the oldest, even if it is the best seller
    def get(self, key, load):
        self.asks += 1
        if key in self.d: self.hits += 1; return self.d[key]
        self.d[key] = value = load(key)
        if len(self.d) > self.size: self.d.popitem(last=False)
        return value

def experiment_2():
    print("\n2. THE SIZE: WHAT TO KEEP")
    views = shop.traffic(100_000, 2); fake = lambda pid: pid          # only counting hits here, so no database needed
    unbounded = {}
    for pid in views: unbounded.setdefault(pid, pid)
    print(f"   100,000 page views, a cache with no limit: {len(unbounded):,} pages kept, and it never throws one away")
    for size in (10, 100, 1000, 10_000):
        c = LRU(size)
        for pid in views: c.get(pid, fake)
        print(f"   cache holds {size:6,} of 10,000 products ({100 * size / 10_000:5.1f}%): answers {100 * c.hits / c.asks:.1f}% of page views")
    lru, fifo = LRU(100), FIFO(100)
    for pid in views: lru.get(pid, fake); fifo.get(pid, fake)
    print(f"   same 100 slots, two ways to throw out: least recently used {100 * lru.hits / lru.asks:.1f}%  |  oldest first {100 * fifo.hits / fifo.asks:.1f}%")

# ------------------------------------------------------------------ 3. the stale price: how long is an answer true?
class TTL:                                                   # keep an answer for ttl seconds, then ask again
    def __init__(self, ttl): self.ttl, self.d, self.asked = ttl, {}, 0
    def get(self, key, load, now):
        if key in self.d and now - self.d[key][1] < self.ttl: return self.d[key][0]
        self.asked += 1; self.d[key] = (load(key), now); return self.d[key][0]
    def forget(self, key): self.d.pop(key, None)

def experiment_3():
    print("\n3. THE STALE PRICE")
    price = lambda pid: con.execute("select price from products where id = ?", (pid,)).fetchone()[0]
    old = price(BEST); new = round(old * 0.8, 2)
    print(f"   best seller costs ${old:.2f}. 10 views a second for 10 minutes. At second 100.5 the price drops to ${new:.2f}.")
    CHANGE = 1005                                            # the price changes between two refreshes, like it would in real life
    for label, ttl, forget in (("keep 5 minutes", 300, False), ("keep 1 minute", 60, False), ("keep 1 second", 1, False), ("keep 5 minutes + forget on change", 300, True)):
        con.execute("update products set price = ? where id = ?", (old, BEST)); cache, wrong = TTL(ttl), 0
        for tick in range(6000):                             # a simulated clock: tick / 10 seconds
            now = tick / 10
            if tick == CHANGE:
                con.execute("update products set price = ? where id = ?", (new, BEST))
                if forget: cache.forget(BEST)
            if cache.get(BEST, price, now) != (new if tick >= CHANGE else old): wrong += 1
        print(f"   {label:34s}: {wrong:5,} customers saw the old price | {cache.asked:4,} database queries (6,000 without a cache)")
    con.execute("update products set price = ? where id = ?", (old, BEST)); con.commit()

# ------------------------------------------------------------------ 4. the stampede: one answer expires, everybody asks at once
def experiment_4(crowd=50):
    print("\n4. THE STAMPEDE")
    def run(guarded):
        cache, lock, ran, waits = {}, threading.Lock(), [0], []
        def load():
            mine = shop.connect(); ran[0] += 1                # every request has its own database connection
            try: return shop.page(mine, BEST)
            finally: mine.close()
        def request(start):
            start.wait(); t = time.perf_counter()
            if BEST not in cache:
                if guarded:
                    with lock:                                # one goes to the database, the others wait for the answer
                        if BEST not in cache: cache[BEST] = load()
                else: cache[BEST] = load()
            waits.append(ms(t))
        start = threading.Event(); threads = [threading.Thread(target=request, args=(start,)) for _ in range(crowd)]
        for th in threads: th.start()
        t = time.perf_counter(); start.set()
        for th in threads: th.join()
        return ran[0], ms(t), max(waits)
    for label, guarded in (("no protection", False), ("one asks, the rest wait", True)):
        rounds = [run(guarded) for _ in range(5)]                 # five rounds, report the middle one
        ran, worst = rounds[0][0], statistics.median(r[2] for r in rounds)
        print(f"   {crowd} requests the instant the page expires, {label:24s}: slow query ran {ran:2d} times | last answer after {worst:6.0f} ms")

# ------------------------------------------------------------------ 5. break it: a key that never repeats, and a cache slower than the thing behind it
class Handler(socketserver.StreamRequestHandler):            # a tiny cache server: "get key" -> value, "set key value" -> ok
    store = {}
    def handle(self):
        for line in self.rfile:
            cmd, _, rest = line.decode().rstrip("\n").partition(" ")
            if cmd == "get": self.wfile.write((self.store.get(rest, "") + "\n").encode())
            else: k, _, v = rest.partition(" "); self.store[k] = v; self.wfile.write(b"ok\n")

def serve(port): socketserver.TCPServer.allow_reuse_address = True; socketserver.TCPServer(("127.0.0.1", port), Handler).serve_forever()

def experiment_5(port=14014):
    print("\n5. BREAK IT")
    views = shop.traffic(2000, 1); cache, asked = {}, 0
    for visitor, pid in enumerate(views):
        key = (pid, visitor)                                 # the bug: the visitor is part of the key, so no key ever repeats
        if key not in cache: cache[key] = pid; asked += 1
    print(f"   key = (product, visitor): 2,000 page views, {asked:,} database queries, hit rate {100 * (1 - asked / 2000):.1f}%, {len(cache):,} entries nobody will read again")
    server = Process(target=serve, args=(port,), daemon=True); server.start(); time.sleep(0.5)
    s = socket.create_connection(("127.0.0.1", port)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); f = s.makefile("rwb", buffering=0)
    def remote(cmd): f.write((cmd + "\n").encode()); return f.readline()
    remote(f"set {BEST} cached-page"); hop = []
    for _ in range(20_000): t = time.perf_counter(); remote(f"get {BEST}"); hop.append(ms(t) * 1000)
    quick = []
    for _ in range(20_000): t = time.perf_counter(); con.execute("select name, price from products where id = ?", (BEST,)).fetchone(); quick.append(ms(t) * 1000)
    slow = []
    for _ in range(5): t = time.perf_counter(); shop.page(con, BEST); slow.append(ms(t) * 1000)
    slow = statistics.median(slow)
    hop_us, quick_us = statistics.median(hop), statistics.median(quick)
    print(f"   one question to a cache server in another process (same machine): {hop_us:.0f} microseconds")
    print(f"   in front of the slow page ({slow:,.0f} microseconds): the cache is {slow / hop_us:,.0f}x faster. Keep it.")
    print(f"   in front of an indexed lookup ({quick_us:.1f} microseconds): the cache is {hop_us / quick_us:.0f}x SLOWER. It is a speed bump.")
    s.close(); server.terminate()

if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3", "4", "5"]
    for n in which: globals()["experiment_" + n]()
