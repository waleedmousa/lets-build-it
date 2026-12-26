"""Runtime Labs 16 - the N+1 query. One page, one innocent loop, 1,001 questions to the database."""
import json, socket, socketserver, statistics, sys, time
from multiprocessing import Process
import shop

ms = lambda t: (time.perf_counter() - t) * 1000

class Local:                                                 # the database inside our own program: no trip at all
    def __init__(self): self.con, self.count, self.log = shop.connect(), 0, []
    def q(self, sql, *args): self.count += 1; self.log.append(sql); return self.con.execute(sql, args).fetchall()

class Handler(socketserver.StreamRequestHandler):            # a tiny database server: one line of SQL in, the rows out
    con = None; delay = 0.0
    def handle(self):
        Handler.con = Handler.con or shop.connect()
        for line in self.rfile:
            sql, args = json.loads(line)
            if Handler.delay: time.sleep(Handler.delay)      # pretend the database lives further away
            self.wfile.write((json.dumps(Handler.con.execute(sql, args).fetchall()) + "\n").encode())

def serve(port, delay): Handler.delay = delay; socketserver.TCPServer.allow_reuse_address = True; socketserver.TCPServer(("127.0.0.1", port), Handler).serve_forever()

class Remote(Local):                                         # the database as a server: every question is a round trip
    def __init__(self, port, delay=0.0):
        self.server = Process(target=serve, args=(port, delay), daemon=True); self.server.start(); time.sleep(0.6)
        self.s = socket.create_connection(("127.0.0.1", port)); self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1); self.f = self.s.makefile("rwb", buffering=0); self.count, self.log = 0, []
    def q(self, sql, *args): self.count += 1; self.log.append(sql); self.f.write((json.dumps([sql, args]) + "\n").encode()); return [tuple(r) for r in json.loads(self.f.readline())]
    def close(self): self.s.close(); self.server.terminate()

# ---- a tiny ORM by hand: the code that makes N+1 invisible
class Product:
    def __init__(self, db, row): self.db = db; self.id, self.name, self.price, self.supplier_id = row
    @property
    def supplier(self): return self.db.q("select name from suppliers where id = ?", self.supplier_id)[0][0]      # looks like an attribute. It is a query.

class Order:
    def __init__(self, db, row): self.db = db; self.id, self.product_id, self.qty = row
    @property
    def product(self): return Product(self.db, self.db.q("select id, name, price, supplier_id from products where id = ?", self.product_id)[0])   # so does this

LATEST = "select id, product_id, qty from orders order by id desc limit 1000"

def page_lazy(db):                                           # the page everyone writes first
    return [(o.id, o.product.name, o.qty) for o in [Order(db, r) for r in db.q(LATEST)]]

def page_join(db):                                           # fix 1: ask once, let the database match them up
    return db.q("select o.id, p.name, o.qty from orders o join products p on p.id = o.product_id order by o.id desc limit 1000")

def page_batch(db):                                          # fix 2: two questions. All the orders, then all their products at once
    orders = db.q(LATEST); ids = sorted({r[1] for r in orders})
    names = dict(db.q(f"select id, name from products where id in ({','.join('?' * len(ids))})", *ids))
    return [(oid, names[pid], qty) for oid, pid, qty in orders]

def timed(db, page, repeat=5):
    waits = []
    for _ in range(repeat): db.count = 0; db.log.clear(); t = time.perf_counter(); rows = page(db); waits.append(ms(t))
    return statistics.median(waits), db.count, rows

def experiment_1():
    print("\n1. THE INNOCENT LOOP")
    db = Local(); wait, count, rows = timed(db, page_lazy)
    print(f"   the page: the latest 1,000 orders with their product names. Lines of code that mention the database: 1")
    print(f"   questions the database actually got: {count:,}")
    print(f"   the first three: {db.log[0][:60]}... | {db.log[1][:50]}... | {db.log[2][:50]}...")
    print(f"   database inside the program: {wait:.1f} ms. Looks fine. That is the trap.")

