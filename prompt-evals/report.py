"""Prints every number from the video out of logs/answers.json. No model needed.

    python report.py
"""
import json

log = json.load(open("logs/answers.json"))
NAMES = {"old": "old prompt", "four_words": "four words", "bank_rule": "bank rule"}


def count(rows, grader):
    return sum(r[grader] for r in rows)


print("EXPERIMENT 1 · the vibe check: 3 messages the old prompt gets wrong (13, 25 and 26 of the 30)")
for i in (12, 24, 25):
    before, after = log["fixed"]["old"][i], log["fixed"]["four_words"][i]
    print(f"  {after['message']}")
    print(f"    wanted {after['gold']} · old prompt: {before['answer']} · four words: {after['answer']}")
print("\nEXPERIMENT 2 · 30 messages, strict grader (the answer must be exactly the label)")
for name in ("old", "four_words"):
    rows = log["fixed"][name]
    print(f"  {NAMES[name]:<11} {count(rows, 'strict')} of {len(rows)}")
rows = log["fixed"]["four_words"]
print(f"  four-words answers that start with 'Label:': {sum(r['answer'].startswith('Label:') for r in rows)} of {len(rows)}")

print("\nEXPERIMENT 3 · the same answers, lenient grader (the last label mentioned)")
for name in ("old", "four_words"):
    rows = log["fixed"][name]
    print(f"  {NAMES[name]:<11} {count(rows, 'lenient')} of {len(rows)}")

print("\nEXPERIMENT 4 · what each change fixed and what it broke, against the old prompt")
old = log["fixed"]["old"]
for name in ("four_words", "bank_rule"):
    if name == "bank_rule":
        typed = log["bank_vibe"]
        print(f"  the bank rule on 3 typed bank messages: old prompt {count(typed['old'], 'strict')} of 3, bank rule {count(typed['bank_rule'], 'strict')} of 3")
    new = log["fixed"][name]
    fixed = [i for i in range(len(old)) if new[i]["lenient"] and not old[i]["lenient"]]
    broke = [i for i in range(len(old)) if old[i]["lenient"] and not new[i]["lenient"]]
    print(f"  {NAMES[name]}: {count(new, 'lenient')} of {len(new)}, fixed {len(fixed)}, broke {len(broke)}")
    for i in fixed:
        print(f"    fixed #{i + 1}: {new[i]['message']}")
    for i in broke:
        print(f"    broke #{i + 1}: {new[i]['message']}")
        print(f"             wanted {new[i]['gold']}, got {new[i]['answer'].splitlines()[-1]}")

print(f"\nEXPERIMENT 5 · run it again: temperature {log['temperature']}, lenient grader, {len(log['seeds'])} runs")
for name in ("old", "four_words", "bank_rule"):
    scores = [count(log["repeat"][name][str(seed)], "lenient") for seed in log["seeds"]]
    print(f"  {NAMES[name]:<11} {scores}  average {sum(scores) / len(scores):.1f}  spread {min(scores)} to {max(scores)}")
