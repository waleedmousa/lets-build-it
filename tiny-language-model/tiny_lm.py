"""Runtime Lab #3 - a tiny language model, built in five steps.
One text (Grimms' Fairy Tales, public domain), one score, five models.
The score is "choices": how many letters the model is effectively torn between
each time it guesses the next one (this is perplexity = e ** loss). Lower is better.
Run:  python tiny_lm.py        (about 15 minutes on a laptop CPU)
"""
import json, math, sys, time, torch, torch.nn as nn, torch.nn.functional as F
torch.manual_seed(0); torch.set_num_threads(2)
PROMPT = "Once upon a time"
LOG = {}

# ---------- the text, and IDEA 1: tokens -------------------------------------
text = open("grimm.txt", encoding="utf-8", newline="").read().replace("\r", "")     # the stories only (public domain). swap this file to train on something else
chars = sorted(set(text)); V = len(chars)
stoi = {c: i for i, c in enumerate(chars)}
enc = lambda s: [stoi[c] for c in s]
dec = lambda ids: "".join(chars[i] for i in ids)
data = torch.tensor(enc(text))
n = int(0.9 * len(data)); train, test = data[:n], data[n:]      # the last tenth is never trained on
LOG["text"] = dict(characters=len(text), different_characters=V, train=n, test=len(test), chars="".join(chars))
print(f"{len(text):,} characters, {V} different ones")

def report(name, loss, sample, **extra):
    LOG[name] = dict(loss=round(loss, 4), choices=round(math.exp(loss), 2), sample=sample, **extra)
    print(f"\n== {name}: loss {loss:.3f} -> {math.exp(loss):.1f} choices\n{sample}\n", flush=True)
    json.dump(LOG, open("logs/results.json", "w"), indent=1, ensure_ascii=False)

def sample_table(P, k=200, g=None):          # P[a] = probabilities of the next letter after letter a
    out = enc(PROMPT)
    for _ in range(k): out.append(torch.multinomial(P[out[-1]], 1, generator=g).item())
    return dec(out)
G = lambda: torch.Generator().manual_seed(1)

# ---------- MODEL 0: no idea. every letter equally likely ---------------------
P0 = torch.full((V, V), 1.0 / V)
report("0 random", math.log(V), sample_table(P0, g=G()))

# ---------- MODEL 1: how common is each letter (ignores what came before) -----
cnt = torch.bincount(train, minlength=V).float() + 1
p1 = cnt / cnt.sum()
report("1 letter counts", -torch.log(p1[test]).mean().item(), sample_table(p1.repeat(V, 1), g=G()))

# ---------- MODEL 2, IDEA 2: predict the next letter from the last one --------
N = torch.ones(V, V)                                        # N[a, b] = how often b followed a (start at 1)
N.index_put_((train[:-1], train[1:]), torch.ones(n - 1), accumulate=True)
P2 = N / N.sum(1, keepdim=True)
loss2 = -torch.log(P2[test[:-1], test[1:]]).mean().item()   # IDEA 3: loss = average surprise
top = lambda a: [(chars[i], round(P2[stoi[a], i].item(), 3)) for i in P2[stoi[a]].topk(4).indices]
report("2 counting table", loss2, sample_table(P2, g=G()), after_q=top("q"), after_t=top("t"), after_space=top(" "), after_comma=top(","))

# ---------- MODEL 3, IDEA 4: the same table, but LEARNED, not counted ---------
W = torch.zeros(V, V, requires_grad=True)                   # starts knowing nothing
opt = torch.optim.Adam([W], lr=0.1); curve = []
for step in range(1001):
    ix = torch.randint(n - 1, (4096,))
    loss = F.cross_entropy(W[train[ix]], train[ix + 1])     # how surprised was it?
    if step in (0, 10, 50, 100, 300, 1000):
        with torch.no_grad(): curve.append((step, round(math.exp(F.cross_entropy(W[test[:-1]], test[1:]).item()), 2)))
    opt.zero_grad(); loss.backward(); opt.step()            # nudge every number a little, to be less surprised
with torch.no_grad():
    P3 = F.softmax(W, 1); loss3 = F.cross_entropy(W[test[:-1]], test[1:]).item()
    gap = (P3 - P2).abs().max().item()
report("3 learned table", loss3, sample_table(P3, g=G()), curve=curve, biggest_gap_to_counted_table=round(gap, 3), numbers=V * V)

# ---------- shared training loop for the two neural models -------------------
def batch(src, T, B):
    ix = torch.randint(len(src) - T - 1, (B,))
    return torch.stack([src[i:i + T] for i in ix]), torch.stack([src[i + 1:i + T + 1] for i in ix])
@torch.no_grad()
def test_loss(model, T, rounds=40):
    model.eval(); g = torch.Generator().manual_seed(2); tot = 0
    for _ in range(rounds):
        ix = torch.randint(len(test) - T - 1, (64,), generator=g)
        x = torch.stack([test[i:i + T] for i in ix]); y = torch.stack([test[i + 1:i + T + 1] for i in ix])
        tot += model(x, y)[1].item()
    model.train(); return tot / rounds
@torch.no_grad()
def write(model, T, k=300, temp=1.0, seed=1):
    model.eval(); g = torch.Generator().manual_seed(seed); out = enc(PROMPT)
    for _ in range(k):
        logits = model(torch.tensor([out[-T:]]))[0][0, -1] / temp
        out.append(torch.multinomial(F.softmax(logits, -1), 1, generator=g).item())
    model.train(); return dec(out)
