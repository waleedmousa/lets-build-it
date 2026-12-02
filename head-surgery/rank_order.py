"""Runtime Lab #5: save the order in which heads were removed (least important first), so the video can show it.
The order is ranked on half A of the text only, exactly as in head_surgery.py. It is checked against the recorded scores."""
import json, math, torch, torch.nn.functional as F
src = open("head_surgery.py").read()
exec(src[:src.index("base_A, base_B = choices(A), choices(B)")])
LOG = json.load(open("logs/results.json"))
scoreA = {k: choices(A, [k]) for k in ALL}
rank = sorted(ALL, key=lambda k: scoreA[k])
rec = {d["deleted"]: d["choices"] for d in LOG["keep deleting"]["least important first"]}
for k in (24, 72): assert round(choices(B, rank[:k]), 1) == rec[k], (k, choices(B, rank[:k]), rec[k])
LOG["order, least important first"] = [list(k) for k in rank]
json.dump(LOG, open("logs/results.json", "w"), indent=1); print("order saved and checked", rank[:6], rank[-4:])
