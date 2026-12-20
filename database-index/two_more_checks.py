"""Lab 13, two more checks: a passenger who is not there, and an index built on the function itself."""
import random, sqlite3, time
N = 1_000_000; random.seed(13); ids = random.sample(range(10_000_000, 99_999_999), N)
db = sqlite3.connect(":memory:"); db.execute("create table passengers (id integer, name text)")
db.executemany("insert into passengers values (?, ?)", ((v, f"p{v}") for v in ids))
plan = lambda q: db.execute("explain query plan " + q).fetchall()[0][3]
def ms(q, n): 
    t = time.perf_counter(); [db.execute(q).fetchall() for _ in range(n)]; return (time.perf_counter() - t) / n * 1000
missing = 55_555_555; assert missing not in set(ids)
q = f"select name from passengers where id = {missing}"; print("not on the list, no index:", plan(q), f"| {ms(q, 10):.1f} ms")
db.execute("create index by_id on passengers(id)"); print("not on the list, with index:", plan(q), f"| {ms(q, 5000):.4f} ms")
db.execute("create index by_name on passengers(name)"); q2 = "select id from passengers where lower(name) = 'p83786243'"
print("lower(name), index on name:", plan(q2), f"| {ms(q2, 5):.1f} ms")
db.execute("create index by_lower_name on passengers(lower(name))"); print("lower(name), index on lower(name):", plan(q2), f"| {ms(q2, 5000):.4f} ms")
