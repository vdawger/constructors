"""Re-download every datasheet listed in sources.csv into this folder (python3 fetch.py)."""
import csv, os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "sources.csv")) as f:
    for row in csv.DictReader(f):
        path = os.path.join(HERE, row["category"], row["file"] + ".pdf")
        if os.path.exists(path):
            continue
        if not row["source_url"]:
            print("no URL, fetch by hand:", path, row["lcsc"])
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(row["source_url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as out:
            out.write(r.read())
        print("fetched", path)
