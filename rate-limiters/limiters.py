"""Runtime Labs 11 - four rate limiters, each under 10 lines of logic.
Every limiter answers allow(now) -> True/False for one user, limit 100 per 60 s."""
from collections import deque

LIMIT, WINDOW = 100, 60.0

class FixedWindow:
    def __init__(self): self.window, self.count = None, 0          # 2 numbers
    def allow(self, now):
        w = int(now // WINDOW)
        if w != self.window: self.window, self.count = w, 0
        if self.count < LIMIT: self.count += 1; return True
        return False

class SlidingLog:
    def __init__(self): self.log = deque()                          # 1 timestamp per request
    def allow(self, now):
        while self.log and self.log[0] <= now - WINDOW: self.log.popleft()
        if len(self.log) < LIMIT: self.log.append(now); return True
        return False

class SlidingCounter:
    def __init__(self): self.window, self.prev, self.curr = None, 0, 0   # 3 numbers
    def allow(self, now):
        w = int(now // WINDOW)
        if w != self.window:
            self.prev = self.curr if self.window == w - 1 else 0
            self.window, self.curr = w, 0
        into = (now % WINDOW) / WINDOW
        estimate = self.prev * (1 - into) + self.curr
        if estimate < LIMIT: self.curr += 1; return True
        return False

class TokenBucket:
    def __init__(self, size=LIMIT, rate=LIMIT / WINDOW):
        self.size, self.rate = size, rate
        self.tokens, self.last = size, 0.0                          # 2 numbers
    def allow(self, now):
        self.tokens = min(self.size, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1: self.tokens -= 1; return True
        return False
