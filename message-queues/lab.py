"""Runtime Labs 17 - message queues. A queue built by hand on SQLite, then every way it loses, repeats or jams an order."""
import os, random, sqlite3, statistics, sys, threading, time
from collections import Counter, deque
from multiprocessing import Process

# ------------------------------------------------------------------ the queue, by hand: a table and three moves
class Queue:
    def __init__(self, path=":memory:", timeout=30.0, max_attempts=None):
        self.con = sqlite3.connect(path, isolation_level=None, check_same_thread=False); self.timeout, self.max_attempts = timeout, max_attempts
        self.con.execute("create table if not exists messages(id integer primary key, body text, attempts integer default 0, hidden_until real default 0)")
        self.con.execute("create table if not exists dead_letters(id integer, body text, attempts integer, reason text)")
    def send(self, body): self.con.execute("insert into messages(body) values(?)", (body,))
    def receive(self, now):                                   # take the oldest visible message and hide it for a while. It is NOT deleted yet.
        row = self.con.execute("select id, body, attempts from messages where hidden_until <= ? order by id limit 1", (now,)).fetchone()
        if row: self.con.execute("update messages set attempts = attempts + 1, hidden_until = ? where id = ?", (now + self.timeout, row[0]))
        return row
    def done(self, mid): self.con.execute("delete from messages where id = ?", (mid,))        # the acknowledgement: only now is it gone
    def bury(self, mid, reason):                               # give up on a message, but keep it where a person can read it
        self.con.execute("insert into dead_letters select id, body, attempts, ? from messages where id = ?", (reason, mid)); self.done(mid)
    def waiting(self): return self.con.execute("select count(*) from messages").fetchone()[0]

# ------------------------------------------------------------------ 1. why a queue at all
def experiment_1():
    print("\n1. THE CHECKOUT THAT WAITS")
    def email(order): time.sleep(0.020)                        # three pretend jobs, 20 ms each
    def invoice(order): time.sleep(0.020)
    def warehouse(order): time.sleep(0.020)
    waits = []
    for order in range(50): t = time.perf_counter(); email(order); invoice(order); warehouse(order); waits.append((time.perf_counter() - t) * 1000)
    print(f"   50 checkouts, the three jobs done while the customer waits: each customer waits {statistics.median(waits):.0f} ms")
    q = Queue(); waits = []
    for order in range(50): t = time.perf_counter(); q.send(f"order {order}"); waits.append((time.perf_counter() - t) * 1000)
    print(f"   50 checkouts, the jobs written on a queue instead:          each customer waits {statistics.median(waits) * 1000:.0f} microseconds, {q.waiting()} jobs waiting for a worker")
    failed = 0
    for order in range(50):
        try: raise ConnectionError("email service is down")    # the email service is down for an hour
        except ConnectionError: failed += 1
    print(f"   email service down, jobs done in the checkout: {failed} of 50 customers cannot buy")
    print(f"   email service down, jobs on the queue:          0 of 50 customers notice. 50 emails wait.")

# ------------------------------------------------------------------ 2. the order that vanished: a queue that lives in memory
def memory_app(orders, shipped_path):
    queue = deque(orders)                                      # the queue is a list in this program's memory
    with open(shipped_path, "a") as shipped:
        while queue: shipped.write(f"{queue.popleft()}\n"); shipped.flush(); time.sleep(0.001)

def durable_worker(db_path, shipped_path):
    q = Queue(db_path)
    with open(shipped_path, "a") as shipped:
        while (m := q.receive(time.time())): shipped.write(f"{m[1]}\n"); shipped.flush(); time.sleep(0.001); q.done(m[0])

def kill_at(proc, shipped_path, n):
    while not os.path.exists(shipped_path) or sum(1 for _ in open(shipped_path)) < n: time.sleep(0.002)
    proc.kill(); proc.join()

