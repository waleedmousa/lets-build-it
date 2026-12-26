"""Runtime Labs 16 - the shop grows up: suppliers, images, reviews. Built on the same 10,000 products and 1,000,000 orders as Labs 13-15."""
import os, random, shutil, sqlite3
import base_shop

DB = "shop16.db"

def build(path=DB):
    if os.path.exists(path): return
    base_shop.build("shop.db"); shutil.copy("shop.db", path)
    rng = random.Random(16); con = sqlite3.connect(path)
    con.execute("create table suppliers(id integer primary key, name text, country text)")
    con.executemany("insert into suppliers values(?,?,?)", ((i, f"supplier-{i}", rng.choice(["EG", "SA", "DE", "CN", "TR"])) for i in range(1, 201)))
    con.execute("alter table products add column supplier_id integer"); con.execute("alter table products add column description text")
    con.executemany("update products set supplier_id = ?, description = ? where id = ?", ((rng.randint(1, 200), "A long product description. " * 40, i) for i in range(1, 10_001)))
    con.execute("create table images(id integer primary key, product_id integer, url text)")
    con.executemany("insert into images(product_id, url) values(?,?)", ((p, f"/img/{p}-{k}.jpg") for p in range(1, 10_001) for k in range(5)))
    con.execute("create table reviews(id integer primary key, product_id integer, stars integer)")
    con.executemany("insert into reviews(product_id, stars) values(?,?)", ((p, rng.randint(1, 5)) for p in range(1, 10_001) for _ in range(20)))
    con.execute("create index images_by_product on images(product_id)"); con.execute("create index reviews_by_product on reviews(product_id)")
    con.commit(); con.close()

def connect(path=DB): build(path); return sqlite3.connect(path, check_same_thread=False)
