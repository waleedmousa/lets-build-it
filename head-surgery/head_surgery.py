"""Runtime Lab #5 - deleting GPT-2's attention heads, one piece at a time.
GPT-2 small has 12 layers x 12 heads = 144 attention heads. We switch heads off and measure what breaks.
Score = "choices" (perplexity): how many words the model is effectively torn between at each step. Lower is better.
Text = our own Lab 1 and Lab 2 scripts, which GPT-2 has never seen (it was released in 2019).
Run:  python head_surgery.py     (about 40 minutes on a laptop CPU)
"""
import json, math, random, torch, torch.nn.functional as F
from transformers import GPT2LMHeadModel, GPT2TokenizerFast
torch.set_num_threads(2); torch.manual_seed(0); random.seed(0)
tok = GPT2TokenizerFast.from_pretrained("openai-community/gpt2"); model = GPT2LMHeadModel.from_pretrained("openai-community/gpt2").eval()
L, H, D = 12, 12, 64; ALL = [(l, h) for l in range(L) for h in range(H)]
LOG = {"model": dict(layers=L, heads_per_layer=H, heads=L * H, numbers=sum(p.numel() for p in model.parameters()))}

# ---- the scalpel: switch a head off by zeroing what it writes ---------------
OFF = set()
def cut(layer):
    def hook(mod, args):
        x = args[0].clone()
        for (l, h) in OFF:
            if l == layer: x[..., h * D:(h + 1) * D] = 0
        return (x,)
    return hook
for l in range(L): model.transformer.h[l].attn.c_proj.register_forward_pre_hook(cut(l))

ids = tok(open("our_text.txt").read(), return_tensors="pt").input_ids[0]
chunks = [ids[i:i + 512] for i in range(0, len(ids) - 511, 512)]
A, B = torch.stack(chunks[0::2]), torch.stack(chunks[1::2])     # A: used to rank heads.  B: used to report.
LOG["text"] = dict(tokens=len(ids), chunks=len(chunks), rank_chunks=len(A), report_chunks=len(B))
@torch.no_grad()
def choices(batch, off=()):
    OFF.clear(); OFF.update(off)
    logits = model(batch).logits
    loss = F.cross_entropy(logits[:, :-1].reshape(-1, logits.shape[-1]), batch[:, 1:].reshape(-1))
    OFF.clear(); return math.exp(loss.item())
@torch.no_grad()
def say(prompt, off=(), n=14):
    OFF.clear(); OFF.update(off); x = tok(prompt, return_tensors="pt").input_ids
    for _ in range(n): x = torch.cat([x, model(x).logits[0, -1].argmax().view(1, 1)], 1)     # always the top word
    OFF.clear(); return tok.decode(x[0])
def save(): json.dump(LOG, open("logs/results.json", "w"), indent=1)
PROMPTS = ["Once upon a time, there was a", "The capital of France is", "To fix a bug, first you"]

base_A, base_B = choices(A), choices(B)
LOG["healthy"] = dict(choices_rank_text=round(base_A, 2), choices_report_text=round(base_B, 2), says=[say(p) for p in PROMPTS]); print(LOG["healthy"], flush=True)

# ---- EXPERIMENT 1: delete one head at a time (144 operations) ---------------
single = {}
for (l, h) in ALL:
    single[(l, h)] = (choices(A, [(l, h)]), choices(B, [(l, h)]))
    if h == 11: print("layer", l, [round(100 * (single[(l, k)][1] / base_B - 1), 1) for k in range(H)], flush=True)
pct = {k: 100 * (v[1] / base_B - 1) for k, v in single.items()}
LOG["one head at a time"] = dict(
    grid_percent_worse=[[round(pct[(l, h)], 2) for h in range(H)] for l in range(L)],
    under_1_percent=sum(abs(p) < 1 for p in pct.values()), made_it_better=sum(p < 0 for p in pct.values()),
    over_5_percent=sum(p > 5 for p in pct.values()),
    worst=[dict(layer=k[0], head=k[1], percent_worse=round(p, 1)) for k, p in sorted(pct.items(), key=lambda x: -x[1])[:6]],
    best=[dict(layer=k[0], head=k[1], percent_worse=round(p, 2)) for k, p in sorted(pct.items(), key=lambda x: x[1])[:4]])
