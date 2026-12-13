"""Runtime Labs 11. Run this file: it prints every number in the video.
Importing limiters runs the four attacks. The rest is the first-minute counts and the real race between threads."""
import threading, time
from limiters import ALL, LIMIT

# the patient attacker again, minute by minute
steady = [i * 0.1 for i in range(3000)]
for cls in ALL:
    lim = cls(); ok = [t for t in steady if lim.allow(t)]
    print(cls.__name__, "steady 10/s: first minute", sum(1 for t in ok if t < 60), "| each later minute", [sum(1 for t in ok if m * 60 <= t < (m + 1) * 60) for m in range(1, 5)], "| total", len(ok))

# slower attackers against the token bucket
for rate in (2, 5):
    lim = ALL[3](); ts = [i / rate for i in range(rate * 300)]; ok = [t for t in ts if lim.allow(t)]
    print(f"token bucket vs {rate}/s for 5 min: sent {len(ts)}, allowed {len(ok)}, first minute {sum(1 for t in ok if t < 60)}")

# one shared counter, 50 threads, 1,000 requests, limit 100. These three lines use real threads, so they are the only ones that can differ on your machine.
def race(pause, locked, threads=50, each=20):
    store = {"count": 0}; lock = threading.Lock(); allowed = []
    def handle():
        for _ in range(each):
            if locked:
                with lock:                              # check and count as one step
                    if store["count"] < LIMIT: store["count"] += 1; allowed.append(1)
            else:
                c = store["count"]                      # read the counter
                if pause: time.sleep(pause)             # the hop between "read" and "write"
                if c < LIMIT: store["count"] = c + 1; allowed.append(1)   # write it back
    ts = [threading.Thread(target=handle) for _ in range(threads)]; [t.start() for t in ts]; [t.join() for t in ts]
    return len(allowed), store["count"]

for name, pause, locked in (("read-then-write, no pause", 0, False), ("read-then-write, 0.5 ms between read and write", 0.0005, False), ("one atomic step (lock)", 0.0005, True)):
    runs = [race(pause, locked) for _ in range(5)]
    print(f"race, 50 threads x 20 requests, limit {LIMIT} | {name}: allowed {[a for a, _ in runs]} | counter says {[c for _, c in runs]}")
