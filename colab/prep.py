import csv, gzip, json, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from history import records
from pilot import RAW, classify, feed_items
from temporal import cohort, normalize
OUT = ROOT/"colab"/"paket"; OUT.mkdir(exist_ok=True)
def dump(name, rows):
    with gzip.open(OUT/name, "wt", encoding="utf8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False)+"\n")
    print(name, len(rows))
en = lambda c: next((d["value"] for d in c["descriptions"] if d["lang"] == "en"), "")
cases = {r["cve"] for r in csv.DictReader(open(ROOT/"results"/"paired_cases.csv", encoding="utf8"))}
text = {c["id"]: en(c) for c in records("benchmark") if c["id"] in cases}
late = cases - text.keys()
if late: text.update({c["id"]: en(c) for c in feed_items(RAW/"CVE-2024.json.xz") if c["id"] in late})
assert text.keys() == cases and all(text.values())
dump("paired2024.jsonl.gz", [dict(cve=k, text=text[k]) for k in sorted(text)])
st = Counter(); train = list(cohort(2024, st)); known = {normalize(r[2]) for r in train}
test = [r for r in cohort(2026, st) if normalize(r[2]) not in known]
K = ("cve", "publisher", "text", "p", "n", "published")
dump("train.jsonl.gz", [dict(zip(K, r)) for r in train]); dump("test2026.jsonl.gz", [dict(zip(K, r)) for r in test])
assert len(train) == 11096 and len(test) == 39916 and sum(r[4] is not None for r in test) == 5178
