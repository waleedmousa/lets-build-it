"""Lab 13: build passengers.db (1,000,000 rows, no index) so you can repeat the terminal session from the video."""
import os, random, sqlite3
N = 1_000_000
random.seed(13); ids = random.sample(range(10_000_000, 99_999_999), N)      # the same passengers as index.py
if os.path.exists("passengers.db"): os.remove("passengers.db")
db = sqlite3.connect("passengers.db"); db.execute("create table passengers (id integer, name text)")
db.executemany("insert into passengers values (?, ?)", ((v, f"p{v}") for v in ids)); db.commit(); db.close()
print("passengers.db is ready:", f"{N:,}", "rows. The passenger from the video is", ids[734_112])