def fit(model, T, steps, B, lr, snaps=()):
    opt = torch.optim.AdamW(model.parameters(), lr=lr); t0 = time.time(); snap = []
    for step in range(steps + 1):
        if step in snaps:
            snap.append(dict(step=step, choices=round(math.exp(test_loss(model, T, 10)), 2), sample=write(model, T, 120)))
            print(snap[-1], round(time.time() - t0), "s", flush=True)
        if step == steps: break
        for gq in opt.param_groups: gq["lr"] = lr * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * step / steps)))
        x, y = batch(train, T, B); loss = model(x, y)[1]
        opt.zero_grad(); loss.backward(); opt.step()
    return snap, round(time.time() - t0)
count = lambda m: sum(p.numel() for p in m.parameters())

# ---------- MODEL 4: a small network that sees the last 8 letters -------------
class Window(nn.Module):
    def __init__(s, T=8, E=24, H=256):
        super().__init__(); s.T = T; s.emb = nn.Embedding(V, E); s.net = nn.Sequential(nn.Linear(T * E, H), nn.Tanh(), nn.Linear(H, V))
    def forward(s, x, y=None):                       # x: the last T letters. predicts only the next one
        if x.shape[1] < s.T: x = F.pad(x, (s.T - x.shape[1], 0), value=stoi[" "])
        x = x[:, -s.T:]; logits = s.net(s.emb(x).flatten(1))[:, None, :]
        return logits, (F.cross_entropy(logits[:, 0], y[:, -1]) if y is not None else None)
m4 = Window(); snap4, secs4 = fit(m4, 8, 6000, 256, 3e-3)
report("4 eight-letter window", test_loss(m4, 8), write(m4, 8), numbers=count(m4), seconds=secs4, looks_back=8)

# ---------- MODEL 5, IDEA 5: attention. a tiny transformer, looks back 128 ----
class Block(nn.Module):
    def __init__(s, E, heads):
        super().__init__(); s.h = heads; s.qkv = nn.Linear(E, 3 * E); s.proj = nn.Linear(E, E)
        s.ln1 = nn.LayerNorm(E); s.ln2 = nn.LayerNorm(E); s.mlp = nn.Sequential(nn.Linear(E, 4 * E), nn.GELU(), nn.Linear(4 * E, E)); s.att = None
    def forward(s, x):
        B, T, E = x.shape; q, k, v = s.qkv(s.ln1(x)).view(B, T, 3, s.h, E // s.h).permute(2, 0, 3, 1, 4)
        w = (q @ k.transpose(-1, -2)) / math.sqrt(E // s.h)                       # every letter scores every earlier letter
        w = w.masked_fill(torch.triu(torch.ones(T, T, dtype=torch.bool), 1), float("-inf")).softmax(-1)   # no peeking ahead
        s.att = w.detach()
        x = x + s.proj((w @ v).transpose(1, 2).reshape(B, T, E))
        return x + s.mlp(s.ln2(x))
class Tiny(nn.Module):
    def __init__(s, T=128, E=128, layers=4, heads=4):
        super().__init__(); s.T = T; s.tok = nn.Embedding(V, E); s.pos = nn.Embedding(T, E)
        s.blocks = nn.ModuleList(Block(E, heads) for _ in range(layers)); s.ln = nn.LayerNorm(E); s.out = nn.Linear(E, V)
    def forward(s, x, y=None):
        h = s.tok(x) + s.pos(torch.arange(x.shape[1]))
        for b in s.blocks: h = b(h)
        logits = s.out(s.ln(h))
        return logits, (F.cross_entropy(logits.view(-1, V), y.view(-1)) if y is not None else None)
STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
m5 = Tiny(); snap5, secs5 = fit(m5, 128, STEPS, 32, 1e-3, snaps=(0, 50, 200, 500, 1000, 2000, STEPS))
report("5 tiny transformer", test_loss(m5, 128), write(m5, 128, 500), numbers=count(m5), seconds=secs5, looks_back=128, snapshots=snap5)
torch.save(m5.state_dict(), "tiny.pt")

# ---------- IDEA 6: temperature ----------------------------------------------
LOG["6 temperature"] = {str(t): write(m5, 128, 220, temp=t, seed=3) for t in (0.2, 0.8, 1.5)}

# ---------- honest checks ----------------------------------------------------
s = write(m5, 128, 2000, seed=5)[len(PROMPT):]
longest = 0
for i in range(len(s)):
    L = longest + 1
    while i + L <= len(s) and s[i:i + L] in text: longest = L; L += 1
words = [w.strip('.,;:!?"\'()') .lower() for w in s.split()]; vocab = set(w.strip('.,;:!?"\'()').lower() for w in text.split())
real = sum(w in vocab for w in words if w)
LOG["checks"] = dict(longest_copied_run_in_2000_letters=longest, words_written=len([w for w in words if w]), words_that_exist_in_the_book=real,
                     train_choices=round(math.exp(sum(m5(*batch(train, 128, 64))[1].item() for _ in range(20)) / 20), 2))
# what one attention head looks at, for one line
with torch.no_grad():
    line = "the king said to his daughter"; m5.eval(); m5(torch.tensor([enc(line)]))
    LOG["attention"] = dict(line=line, maps=[[[ [round(v, 3) for v in row] for row in b.att[0, h].tolist()] for h in range(4)] for b in m5.blocks])
json.dump(LOG, open("logs/results.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in LOG.items() if k in ("6 temperature", "checks")}, indent=1))
