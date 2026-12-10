"""Runtime Labs 09: I added four words to my prompt. Did it get better?

Five experiments, in the order of the video. Every answer is saved to
logs/answers.json as it goes. report.py prints the scores from that file.
"""
import json, os, re, time
from llama_cpp import Llama
from cases import CASES, LABELS

BASE = ("You sort customer messages for a payments support desk.\n"
        "Labels: refund, chargeback, failed_payment, account_access, other.\n"
        "Reply with the label only.")
PROMPTS = {
    "old": BASE,
    "four_words": BASE.replace("Reply with the label only.", "Think step by step, then give the label."),
    "bank_rule": BASE + "\nIf the customer mentions their bank, it is a chargeback.",
}

# Three bank messages typed by hand to try the bank rule (the twist in experiment 4).
BANK_VIBE = [
    ("My bank told me to dispute this payment. I never ordered anything.", "chargeback"),
    ("I reported this charge to my bank as fraud yesterday.", "chargeback"),
    ("My bank is taking the money back from you. Do I still get the item?", "chargeback"),
]
TEMPERATURE = 0.7      # experiment 5 only: randomness on
SEEDS = [1, 2, 3, 4, 5]

llm = Llama(model_path="model.gguf", n_ctx=1024, n_threads=os.cpu_count(), seed=0, verbose=False)


def ask(system, message, temperature=0.0, seed=0):
    out = llm.create_chat_completion(
        messages=[{"role": "system", "content": system}, {"role": "user", "content": message}],
        temperature=temperature, max_tokens=120, seed=seed)
    return out["choices"][0]["message"]["content"].strip()


def strict(answer, gold):
    """Grader 1: the whole answer must be exactly the label."""
    return answer.strip().lower() == gold


def lenient(answer, gold):
    """Grader 2: the last label mentioned anywhere in the answer."""
    found = [word for word in re.findall(r"[a-z_]+", answer.lower()) if word in LABELS]
    return bool(found) and found[-1] == gold


def run(prompt, cases, temperature=0.0, seed=0):
    rows = []
    for message, gold in cases:
        answer = ask(PROMPTS[prompt], message, temperature, seed)
        rows.append({"message": message, "gold": gold, "answer": answer,
                     "strict": strict(answer, gold), "lenient": lenient(answer, gold)})
    return rows


def score(rows):
    return f"strict {sum(r['strict'] for r in rows)}, lenient {sum(r['lenient'] for r in rows)} of {len(rows)}"


os.makedirs("logs", exist_ok=True)
log = {"bank_vibe": {}, "fixed": {}, "repeat": {}, "temperature": TEMPERATURE, "seeds": SEEDS}


def save():
    json.dump(log, open("logs/answers.json", "w"), indent=1)


print("The bank rule on 3 typed bank messages (used in experiment 4)", flush=True)
for name in PROMPTS:
    log["bank_vibe"][name] = run(name, BANK_VIBE); save()
    print(f"  {name}: {score(log['bank_vibe'][name])}", flush=True)

print("Experiments 1 to 4: the same 30 messages, randomness off", flush=True)
for name in PROMPTS:
    start = time.time()
    log["fixed"][name] = run(name, CASES); save()
    print(f"  {name}: {score(log['fixed'][name])}  ({time.time() - start:.0f}s)", flush=True)

print(f"Experiment 5: run it again, temperature {TEMPERATURE}, {len(SEEDS)} runs each", flush=True)
for name in PROMPTS:
    log["repeat"][name] = {}
    for seed in SEEDS:
        start = time.time()
        log["repeat"][name][str(seed)] = run(name, CASES, TEMPERATURE, seed); save()
        print(f"  {name} run {seed}: {score(log['repeat'][name][str(seed)])}  ({time.time() - start:.0f}s)", flush=True)

print()
import report  # prints the full report from logs/answers.json
