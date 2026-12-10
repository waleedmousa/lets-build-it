"""Runtime Labs 10: every experiment in the episode, run for real.
minigit.py does all the writing. The real git is only used to check the result."""
import glob, os, shutil, subprocess, sys, tempfile, zlib, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import minigit as mg
ROOT = tempfile.mkdtemp(prefix="lab10_repo_"); COPY = tempfile.mkdtemp(prefix="lab10_copy_"); os.chdir(ROOT)  # a new empty folder every run
git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True)
objs = lambda: sorted(p[len(".git/objects/"):].replace("/", "") for p in glob.glob(".git/objects/??/*"))
def put(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True); open(path, "w").write(text)
mg.init()
print("== 1. a file becomes an object")
sha = mg.write_object("blob", b"hello\n"); raw = zlib.decompress(open(f".git/objects/{sha[:2]}/{sha[2:]}", "rb").read())
print("minigit name:", sha); print("stored bytes:", raw); print("sha1 of those bytes:", hashlib.sha1(raw).hexdigest())
print("real git hash-object:", subprocess.run(["git", "hash-object", "--stdin"], input="hello\n", capture_output=True, text=True).stdout.strip())
put("a.txt", "hello\n"); put("copy_of_a.txt", "hello\n"); put("b.txt", "goodbye\n"); before = set(objs()); t1 = mg.write_tree()
new = set(objs()) - before; kinds = [mg.read_object(s)[0] for s in new]
print("three files, two with the same content -> new blobs:", kinds.count("blob"), "| objects now:", len(objs()))
print("== 2. a folder becomes a tree")
print(git("cat-file", "-p", t1).stdout.strip())
before = set(objs()); os.rename("b.txt", "renamed.txt"); t2 = mg.write_tree(); new = set(objs()) - before
print("rename one file -> new objects:", sorted(mg.read_object(s)[0] for s in new), "| tree id changed:", t1 != t2)
print("== 3. a commit")
for f in ("a.txt", "copy_of_a.txt", "renamed.txt"): os.remove(f)
shutil.rmtree(".git"); mg.init()
put("readme.txt", "Runtime Labs, lab 10\n"); put("app/main.py", "".join(f"print('line {i}')\n" for i in range(1, 1001)))
n0 = len(objs()); c1 = mg.commit("frist commit", 1765300000); n1 = len(objs()); print("commit 1:", c1[:7], "| objects:", n1, f"(+{n1-n0})")
print(git("cat-file", "-p", c1).stdout.strip())
c2 = mg.commit("nothing changed", 1765300600); n2 = len(objs()); print("commit 2, nothing changed:", c2[:7], "| objects:", n2, f"(+{n2-n1})", "| new kinds:", "commit only" if n2 - n1 == 1 else "?")
print("== 4. change one line")
src = open("app/main.py").read().replace("print('line 500')", "print('line five hundred')"); put("app/main.py", src)
before = set(objs()); c3 = mg.commit("change one line", 1765301200); new = set(objs()) - before
print("commit 3:", c3[:7], "| new objects:", sorted(mg.read_object(s)[0] for s in new))
blobs = [s for s in objs() if mg.read_object(s)[0] == "blob" and len(mg.read_object(s)[1]) > 1000]
for s in blobs: print("  big blob", s[:7], "holds", len(mg.read_object(s)[1]), "bytes,", mg.read_object(s)[1].count(b"\n"), "lines | on disk", os.path.getsize(f".git/objects/{s[:2]}/{s[2:]}"), "bytes")
print("real git log:"); print(git("log", "--oneline").stdout.strip()); print("real git fsck:", repr((git("fsck").stdout + git("fsck").stderr).strip()))
loose = sum(os.path.getsize(p) for p in glob.glob(".git/objects/??/*"))
shutil.copytree(".git", COPY, dirs_exist_ok=True)
g = git("gc", "-q"); packs = glob.glob(".git/objects/pack/*.pack")
print("loose objects total:", loose, "bytes | after real `git gc`:", sum(os.path.getsize(p) for p in packs), "bytes in", len(packs), "pack |", g.stderr.strip()[:80])
shutil.rmtree(".git"); shutil.copytree(COPY, ".git")
print("== 5. break it")
s = blobs[0]; p = f".git/objects/{s[:2]}/{s[2:]}"; full = zlib.decompress(open(p, "rb").read()); bad = full.replace(b"line 1'", b"line 7'", 1)
os.chmod(p, 0o644); open(p, "wb").write(zlib.compress(bad)); print("changed bytes:", sum(a != b for a, b in zip(full, bad)))
r = git("fsck"); print("real git fsck after one changed byte:"); print((r.stdout + r.stderr).strip()[:400])
open(p, "wb").write(zlib.compress(full)); print("restored | fsck:", repr((git("fsck").stdout + git("fsck").stderr).strip()))
# fix the typo in the FIRST commit message and replay history on top of it
chain = []; sha = mg.head()
while sha:
    text = mg.read_object(sha)[1].decode(); chain.append((sha, text)); par = [l.split()[1] for l in text.split("\n\n")[0].splitlines() if l.startswith("parent ")]; sha = par[0] if par else None
chain.reverse(); before = set(objs()); newparent, mapping = None, []
for i, (old, text) in enumerate(chain):
    if i == 0: text = text.replace("frist commit", "first commit")
    else: text = text.replace(f"parent {chain[i-1][0]}", f"parent {newparent}")
    newparent = mg.write_object("commit", text.encode()); mapping.append((old[:7], newparent[:7]))
new = set(objs()) - before
print("fix one typo in commit 1 ->", mapping, "| ids changed:", sum(a != b for a, b in mapping), "of", len(mapping), "| new objects:", sorted(mg.read_object(s)[0] for s in new))
open(".git/refs/heads/main", "w").write(newparent + "\n"); print(git("log", "--oneline").stdout.strip())
print("== extra: the old cards are still there, and a full restore from one commit id")
print("old commit objects still in the folder after the rewrite:", all(os.path.exists(f".git/objects/{o[:2]}/{o[2:]}") for o, _ in chain), "| objects now:", len(objs()))
want = {p: open(p).read() for p in ("readme.txt", "app/main.py")}
os.remove("readme.txt"); shutil.rmtree("app"); print("working folder after deleting everything:", [f for f in os.listdir(".") if f != ".git"])
mg.checkout(newparent); print("after minigit checkout of the newest commit:", sorted(f for f in os.listdir(".") if f != ".git"), "| every byte back:", all(open(p).read() == t for p, t in want.items()))
mg.checkout(chain[0][0]); print("after checkout of the ORIGINAL first commit:", open("app/main.py").read().splitlines()[499])
