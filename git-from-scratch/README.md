# Runtime Labs 10 · I rebuilt Git in 60 lines of Python

`minigit.py` is 60 lines. It imports nothing outside Python's standard library and never calls Git.
It writes a few small files into a `.git` folder, and the real Git reads them as its own commits.

Two files. `minigit.py` is the tiny Git. `lab10.py` runs the five experiments from the video in a new
empty folder and uses the real `git` only to check the results.

## The idea in three words

The video uses three everyday names for Git's three kinds of object.

| In the video | Git's name | What it holds | Where to look |
|---|---|---|---|
| photo | blob | the content of one file, with no name on it | `write_object("blob", ...)` |
| album page | tree | a list: this name goes with that photo, or with that other page | `write_tree()` |
| card | commit | which album page is on top, which card came before, who and when, your message | `commit()` |

Every object is stored the same way: a short label, the content, compressed, in a file named by the
SHA-1 fingerprint of the label plus content. That is all of `write_object()`.

## Run it (about a minute)

You need Python 3.9 or newer and Git installed (the lab asks the real Git to check our work).

```bash
python lab10.py
```

It prints the same lines as `expected-output.txt`. The commit times are fixed in the script, so you
should get the same IDs we did: `fa15f91`, `523d22b`, `b5c1a9c`.

To play with the tiny Git by hand, in an empty folder:

```bash
python /path/to/minigit.py init
echo hello > a.txt
python /path/to/minigit.py commit "my first commit"
git log --oneline        # the real Git reads it
git cat-file -p HEAD     # read your own card
```

## What we measured

| # | Experiment | Result |
|---|---|---|
| 1 | A file becomes a photo | The word `hello` gets the ID `ce013625030ba8dba906f756967f9e9ca394464a`, the same 40 characters the real `git hash-object` gives. Three files, two with the same content: 2 photos, not 3 |
| 2 | A folder becomes an album page | Renaming a file changes nothing inside it. New objects: one album page. No new photo |
| 3 | A commit is a note on the back | The first commit is 5 objects: 2 photos, 2 album pages, 1 card. A commit that changes nothing adds exactly 1 object, a card pointing at the same album page |
| 4 | Change one line | One changed line in a 1,000-line file: 4 new objects, and the whole file is stored again (17,902 bytes, 2,196 on disk after compression). The real `git gc` turned 5,107 bytes of loose objects into one 2,876-byte pack |
| 5 | Break it | One changed byte inside a stored photo: `git fsck` reports `hash-path mismatch`. Fixing a typo in the first commit message changes the IDs of all 3 commits, and the 3 old commits are still in the folder afterwards |

Also in the run: after deleting every file in the working folder, one commit ID is enough for the
60 lines to bring every byte back. That is what checkout is.

## Honest limits

- This is the storage model only. There is no staging area, no merges, no branches beyond `main`, no packing and no network. Real Git has all of them, and all of them sit on these three objects.
- It handles plain files and folders. No symlinks, no executable bit, no ignore rules.
- Pack sizes can differ a little with another Git version. Ours was Git 2.43.
- Do not point it at a repository you care about. `lab10.py` always works in a new temporary folder.

## Homework

On a repository you already have, run `git cat-file -p HEAD` and read your own card. Then follow it:
`git cat-file -p` on the tree ID it shows, and again on one of the IDs inside that.

The line to keep: "A commit ID is a fingerprint of the whole history behind it. So a rebase doesn't
change commits, it replaces them, and anyone who has the old ones needs to know before I push."
