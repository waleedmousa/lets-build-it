"""Runtime Labs 11 - run every experiment in the video and print its numbers."""
import threading, time
from limiters import FixedWindow, SlidingLog, SlidingCounter, TokenBucket, LIMIT

def run(limiter, times):
    return sum(limiter.allow(t) for t in times)

# The boundary attack: 100 requests in the last 0.45 s of minute one, 100 in the first 0.45 s of minute two
burst1 = [59.55 + i * 0.0045 for i in range(100)]
burst2 = [60.0 + i * 0.0045 for i in range(100)]
boundary = burst1 + burst2
flood = [10.0] * 300                       # clumsy attacker: 300 at once
steady = [i * 0.1 for i in range(3000)]    # 10 a second for five minutes

print("EXPERIMENT 1 - fixed window")
print("  flood of 300 at once, passed:", run(FixedWindow(), flood))
fw = FixedWindow(); passed = run(fw, boundary)
print(f"  boundary attack, passed: {passed} in {boundary[-1]-boundary[0]:.2f} s")
fw2 = FixedWindow(); a = run(fw2, burst1); b = run(fw2, burst2)
print(f"  inspection: minute one {a}, minute two {b}  (each within the limit of {LIMIT})")

print("EXPERIMENT 2 - sliding log")
sl = SlidingLog(); a = run(sl, burst1); b = run(sl, burst2)
print(f"  boundary attack: first burst {a} passed, second burst {100-b} of 100 rejected")
print(f"  numbers kept in memory for one user: {len(sl.log)}")
print(f"  one million users: up to {len(sl.log)*1_000_000:,} timestamps")

print("EXPERIMENT 3 - sliding counter")
print("  boundary attack, passed:", run(SlidingCounter(), boundary), "(3 numbers per user)")

print("EXPERIMENT 4 - token bucket")
print("  boundary attack, passed:", run(TokenBucket(), [t + 0.0 for t in boundary]))
tb = TokenBucket(); per_min = [0]*5
for t in steady:
    if tb.allow(t): per_min[int(t // 60)] += 1
print("  steady 10/s for five minutes (3000 requests), passed per minute:", per_min)

print("EXPERIMENT 5 - production")
# Two servers behind a round-robin load balancer, each with its own counter
servers = [FixedWindow(), FixedWindow()]
print("  two servers, own counters, 1000 requests, passed:",
      sum(servers[i % 2].allow(5.0) for i in range(1000)))

def shared_counter(n=1000, workers=40, delay=0.0, lock=None):
    state = {"count": 0, "passed": 0}
    def check_and_count():
        if lock: lock.acquire()
        try:
            seen = state["count"]                 # read
            if delay: time.sleep(delay)            # simulated trip to the shared store
            if seen < LIMIT:                       # check
                state["count"] = seen + 1          # write back
                state["passed"] += 1
        finally:
            if lock: lock.release()
    def worker(k):
        for _ in range(k): check_and_count()
    ts = [threading.Thread(target=worker, args=(n // workers,)) for _ in range(workers)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return state["passed"], state["count"]

print("  shared counter, no delay, 5 runs:", [shared_counter()[0] for _ in range(5)])
runs = [shared_counter(delay=0.002) for _ in range(5)]
print("  shared counter, 2 ms simulated delay, 5 runs (passed, counter):", runs)
print("  with a lock, 2 ms delay, 5 runs:", [shared_counter(delay=0.002, lock=threading.Lock())[0] for _ in range(5)])
