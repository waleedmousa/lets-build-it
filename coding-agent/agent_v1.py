# Version 1: the bare agent. A model, three tools, a note, and a loop. (It will misbehave. That is the point.)
import json, subprocess
from llama_cpp import Llama

llm = Llama("model.gguf", n_ctx=4096, n_threads=2, verbose=False, seed=0)
ROOT = "shop"

def read_file(path):
    return open(f"{ROOT}/{path}").read()

def run_command(command):
    done = subprocess.run(command, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=30)
    return (done.stdout + done.stderr)[-1500:] or "(no output)"

def edit_file(path, old, new):
    text = open(f"{ROOT}/{path}").read()
    if old not in text:
        return "ERROR: old text not found"
    open(f"{ROOT}/{path}", "w").write(text.replace(old, new, 1))
    return "edited"

TOOLS = {"read_file": read_file, "run_command": run_command, "edit_file": edit_file}

SYSTEM = """You are a coding agent. You cannot see or run anything yourself.
To act, reply with ONE JSON object and nothing else:
{"tool": "read_file", "path": "..."}
{"tool": "run_command", "command": "..."}
{"tool": "edit_file", "path": "...", "old": "exact text to replace", "new": "replacement"}
When the task is finished reply: {"tool": "done", "summary": "..."}"""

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
                print(f"step {step}: agent says DONE - {call.get('summary')}")
                return
            tool = TOOLS.get(call.pop("tool", None))
            try:
                result = tool(**call) if tool else "ERROR: unknown tool"
            except Exception as error:
                result = f"ERROR: {error}"
        print(f"step {step}: {json.dumps(call)}")
        messages.append({"role": "user", "content": "RESULT:\n" + result})
    print("gave up after", max_steps, "steps")

if __name__ == "__main__":
    agent("The tests in test_cart.py fail. Find the bug and fix it. Run `python3 test_cart.py` to check.")
