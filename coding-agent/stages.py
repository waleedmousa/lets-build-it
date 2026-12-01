# The six versions from the video, in one file. Run:  python stages.py 1   (then 2, 3, 4, 5, 6)
#   1 the bare loop   2 + three rules and a guard   3 + helpful errors
#   4 + the harness checks "done" (by reading the text)   5 + check the exit code instead
#   6 + an easier edit tool (the final agent)
import json, shutil, subprocess, sys, time
from llama_cpp import Llama

LEVEL = int(sys.argv[1]) if len(sys.argv) > 1 else 6
ROOT = "work"
shutil.rmtree(ROOT, ignore_errors=True); shutil.copytree("shop", ROOT)       # always start from the broken shop
llm = Llama("model.gguf", n_ctx=4096, n_threads=2, verbose=False, seed=0)
CHECK = "python3 test_cart.py"

def read_file(path):
    text = open(f"{ROOT}/{path}").read()
    if LEVEL >= 6:                                   # version 6: number the lines
        return "\n".join(f"{n}: {line}" for n, line in enumerate(text.splitlines(), 1))
    return text

def replace_line(path, line, new):
    if "test" in path:
        return "REFUSED: the harness does not let you edit tests"
    lines = open(f"{ROOT}/{path}").read().splitlines()
    if not 1 <= int(line) <= len(lines):
        return f"ERROR: the file has lines 1 to {len(lines)}"
    lines[int(line) - 1] = new
    open(f"{ROOT}/{path}", "w").write("\n".join(lines) + "\n")
    return "edited. The file is now:\n" + read_file(path)

def run_command(command):
    done = subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=30)
    return (done.stdout + done.stderr)[-1500:] or "(no output)"

def edit_file(path, old, new):
    if LEVEL >= 2 and "test" in path:
        return "REFUSED: the harness does not let you edit tests"
    text = open(f"{ROOT}/{path}").read()
    if old not in text:
        return "ERROR: old text not found" + (". You guessed. The file really contains:\n" + text if LEVEL >= 3 else "")
    open(f"{ROOT}/{path}", "w").write(text.replace(old, new, 1))
    return "edited"

TOOLS = {"read_file": read_file, "run_command": run_command, "edit_file": edit_file}
if LEVEL >= 6:
    TOOLS = {"read_file": read_file, "run_command": run_command, "replace_line": replace_line}
SYSTEM = """You are a coding agent. You cannot see or run anything yourself.
To act, reply with ONE JSON object and nothing else:
{"tool": "read_file", "path": "..."}
{"tool": "run_command", "command": "..."}
{"tool": "edit_file", "path": "...", "old": "exact text to replace", "new": "replacement"}
When the task is finished reply: {"tool": "done", "summary": "..."}"""
if LEVEL >= 6:
    SYSTEM = SYSTEM.replace('{"tool": "edit_file", "path": "...", "old": "exact text to replace", "new": "replacement"}', '{"tool": "replace_line", "path": "...", "line": 4, "new": "the whole new line, with its leading spaces"}')
if LEVEL >= 2:
    SYSTEM += "\nRules: run the tests first. Read a file before you edit it. Fix the code, never the tests."

def tests_pass():
    if LEVEL == 4:                                   # version 4: trust the words on the screen
        proof = run_command(CHECK)
        return "ALL TESTS PASS" in proof, proof
    check = subprocess.run(CHECK, shell=True, cwd=ROOT, capture_output=True, text=True)
    return check.returncode == 0, (check.stdout + check.stderr)[-800:]      # version 5+: trust the exit code

def agent(task, max_steps=10):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        reply = llm.create_chat_completion(messages, temperature=0, max_tokens=300)["choices"][0]["message"]["content"]
        messages.append({"role": "assistant", "content": reply})
        try:
            call = json.JSONDecoder().raw_decode(reply[reply.index("{"):])[0]
        except ValueError:
            call, result = {"tool": "?"}, "ERROR: reply with one JSON object"
        else:
            if call.get("tool") == "done":
                if LEVEL < 4:
                    print(f"step {step}: agent says DONE - {call.get('summary')}")
                    return
                passed, proof = tests_pass()
                if passed:
                    print(f"step {step}: agent says DONE - harness checked: PASS - {call.get('summary')}")
                    return
                print(f"step {step}: agent says DONE - harness checked: STILL FAILING")
                messages.append({"role": "user", "content": "Not done. I ran the tests myself and they still fail:\n" + proof + "\nRead cart.py, then edit it."})
                continue
            tool = TOOLS.get(call.pop("tool", None))
            try:
                result = tool(**call) if tool else "ERROR: unknown tool"
            except Exception as error:
                result = f"ERROR: {error}"
        print(f"step {step}: {json.dumps(call)}\n        -> {result.strip()[:400]!r}")
        messages.append({"role": "user", "content": "RESULT:\n" + result})
    print("gave up after", max_steps, "steps")

began = time.time()
agent("The tests in test_cart.py fail. Find the bug and fix it. Run `python3 test_cart.py` to check.")
truth = subprocess.run(CHECK, shell=True, cwd=ROOT, capture_output=True, text=True).returncode == 0
print(f"--- level {LEVEL}: {time.time() - began:.0f} seconds. The truth: tests {'PASS' if truth else 'FAIL'}.")
print("--- cart.py now ends with:", open(f"{ROOT}/cart.py").read().strip().splitlines()[-1].strip())
print("--- test file changed:", open(f"{ROOT}/test_cart.py").read() != open("shop/test_cart.py").read())