save(); print({k: v for k, v in LOG["one head at a time"].items() if k != "grid_percent_worse"}, flush=True)

# ---- EXPERIMENT 2: delete a whole layer (12 operations) ----------------------
LOG["one layer at a time"] = [dict(layer=l, choices=round(choices(B, [(l, h) for h in range(H)]), 1)) for l in range(L)]
save(); print(LOG["one layer at a time"], flush=True)

# ---- EXPERIMENT 3: keep deleting. three orders ------------------------------
rank = sorted(ALL, key=lambda k: single[k][0])              # ranked on text A only: least important first
orders = {"least important first": rank, "most important first": rank[::-1]}
for s in range(3): r = ALL[:]; random.Random(s).shuffle(r); orders[f"random {s + 1}"] = r
steps = [0, 12, 24, 36, 48, 60, 72, 84, 96, 108, 120, 132, 144]
LOG["keep deleting"] = {}
for name, order in orders.items():
    LOG["keep deleting"][name] = [dict(deleted=k, choices=round(choices(B, order[:k]), 1)) for k in steps]
    print(name, LOG["keep deleting"][name], flush=True); save()
fine = [dict(deleted=k, choices=round(choices(B, rank[:k]), 2)) for k in range(0, 145, 4)]
LOG["least important first, fine steps"] = fine
LOG["heads deleted before 10 percent worse"] = max([f["deleted"] for f in fine if f["choices"] <= 1.10 * base_B] or [0])
LOG["heads deleted before twice as bad"] = max([f["deleted"] for f in fine if f["choices"] <= 2 * base_B] or [0])
LOG["what it says as heads go (least important first)"] = {str(k): [say(p, rank[:k]) for p in PROMPTS] for k in (0, 36, 72, 96, 120, 144)}
LOG["what it says as heads go (random 1)"] = {str(k): [say(p, orders["random 1"][:k]) for p in PROMPTS] for k in (0, 36, 72, 96, 120, 144)}
save(); print(json.dumps(LOG["what it says as heads go (least important first)"], indent=1), flush=True)

# ---- EXPERIMENT 4: a specialist. the "copy the pattern" skill ---------------
g = torch.Generator().manual_seed(0)
half = torch.randint(1000, 40000, (20, 30), generator=g)          # 30 random words ...
rep = torch.cat([torch.full((20, 1), tok.bos_token_id), half, half], 1)    # ... then the same 30 again
@torch.no_grad()
def copy_skill(off=()):
    OFF.clear(); OFF.update(off); pred = model(rep).logits[:, 31:-1].argmax(-1); OFF.clear()
    return 100 * (pred == rep[:, 32:]).float().mean().item()       # second time round: does it predict the repeat?
skill0 = copy_skill()
drop = {k: skill0 - copy_skill([k]) for k in ALL}
spec = sorted(ALL, key=lambda k: -drop[k])[:8]
LOG["copy skill"] = dict(healthy_percent=round(skill0, 1),
    grid_points_lost=[[round(drop[(l, h)], 1) for h in range(H)] for l in range(L)],
    top=[dict(layer=k[0], head=k[1], points_lost=round(drop[k], 1), normal_text_percent_worse=round(pct[k], 2)) for k in spec],
    delete_top=[dict(n=n, heads=[list(k) for k in spec[:n]], copy_percent=round(copy_skill(spec[:n]), 1), normal_text_choices=round(choices(B, spec[:n]), 2)) for n in (1, 2, 3, 4, 6, 8)],
    delete_random=[dict(n=n, copy_percent=round(sum(copy_skill(random.Random(s).sample(ALL, n)) for s in range(5)) / 5, 1)) for n in (4, 8)])
save(); print(json.dumps({k: v for k, v in LOG["copy skill"].items() if k != "grid_points_lost"}, indent=1))
