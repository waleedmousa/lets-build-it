# Runtime Lab #6: a tiny payment system, written twice.
# JuniorShop is how most of us write it the first time. SeniorShop fixes five holes.
# Money is stored in a real database (SQLite) so the timing attack is a real one.
import hashlib, hmac, json, sqlite3, threading

PRICES = {"lamp": 4000, "kettle": 1999, "mug": 450}     # the shop's own price list, in cents
SECRET = b"only-the-shop-and-the-bank-know-this"        # used to sign messages from the bank

class Base:
    def __init__(self, path):
        self.path = path
        db = self.db()
        db.executescript("""create table if not exists cards(id text primary key, balance integer);
                            create table if not exists orders(id integer primary key, item text, paid integer, status text);
                            create table if not exists refunds(key text primary key, order_id integer, amount integer);
                            create table if not exists messages(id text primary key);""")
        db.commit()
        self.till = 0                 # money the shop has taken, in cents
        self.lock = threading.Lock()
    def db(self):                     # every caller gets its own connection, like every web request does
        return sqlite3.connect(self.path, timeout=30, isolation_level=None)
    def balance(self, card):
        return self.db().execute("select balance from cards where id=?", (card,)).fetchone()[0]

class JuniorShop(Base):
    # 1. the browser tells us the price
    def checkout(self, request):
        total = request["price"] * request["quantity"]
        self.till += total
        return total
    # 2. a refund request is simply obeyed, every time it arrives
    def refund(self, request):
        self.till -= request["amount"]
        return request["amount"]
    # 3. look at the gift card, THEN take the money: two steps
    def spend(self, card, amount):
        db = self.db()
        balance = db.execute("select balance from cards where id=?", (card,)).fetchone()[0]
        if balance < amount:
            return False
        db.execute("update cards set balance=? where id=?", (balance - amount, card))
        return True
    # 4. money as a decimal number, turned into cents at the last moment
    def to_cents(self, price):
        return int(price * 100)
    # 5. the bank says "paid": believe it
    def bank_says(self, body, signature=None):
        if '"status": "paid"' in body:
            return "SHIPPED"
        return "waiting"

class SeniorShop(Base):
    # 1. the browser only says WHAT and HOW MANY; the price comes from our own list
    def checkout(self, request):
        quantity = request["quantity"]
        if request["item"] not in PRICES or not isinstance(quantity, int) or not 1 <= quantity <= 20:
            raise ValueError("refused")
        total = PRICES[request["item"]] * quantity
        self.till += total
        return total
    # 2. every refund request carries a key; the same key is only ever paid once
    def refund(self, request):
        db = self.db()
        try:
            db.execute("insert into refunds values(?,?,?)", (request["key"], request["order"], request["amount"]))
        except sqlite3.IntegrityError:
            return 0                  # seen this key before: answer politely, pay nothing
        with self.lock:
            self.till -= request["amount"]
        return request["amount"]
    # 3. check and take in ONE step: the database does both or neither
    def spend(self, card, amount):
        done = self.db().execute("update cards set balance=balance-? where id=? and balance>=?", (amount, card, amount))
        return done.rowcount == 1
    # 4. money is whole cents from the first moment; text like "19.99" is read digit by digit
    def to_cents(self, price):
        whole, _, part = str(price).partition(".")
        return int(whole) * 100 + int((part + "00")[:2])
    # 5. only believe a message that carries the right signature
    def bank_says(self, body, signature=None):
        expected = hmac.new(SECRET, body.encode(), hashlib.sha256).hexdigest()
        if signature is None or not hmac.compare_digest(expected, signature):
            return "REFUSED"
        try:                          # idea 2 again: each message from the bank is handled once
            self.db().execute("insert into messages values(?)", (json.loads(body)["id"],))
        except sqlite3.IntegrityError:
            return "ALREADY HANDLED"
        return "SHIPPED" if '"status": "paid"' in body else "waiting"
