"""Lab 11: four rate limiters, same rule (100 requests a minute), same attacks. The clock is simulated, so every run is identical."""
from collections import deque
LIMIT, WINDOW = 100, 60.0
class FixedWindow:
    def __init__(s): s.win, s.count = None, 0
    def allow(s, t):
        w = int(t // WINDOW)
        if w != s.win: s.win, s.count = w, 0
        if s.count < LIMIT: s.count += 1; return True
        return False
    def memory(s): return 2
class SlidingLog:
    def __init__(s): s.log = deque()
    def allow(s, t):
        while s.log and s.log[0] <= t - WINDOW: s.log.popleft()
        if len(s.log) < LIMIT: s.log.append(t); return True
        return False
    def memory(s): return len(s.log)
class SlidingCounter:
    def __init__(s): s.win, s.cur, s.prev = None, 0, 0
    def allow(s, t):
        w = int(t // WINDOW)
        if w != s.win: s.prev = s.cur if s.win is not None and w == s.win + 1 else 0; s.win, s.cur = w, 0
        est = s.prev * (1 - (t % WINDOW) / WINDOW) + s.cur
        if est < LIMIT: s.cur += 1; return True
        return False
    def memory(s): return 3
class TokenBucket:
    def __init__(s): s.tokens, s.last = float(LIMIT), None
    def allow(s, t):
        if s.last is not None: s.tokens = min(LIMIT, s.tokens + (t - s.last) * LIMIT / WINDOW)
        s.last = t
        if s.tokens >= 1: s.tokens -= 1; return True
        return False
    def memory(s): return 2
ALL = [FixedWindow, SlidingLog, SlidingCounter, TokenBucket]
def run(times):
    out = {}
    for cls in ALL:
        lim = cls(); ok = [t for t in times if lim.allow(t)]
        best = max((sum(1 for u in ok if t <= u < t + 1.0) for t in ok), default=0)          # most let through in any 1 second
        worst60 = max((sum(1 for u in ok if t <= u < t + 60.0) for t in ok), default=0)       # most let through in any 60 seconds
        out[cls.__name__] = (len(ok), best, worst60, lim.memory())
    return out
show = lambda name, r: print(name, {k: v for k, v in r.items()})
# attack 1: the boundary burst. 100 requests just before the minute ends, 100 just after it starts.
burst = [59.5 + i * 0.004 for i in range(100)] + [60.01 + i * 0.004 for i in range(100)]
show("boundary burst (allowed, max in 1 s, max in 60 s, numbers stored):", run(burst))
# attack 2: the patient attacker. 10 requests a second for 5 minutes = 3,000 requests.
steady = [i * 0.1 for i in range(3000)]
show("steady 10/s for 5 min:", run(steady))
# attack 3: quiet, then a burst. A user who did nothing for an hour sends 300 at once.
quiet = [3600 + i * 0.001 for i in range(300)]
show("300 at once after a quiet hour:", run(quiet))
# two servers, each with its own counter, and a load balancer that alternates
a, b = FixedWindow(), FixedWindow(); ok = sum((a if i % 2 == 0 else b).allow(i * 0.01) for i in range(1000))
print("two servers, local counters, 1,000 requests in 10 s: allowed", ok)