def experiment_2(ports=(16016, 16017)):
    print("\n2. THE TRIP")
    for label, port, delay in (("database is a server on the same machine", ports[0], 0.0), ("database is 1 ms away (another server, same building)", ports[1], 0.001)):
        db = Remote(port, delay); results = {name: timed(db, page, 3) for name, page in (("lazy", page_lazy), ("join", page_join), ("batch", page_batch))}
        assert sorted(results["lazy"][2]) == sorted(results["join"][2]) == sorted(results["batch"][2])        # the three pages show the same thing
        print(f"   {label}:")
        for name, said in (("lazy", "the innocent loop"), ("join", "one JOIN"), ("batch", "two questions (orders, then their products)")):
            wait, count, _ = results[name]; print(f"      {said:44s}: {count:5,} questions, {wait:8.1f} ms")
        print(f"      the loop is {results['lazy'][0] / results['join'][0]:.0f}x slower than the JOIN"); db.close()

class Budget:                                                # a test that fails when a page asks too many questions
    def __init__(self, db, most): self.db, self.most = db, most
    def __enter__(self): self.db.count = 0; return self
    def __exit__(self, *exc):
        if self.db.count > self.most: raise AssertionError(f"this page asked the database {self.db.count:,} questions. The budget is {self.most}.")

def experiment_3():
    print("\n3. CATCH IT")
    db = Local()
    for name, page in (("page_lazy", page_lazy), ("page_join", page_join), ("page_batch", page_batch)):
        try:
            with Budget(db, 5): page(db)
            print(f"   test {name:10s}: passed ({db.count} questions)")
        except AssertionError as problem: print(f"   test {name:10s}: FAILED - {problem}")
    db.count = 0; db.log.clear(); page_lazy(db); shapes = {}
    for sql in db.log: shapes[sql] = shapes.get(sql, 0) + 1
    worst = max(shapes, key=shapes.get); print(f"   the fingerprint in the log: the same question {shapes[worst]:,} times, only the number changes: {worst}")

def experiment_4():
    print("\n4. IT GROWS")
    db = Local()
    def two_deep(db): return [(o.id, o.product.name, o.product.supplier) for o in [Order(db, r) for r in db.q(LATEST)]]
    _, count, _ = timed(db, two_deep, 1); print(f"   add the supplier's name to each row (order.product.supplier): {count:,} questions")
    def careful(db): return [(o.id, p.name, p.supplier) for o in [Order(db, r) for r in db.q(LATEST)] for p in [o.product]]
    _, count, _ = timed(db, careful, 1); print(f"   same page, product fetched once per row instead of twice:      {count:,} questions")
    one = db.q("select o.id, p.name, s.name from orders o join products p on p.id = o.product_id join suppliers s on s.id = p.supplier_id order by o.id desc limit 1000")
    print(f"   one question with two JOINs:                                   1 question, {len(one):,} rows")
    for n in (10, 100, 1000, 10000):
        db.count = 0; [Order(db, r).product.name for r in db.q(f"select id, product_id, qty from orders order by id desc limit {n}")]
        print(f"      a page of {n:6,} rows -> {db.count:6,} questions")

def experiment_5():
    print("\n5. BREAK THE FIX")
    db = Local()
    rows = db.q("select p.id, i.url, r.stars from products p join images i on i.product_id = p.id join reviews r on r.product_id = p.id where p.id <= 100")
    wrong = db.q("select p.id, count(r.id), count(i.id) from products p join images i on i.product_id = p.id join reviews r on r.product_id = p.id where p.id = 1")[0]
    print(f"   one big JOIN: 100 products with their 5 images and their 20 reviews -> {len(rows):,} rows came back ({len(rows) // 100} per product)")
    print(f"   and the counts from that JOIN for product 1: {wrong[1]} reviews, {wrong[2]} images. The truth: 20 reviews, 5 images.")
    db.count = 0; products = db.q("select id, name from products where id <= 100"); images = db.q("select product_id, url from images where product_id <= 100"); reviews = db.q("select product_id, stars from reviews where product_id <= 100")
    print(f"   three questions instead (products, their images, their reviews): {len(products)} + {len(images)} + {len(reviews)} = {len(products) + len(images) + len(reviews):,} rows, every count right")
    ids = list(range(1, 50_001))
    try: db.q(f"select count(*) from products where id in ({','.join('?' * len(ids))})", *ids); print("   50,000 ids in one IN list: worked")
    except Exception as problem: print(f"   50,000 ids in one IN list: {type(problem).__name__}: {problem}")
    found = sum(db.q(f"select count(*) from products where id in ({','.join('?' * len(chunk))})", *chunk)[0][0] for chunk in (ids[i:i + 1000] for i in range(0, len(ids), 1000)))
    print(f"   the same 50,000 ids, 1,000 at a time: 50 questions, {found:,} products found")