def experiment_2():
    print("\n2. THE ORDER THAT VANISHED")
    for f in ("shipped_memory.txt", "shipped_durable.txt", "queue.db"):
        if os.path.exists(f): os.remove(f)
    orders = [f"order-{i}" for i in range(1, 1001)]
    p = Process(target=memory_app, args=(orders, "shipped_memory.txt")); p.start(); kill_at(p, "shipped_memory.txt", 400)
    shipped = len(set(open("shipped_memory.txt").read().split()))
    print(f"   queue in memory, 1,000 orders, the program is killed mid-way: {shipped} shipped, {1000 - shipped} orders gone. No error, no log, nothing to retry.")
    q = Queue("queue.db")
    for o in orders: q.send(o)
    p = Process(target=durable_worker, args=("queue.db", "shipped_durable.txt")); p.start(); kill_at(p, "shipped_durable.txt", 400)
    before = len(set(open("shipped_durable.txt").read().split())); left = Queue("queue.db", timeout=0).waiting()
    p = Process(target=durable_worker_restart, args=("queue.db", "shipped_durable.txt")); p.start(); p.join()
    lines = open("shipped_durable.txt").read().split(); c = Counter(lines)
    print(f"   queue on disk, same kill: {before} shipped before the crash, {left} still safely on the queue")
    print(f"   start the worker again, a minute later: {len(c):,} of 1,000 orders shipped, {1000 - len(c)} lost. Shipped twice: {sum(v > 1 for v in c.values())}")

def durable_worker_restart(db_path, shipped_path):
    q = Queue(db_path, timeout=0)                               # a minute later: whatever the dead worker was holding is visible again
    with open(shipped_path, "a") as shipped:
        while (m := q.receive(time.time() + 60)): shipped.write(f"{m[1]}\n"); shipped.flush(); q.done(m[0])

# ------------------------------------------------------------------ 3 and 4. when do you cross it off the list?
class Crash(Exception): pass

def run_workers(strategy, n=1000, crash_rate=0.05, seed=17):
    """A worker that dies now and then: before the email is sent, or after it is sent but before it says 'done'."""
    rng = random.Random(seed); q = Queue(timeout=0); sent = Counter(); seen = set(); blocked = 0
    for i in range(n): q.send(f"order-{i}")
    while (m := q.receive(1)):
        mid, body, _ = m
        try:
            if strategy == "cross off first": q.done(mid)
            if rng.random() < crash_rate / 2: raise Crash("before the work")
            if strategy == "done + remember" and body in seen: blocked += 1
            else: sent[body] += 1; seen.add(body)                                   # the work: send the email
            if rng.random() < crash_rate / 2: raise Crash("after the work, before 'done'")
            if strategy != "cross off first": q.done(mid)
        except Crash: pass                                                          # the worker restarts and takes the next visible message
    return n - len(sent), sum(v > 1 for v in sent.values()), blocked

def experiment_3():
    print("\n3. WHEN DO YOU CROSS IT OFF?")
    lost, twice, _ = run_workers("cross off first"); print(f"   cross it off, then do the work (worker dies on about 5% of jobs): {lost} of 1,000 emails never sent, {twice} sent twice")
    lost, twice, _ = run_workers("done after work"); print(f"   do the work, then cross it off:                                    {lost} never sent, {twice} sent twice")

def experiment_4():
    print("\n4. TWICE")
    lost, twice, blocked = run_workers("done + remember"); print(f"   do the work, cross it off, and remember what you already did:      {lost} never sent, {twice} sent twice ({blocked} repeats arrived and were refused)")

# ------------------------------------------------------------------ 5. the poison message
def experiment_5():
    print("\n5. BREAK IT: ONE BAD MESSAGE")
    def work(body):
        qty = body.split("qty=")[1]; return int(qty)             # message 7 says qty=three
    for label, max_attempts in (("retry forever", None), ("3 tries, then set it aside", 3)):
        q = Queue(timeout=0, max_attempts=max_attempts); handled = 0; steps = 0
        for i in range(1, 1001): q.send(f"order-{i} qty={'three' if i == 7 else 2}")
        while steps < 100_000 and (m := q.receive(1)):
            steps += 1; mid, body, attempts = m
            try: work(body); q.done(mid); handled += 1
            except ValueError as problem:
                if max_attempts and attempts + 1 >= max_attempts: q.bury(mid, str(problem))
        dead = q.con.execute("select id, attempts, reason from dead_letters").fetchall()
        tries = q.con.execute("select attempts from messages where id = 7").fetchone()
        print(f"   {label:28s}: {handled:,} of 1,000 orders handled | message 7 tried {tries[0] if tries else dead[0][1]:,} times | set aside: {dead if dead else 'nothing'}")

