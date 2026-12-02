"""Runtime Lab #5, follow-up: heads that are quiet on normal text but matter for one skill (copying a repeated pattern).
Run after head_surgery.py (it reads logs/results.json)."""
import json, math, random, torch, torch.nn.functional as F
src = open("head_surgery.py").read()
exec(src[:src.index("base_A, base_B = choices(A), choices(B)")])          # model, scalpel, texts, choices()
LOG = json.load(open("logs/results.json")); base_B = LOG["healthy"]["choices_report_text"]
pct = {(l, h): LOG["one head at a time"]["grid_percent_worse"][l][h] for l in range(L) for h in range(H)}
drop = {(l, h): LOG["copy skill"]["grid_points_lost"][l][h] for l in range(L) for h in range(H)}
g = torch.Generator().manual_seed(0); half = torch.randint(1000, 40000, (20, 30), generator=g)
rep = torch.cat([torch.full((20, 1), tok.bos_token_id), half, half], 1)
@torch.no_grad()
def copy_skill(off=()):
    OFF.clear(); OFF.update(off); pred = model(rep).logits[:, 31:-1].argmax(-1); OFF.clear()
    return 100 * (pred == rep[:, 32:]).float().mean().item()
assert abs(copy_skill() - LOG["copy skill"]["healthy_percent"]) < 0.06
quiet = [k for k in ALL if abs(pct[k]) < 2.0]                             # barely matter for normal text when deleted alone
cands = sorted(quiet, key=lambda k: -drop[k])[:24]                        # the 24 quiet heads that hurt copying most when deleted alone
# greedy, among those 24: keep adding the quiet head whose removal hurts copying most, given the ones already removed
gone, steps = [], []
for n in range(1, 9):
    best = min((k for k in cands if k not in gone), key=lambda k: copy_skill(gone + [k]))
    gone.append(best)
    if n in (1, 2, 3, 4, 6, 8):
        steps.append(dict(n=n, heads=[list(k) for k in gone], copy_percent=round(copy_skill(gone), 1), normal_text_choices=round(choices(B, gone), 2)))
        print(steps[-1], flush=True)
rnd = [dict(n=n, copy_percent=round(sum(copy_skill(random.Random(s).sample(quiet, n)) for s in range(5)) / 5, 1),
            normal_text_choices=round(sum(choices(B, random.Random(s).sample(quiet, n)) for s in range(5)) / 5, 2)) for n in (4, 8)]
LOG["quiet specialists"] = dict(quiet_heads=len(quiet), healthy_copy_percent=LOG["copy skill"]["healthy_percent"], healthy_normal_choices=base_B, greedy=steps, random_quiet_heads=rnd)
json.dump(LOG, open("logs/results.json", "w"), indent=1); print(rnd)
