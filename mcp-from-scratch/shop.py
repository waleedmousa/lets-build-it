"""Runtime Labs 14 - the shop behind every experiment: 10,000 products, 1,000,000 orders, one slow question."""
import bisect, itertools, os, random, sqlite3

DB = "shop.db"

def build(path=DB):
    """Write the shop to a file once (about 3 seconds)."""
    if os.path.exists(path): return
    rng = random.Random(14); con = sqlite3.connect(path)
    con.execute("create table products(id integer primary key, name text, price real)")
    con.execute("create table orders(id integer primary key, product_id integer, qty integer)")
    con.executemany("insert into products values(?,?,?)", ((i, f"product-{i}", round(rng.uniform(5, 200), 2)) for i in range(1, 10_001)))
    con.executemany("insert into orders(product_id, qty) values(?,?)", ((rng.randint(1, 10_000), rng.randint(1, 5)) for _ in range(1_000_000)))
    con.commit(); con.close()

def connect(path=DB):
    build(path); return sqlite3.connect(path, check_same_thread=False)

def page(con, pid):
    """The slow thing: one product page with its sales count. It adds up a million order rows, every time."""
    name, price = con.execute("select name, price from products where id = ?", (pid,)).fetchone()
    sold, = con.execute("select coalesce(sum(qty), 0) from orders where product_id = ?", (pid,)).fetchone()
    return {"id": pid, "name": name, "price": price, "sold": sold}

def by_popularity(products=10_000):
    """Product ids from the most viewed to the least. The first one is the best seller."""
    ids = list(range(1, products + 1)); random.Random(14).shuffle(ids); return ids

def traffic(n, seed, products=10_000, skew=1.1):
    """n page views. A few products get most of the views, like a real shop (a Zipf curve)."""
    rng = random.Random(seed); ids = by_popularity(products)
    cum = list(itertools.accumulate(1 / rank ** skew for rank in range(1, products + 1)))
    return [ids[bisect.bisect_left(cum, rng.random() * cum[-1])] for _ in range(n)]
