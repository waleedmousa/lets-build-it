"""Lab 13 extras: a sorted list, how the tree grows, what an index costs on writes, and queries that waste it."""
import random, sqlite3, time
N = 1_000_000
random.seed(13); ids = random.sample(range(10_000_000, 99_999_999), N); target = ids[734_112]
s = sorted(ids); lo, hi, checks = 0, N - 1, 0
while lo <= hi:
    mid = (lo + hi) // 2; checks += 1
    if s[mid] == target: break
    if s[mid] < target: lo = mid + 1
    else: hi = mid - 1
print("sorted list, halving search: checks to find the target:", checks)
missing = 55_555_555
while missing in set(ids[:0]) or missing in s[:0]: missing += 1
print("full scan for a number that is not there: rows checked", sum(1 for v in ids if v != missing) if missing not in set(ids) else "present")
def levels(n, order=100):
    l = 1; cap = order
    while cap < n: cap *= order; l += 1
    return l
for n in (1_000_000, 10_000_000, 100_000_000, 1_000_000_000): print(f"rows {n:>13,}: signs to read with 100 keys per sign = {levels(n)}")
def timed_insert(n_indexes, rows=200_000):
    db = sqlite3.connect(":memory:"); db.execute("create table p (id integer, name text, a integer, b integer, c integer, d integer)")
    for k, col in enumerate(["id", "name", "a", "b", "c"][:n_indexes]): db.execute(f"create index i{k} on p({col})")
    r = random.Random(1); data = [(r.randrange(10**8), f"p{r.randrange(10**8)}", r.randrange(10**6), r.randrange(10**6), r.randrange(10**6), i) for i in range(rows)]
    t = time.perf_counter(); db.executemany("insert into p values (?,?,?,?,?,?)", data); db.commit(); return time.perf_counter() - t
for k in (0, 1, 5):
    ts = sorted(timed_insert(k) for _ in range(3)); print(f"insert 200,000 rows with {k} indexes: {ts[1]:.2f} s (middle of 3 runs)")
db = sqlite3.connect(":memory:"); db.execute("create table passengers (id integer, name text)")
db.executemany("insert into passengers values (?, ?)", ((v, f"p{v}") for v in ids)); db.execute("create index by_id on passengers(id)"); db.execute("create index by_name on passengers(name)")
plan = lambda q: db.execute("explain query plan " + q).fetchall()[0][3]
for q in ("select name from passengers where id = 83786243", "select name from passengers where id % 10 = 3", "select name from passengers where id + 0 = 83786243",
          "select id from passengers where name = 'p83786243'", "select id from passengers where lower(name) = 'p83786243'", "select id from passengers where name like '%786243'",
          "select name from passengers where id between 83786243 and 83787243"):
    t = time.perf_counter(); n = len(db.execute(q).fetchall()); print(f"{plan(q):55s} | {(time.perf_counter()-t)*1000:9.3f} ms | rows {n:>6} | {q[q.index('where'):]}")