def bench_a():
    print("\nA. N+1 TIMES A SLOW QUESTION")
    db = Local(); ids = list(range(1, 101)); marks = ",".join("?" * 100)
    t = time.perf_counter(); loop = {pid: db.q("select coalesce(sum(qty), 0) from orders where product_id = ?", pid)[0][0] for pid in ids}; slow = ms(t)
    t = time.perf_counter(); once = dict(db.q(f"select product_id, sum(qty) from orders where product_id in ({marks}) group by product_id", *ids)); one = ms(t)
    assert loop == once
    print(f"   units sold for 100 products, one question each (each adds up 1,000,000 rows): {slow / 1000:.1f} s")
    print(f"   units sold for 100 products, one question with GROUP BY:                     {one:.0f} ms  ({slow / one:.0f}x faster)")
    db.con.execute("create index if not exists orders_by_product on orders(product_id)")
    t = time.perf_counter(); [db.q("select coalesce(sum(qty), 0) from orders where product_id = ?", pid) for pid in ids]; indexed = ms(t)
    t = time.perf_counter(); db.q(f"select product_id, sum(qty) from orders where product_id in ({marks}) group by product_id", *ids); indexed_one = ms(t)
    print(f"   add the Lab 13 index. The loop: {indexed:.1f} ms. One question: {indexed_one:.1f} ms. The index made the loop bearable. It is still 100 trips.")
    db.con.execute("drop index orders_by_product")

def bench_b():
    print("\nB. PAGE 50,000")
    db = Local(); deep, key = [], []
    for _ in range(5):
        t = time.perf_counter(); a = db.q("select id, product_id from orders order by id limit 20 offset 999980"); deep.append(ms(t))
        t = time.perf_counter(); b = db.q("select id, product_id from orders where id > ? order by id limit 20", 999980); key.append(ms(t))
    t = time.perf_counter(); db.q("select id, product_id from orders order by id limit 20 offset 0"); first = ms(t)
    assert a == b
    print(f"   page 1 with OFFSET: {first:.3f} ms | page 50,000 with OFFSET 999,980: {statistics.median(deep):.1f} ms | the same page with 'where id > the last one I saw': {statistics.median(key):.3f} ms ({statistics.median(deep) / statistics.median(key):,.0f}x)")

def bench_c():
    print("\nC. SELECT STAR")
    db = Local(); res = {}
    for label, cols in (("select *", "*"), ("select id, name", "id, name")):
        waits = []
        for _ in range(5): t = time.perf_counter(); rows = db.q(f"select {cols} from products where id <= 1000"); waits.append(ms(t))
        res[label] = (statistics.median(waits), len(json.dumps(rows)))
        print(f"   1,000 products, {label:16s}: {res[label][1] / 1000:8,.0f} KB travelling, {res[label][0]:.2f} ms")
    print(f"   the page shows two columns. select * carried {res['select *'][1] / res['select id, name'][1]:.0f}x more data to show them.")

if __name__ == "__main__":
    for n in sys.argv[1:] or ["1", "2", "3", "4", "5", "a", "b", "c"]: globals()[("experiment_" if n.isdigit() else "bench_") + n]()
