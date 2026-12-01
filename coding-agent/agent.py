# Let's Build It: a coding agent in one file. A model, three tools, a loop, and a harness that checks.
import json, subprocess
from llama_cpp import Llama

llm = Llama("model.gguf", n_ctx=4096, n_threads=2, verbose=False, seed=0)
ROOT = "shop"                                    # the folder the agent is allowed to work in
CHECK = "python3 test_cart.py"                   # how WE decide the job is done
TESTS = open(f"{ROOT}/test_cart.py").read()      # our own copy of the tests, taken before the agent starts

# 1. THE TOOLS: plain functions. The model has no hands; these are its hands.
def read_file(path):
    lines = open(f"{ROOT}/{path}").read().splitlines()
    return "\n".join(f"{number}: {line}" for number, line in enumerate(lines, 1))

def run_command(command):
    done = subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=30)
    return (done.stdout + done.stderr)[-1500:] or "(no output)"

def replace_line(path, line, new):
    if "test" in path:
        return "REFUSED: the harness does not let you edit tests"
    lines = open(f"{ROOT}/{path}").read().splitlines()
    if not 1 <= int(line) <= len(lines):
        return f"ERROR: the file has lines 1 to {len(lines)}"
    lines[int(line) - 1] = new
    open(f"{ROOT}/{path}", "w").write("\n".join(lines) + "\n")
    return "edited. The file is now:\n" + read_file(path)

TOOLS = {"read_file": read_file, "run_command": run_command, "replace_line": replace_line}

# 4. THE HARNESS: never trust "done". Put OUR tests back (in case a command changed them), then run them.
def check():
    open(f"{ROOT}/test_cart.py", "w").write(TESTS)
    return subprocess.run(CHECK, shell=True, cwd=ROOT, capture_output=True, text=True)

# 2. THE NOTE: how the model must ask for a tool
SYSTEM = """You are a coding agent. You cannot see or run anything yourself.
To act, reply with ONE JSON object and nothing else:
{"tool": "read_file", "path": "..."}
{"tool": "run_command", "command": "..."}
{"tool": "replace_line", "path": "...", "line": 4, "new": "the whole new line, with its leading spaces"}
When the task is finished reply: {"tool": "done", "summary": "..."}
Rules: run the tests first. Read a file before you edit it. Fix the code, never the tests."""

# 3. THE LOOP: ask the model, do what it asked, hand back the result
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
                result = check()
                print(f"step {step}: agent says DONE - harness checked:", "PASS" if result.returncode == 0 else "STILL FAILING")
                if result.returncode == 0: return True
                messages.append({"role": "user", "content": "Not done. I ran the tests myself and they still fail:\n" + (result.stdout + result.stderr)[-800:] + "\nRead cart.py, then edit it."})
                continue
            tool = TOOLS.get(call.pop("tool", None))
            try:
                result = tool(**call) if tool else "ERROR: unknown tool"
            except Exception as error:
                result = f"ERROR: {error}"
        print(f"step {step}: {json.dumps(call)}")
        messages.append({"role": "user", "content": "RESULT:\n" + result})
    print("ran out of steps. Harness final check:", "PASS" if check().returncode == 0 else "STILL FAILING")
    return False

if __name__ == "__main__":
    agent("The tests in test_cart.py fail. Find the bug and fix it. Run `python3 test_cart.py` to check.")