# ------------------------------------------------------------------ the expert bench
def bench_a():
    print("\nA. THE QUEUE THAT ONLY GROWS")
    for workers in (1, 2):
        arrive, finish = 120, 100 * workers                      # 120 orders a second come in. One worker handles 100 a second.
        line = [f"after {minutes:2d} min: {max(0, (arrive - finish) * minutes * 60):6,} waiting, a new order waits {max(0, (arrive - finish) * minutes * 60) / finish:5.0f} s" for minutes in (1, 10, 60)]
        print(f"   {workers} worker{'s' if workers > 1 else ' '}: " + " | ".join(line))

def bench_b():
    print("\nB. THE TIMEOUT THAT IS TOO SHORT")
    for timeout in (2, 10):
        q = Queue(timeout=timeout); done = Counter()
        for i in range(100): q.send(f"order-{i}")
        workers = [None, None]; now = 0.0                          # two workers, each job takes 3 seconds, nobody crashes
        while q.waiting() or any(workers):
            for w in range(2):
                if workers[w] and workers[w][1] <= now: mid, _ = workers[w][0], None; done[workers[w][2]] += 1; q.done(workers[w][0]); workers[w] = None
                if workers[w] is None and (m := q.receive(now)): workers[w] = (m[0], now + 3, m[1])
            now += 0.5
        print(f"   job takes 3 s, message hidden for {timeout:2d} s, two workers, zero crashes: {sum(v > 1 for v in done.values())} of 100 jobs done twice, {sum(done.values())} runs in total")

def bench_c():
    print("\nC. THE RETRY STORM")
    rng = random.Random(3)
    def simulate(next_try):
        calls = Counter(); due = [(0, i, 0) for i in range(1000)]              # 1,000 jobs call a payment service that is down for 30 seconds. Time is counted in tenths of a second.
        import heapq; heapq.heapify(due)
        while due:
            t, i, attempt = heapq.heappop(due); calls[t // 10] += 1
            if t < 300: heapq.heappush(due, (t + max(1, round(10 * next_try(attempt))), i, attempt + 1))
        return sum(calls[s] for s in range(30)), max(calls[s] for s in range(1, 30)), max(calls[s] for s in range(30, 90))
    for label, rule in (("try again right away (10 times a second)", lambda a: 0.1), ("wait 1, 2, 4, 8 s...", lambda a: 2 ** a), ("wait 1, 2, 4, 8 s... each with a random share", lambda a: rng.uniform(0, 2 ** a))):
        during, peak, after = simulate(rule)
        print(f"   {label:46s}: {during:7,} calls into the dead service | busiest second while it is down {peak:6,} | busiest second after it recovers {after:5,}")

def bench_d():
    print("\nD. THE MESSAGE THAT WAS NEVER SENT")
    rng = random.Random(4); shop = sqlite3.connect(":memory:", isolation_level=None); shop.execute("create table orders(id integer primary key)"); shop.execute("create table outbox(order_id integer)")
    q = Queue(); orphans = 0
    for order in range(1, 10_001):
        shop.execute("insert into orders values(?)", (order,))                 # step 1: save the order
        if rng.random() < 0.001: orphans += 1; continue                        # the server dies right here, one time in a thousand
        q.send(f"order-{order}")                                               # step 2: tell the queue
    print(f"   save the order, then send the message (server dies between the two, 1 time in 1,000): {orphans} of 10,000 orders saved with no message. Paid, never shipped.")
    shop.execute("delete from orders"); rng = random.Random(4); q = Queue(); missing = rolled_back = 0
    for order in range(10_001, 20_001):
        shop.execute("begin"); shop.execute("insert into orders values(?)", (order,)); shop.execute("insert into outbox values(?)", (order,))   # the order and its message, one transaction
        if rng.random() < 0.001: shop.execute("rollback"); rolled_back += 1; continue    # die here and both are undone: the customer sees an error and tries again
        shop.execute("commit")
    for (order,) in shop.execute("select order_id from outbox").fetchall(): q.send(f"order-{order}")     # a small relay moves the outbox onto the queue
    saved = shop.execute("select count(*) from orders").fetchone()[0]
    print(f"   save the order AND a note-to-send in one transaction, a relay sends the notes: {saved:,} orders saved, {q.waiting():,} messages, {saved - q.waiting()} orders with no message ({rolled_back} checkouts failed cleanly)")

if __name__ == "__main__":
    for n in sys.argv[1:] or ["1", "2", "3", "4", "5", "a", "b", "c", "d"]: globals()[("experiment_" if n.isdigit() else "bench_") + n]()
