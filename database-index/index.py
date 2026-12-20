"""Lab 13: find one row among 1,000,000. Count the checks a full scan needs and the pages a B-tree reads."""
import bisect, random, sqlite3, time
N, ORDER = 1_000_000, 100
random.seed(13); ids = random.sample(range(10_000_000, 99_999_999), N)       # 1,000,000 passenger numbers, shuffled
target = ids[734_112]
checks = next(i + 1 for i, v in enumerate(ids) if v == target)
print("full scan: rows checked before it was found:", f"{checks:,}", "| worst case:", f"{N:,}")
# a B-tree built bottom-up from the sorted keys: every node holds up to ORDER keys
keys_sorted = sorted(ids); level = [keys_sorted[i:i + ORDER] for i in range(0, N, ORDER)]; levels = [level]
while len(level) > 1:
    firsts = [n[0] for n in level]; level = [firsts[i:i + ORDER] for i in range(0, len(firsts), ORDER)]; levels.append(level)
levels.reverse()
print("b-tree: keys per node", ORDER, "| levels:", len(levels), "| nodes per level:", [len(l) for l in levels])
node, reads, cmp = 0, 0, 0
for d, lvl in enumerate(levels):
    keys = lvl[node]; reads += 1; i = bisect.bisect_right(keys, target) - 1; cmp += max(1, len(keys)).bit_length()
    if d == len(levels) - 1: found = keys[i] == target
    else: node = node * ORDER + i                                              # child number i of this node, on the next level down
print("b-tree lookup: nodes read:", reads, "| comparisons (binary search inside each node): about", cmp, "| found:", found)
# the same question to a real database
db = sqlite3.connect(":memory:"); db.execute("create table passengers (id integer, name text)")
db.executemany("insert into passengers values (?, ?)", ((v, f"p{v}") for v in ids)); q = "select name from passengers where id = ?"
print("sqlite plan without index:", db.execute("explain query plan " + q, (target,)).fetchall()[0][3])
t = time.perf_counter(); [db.execute(q, (target,)).fetchone() for _ in range(20)]; scan = (time.perf_counter() - t) / 20
t = time.perf_counter(); db.execute("create index by_id on passengers(id)"); build = time.perf_counter() - t
print("sqlite plan with index:   ", db.execute("explain query plan " + q, (target,)).fetchall()[0][3])
t = time.perf_counter(); [db.execute(q, (target,)).fetchone() for _ in range(20000)]; seek = (time.perf_counter() - t) / 20000
print(f"sqlite: scan {scan*1000:.1f} ms | with index {seek*1000:.4f} ms | {scan/seek:,.0f}x faster | building the index took {build:.2f} s")
print("sqlite plan for a query the index cannot help:", db.execute("explain query plan select name from passengers where id % 10 = 3").fetchall()[0][3])
