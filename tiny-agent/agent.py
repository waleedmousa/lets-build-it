import json, os, shutil
from llama_cpp import Llama

llm = Llama("model.gguf", n_ctx=4096, n_threads=2, verbose=False, seed=0)
DESK = "desk"
MESS = ["cat.jpg", "song.mp3", "cv.pdf", "beach.png", "notes.txt", "mix.mp3"]

def make_mess():                      # six empty files to practise on
    shutil.rmtree(DESK, ignore_errors=True)
    os.makedirs(DESK)
    for name in MESS:
        open(f"{DESK}/{name}", "w").close()

# 1. THE TOOLS: plain functions. The model has no hands; these are its hands.
def list_files():
    loose = sorted(f for f in os.listdir(DESK) if os.path.isfile(f"{DESK}/{f}"))
    return ", ".join(loose) or "the desk is clear"

def move_file(name, folder):
    if name not in os.listdir(DESK) or folder not in ("pictures", "music", "documents"):
        return "ERROR: no such file, or the folder is not pictures, music or documents"
    os.makedirs(f"{DESK}/{folder}", exist_ok=True)
    shutil.move(f"{DESK}/{name}", f"{DESK}/{folder}/{name}")
    return f"moved {name} to {folder}"

TOOLS = {"list_files": list_files, "move_file": move_file}

# 2. THE NOTE: how the model must ask for a tool
NOTE = """You tidy a desk. You cannot see or move anything yourself.
To act, reply with ONE JSON object and nothing else:
{"tool": "list_files"}
{"tool": "move_file", "name": "...", "folder": "pictures, music or documents"}
When the desk is clear reply: {"tool": "done"}"""

# 3. THE LOOP: ask the model, do what it asked, hand back the result
def agent(task, max_steps=12):
    messages = [{"role": "system", "content": NOTE}, {"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        reply = llm.create_chat_completion(messages, temperature=0, max_tokens=80, stop=["\n"])["choices"][0]["message"]["content"]
        messages.append({"role": "assistant", "content": reply})
        try:
            call = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
            if call["tool"] == "done":
                print(f"step {step}: done")
                return
            result = TOOLS[call.pop("tool")](**call)
        except Exception as error:
            result = f"ERROR: {error}"
        print(f"step {step}: {reply} -> {result}")
        messages.append({"role": "user", "content": "RESULT: " + result})
    print("ran out of steps")

if __name__ == "__main__":
    make_mess()
    agent("Tidy the desk. Put every file in the right folder.")
    print("left on the desk:", list_files())
