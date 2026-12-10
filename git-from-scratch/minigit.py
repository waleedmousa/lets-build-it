"""minigit: enough of Git to make commits that real Git can read. Objects are zlib files named by their SHA-1."""
import hashlib, os, sys, time, zlib
def write_object(kind, data):
    full = kind.encode() + b" " + str(len(data)).encode() + b"\0" + data
    sha = hashlib.sha1(full).hexdigest()
    path = os.path.join(".git", "objects", sha[:2], sha[2:])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f: f.write(zlib.compress(full))
    return sha
def read_object(sha):
    with open(os.path.join(".git", "objects", sha[:2], sha[2:]), "rb") as f: full = zlib.decompress(f.read())
    head, data = full.split(b"\0", 1)
    return head.split()[0].decode(), data
def init():
    for d in ("objects", "refs/heads"): os.makedirs(os.path.join(".git", d), exist_ok=True)
    with open(".git/HEAD", "w") as f: f.write("ref: refs/heads/main\n")
def write_tree(folder="."):
    entries = []
    for name in sorted(os.listdir(folder)):
        if name == ".git": continue
        path = os.path.join(folder, name)
        if os.path.isdir(path): entries.append((name + "/", "40000", write_tree(path)))
        else:
            with open(path, "rb") as f: entries.append((name, "100644", write_object("blob", f.read())))
    entries.sort(key=lambda e: e[0])
    data = b"".join(mode.encode() + b" " + name.rstrip("/").encode() + b"\0" + bytes.fromhex(sha) for name, mode, sha in entries)
    return write_object("tree", data)
def head():
    path = ".git/refs/heads/main"
    return open(path).read().strip() if os.path.exists(path) else None
def commit(message, when=None):
    tree, parent = write_tree(), head()
    stamp = f"{when or int(time.time())} +0000"
    lines = [f"tree {tree}"] + ([f"parent {parent}"] if parent else []) + [f"author lab <lab@example.com> {stamp}", f"committer lab <lab@example.com> {stamp}", "", message, ""]
    sha = write_object("commit", "\n".join(lines).encode())
    with open(".git/refs/heads/main", "w") as f: f.write(sha + "\n")
    return sha
def log():
    sha = head()
    while sha:
        _, data = read_object(sha); text = data.decode(); print(sha[:7], text.split("\n\n", 1)[1].strip())
        parents = [l.split()[1] for l in text.split("\n\n")[0].splitlines() if l.startswith("parent ")]
        sha = parents[0] if parents else None
def restore_tree(sha, folder="."):
    _, data = read_object(sha)
    while data:
        head_, rest = data.split(b"\0", 1); mode, name = head_.decode().split(" ", 1)
        child, data = rest[:20].hex(), rest[20:]; path = os.path.join(folder, name)
        if mode == "40000": os.makedirs(path, exist_ok=True); restore_tree(child, path)
        else:
            with open(path, "wb") as f: f.write(read_object(child)[1])
def checkout(sha):
    _, data = read_object(sha); restore_tree(data.decode().splitlines()[0].split()[1])
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "init": init()
    elif cmd == "commit": print(commit(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    elif cmd == "log": log()
    elif cmd == "checkout": checkout(sys.argv[2])
