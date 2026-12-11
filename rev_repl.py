import csv, gzip, json
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from pilot import write_table
import review_contrasts

OUT = Path("results/rev/E2021_2025/replication"); OUT.mkdir(parents=True, exist_ok=True)
L = lambda p: [json.loads(l) for l in gzip.open(p, "rt", encoding="utf8")]
train = L("data/rev/train2125.jsonl.gz"); repl = [r for r in L("data/rev/repl2026.jsonl.gz") if r["n"]]
test = {r["cve"]: r for r in csv.DictReader(open("results/rev/E2021_2025/temporal_cases.csv", encoding="utf8"))}
pkg = {r["cve"]: r for r in L("colab/paket/test2026.jsonl.gz") if r["cve"] in test}
vec = TfidfVectorizer(ngram_range=(1,2), min_df=2, max_features=50000, sublinear_tf=True)
x = vec.fit_transform([r["text"] for r in train]); xr = vec.transform([r["text"] for r in repl]); xt = vec.transform([pkg[k]["text"] for k in test])
pred = {}
for src in ("p", "n"):
    with threadpool_limits(limits=1):
        m = LogisticRegression(C=1, max_iter=1000, random_state=42).fit(x, [r[src] for r in train])
    pred[src] = m.predict(xr)

    col = "trained_publisher" if src == "p" else "trained_nist"
    assert all(a == test[k][col] for a, k in zip(m.predict(xt), test)), "model temporal.py ile aynı değil"
rows = [(r["cve"], r["publisher"], r["published"], "", r["p"], r["n"], a, b) for r, a, b in zip(repl, pred["p"], pred["n"])]
write_table(OUT/"replication_cases.csv", ["cve","publisher","published","last_modified","publisher_tier","nist_tier","trained_publisher","trained_nist"], rows)
review_contrasts.RESULTS = OUT
row, _, sens = review_contrasts.audit("replication_cases.csv", "trained_publisher", "trained_nist")
acc = {f"{s}>{t}": float(np.mean([(a if s == "p" else b) == (r["p"] if t == "p" else r["n"]) for r, a, b in zip(repl, pred["p"], pred["n"])])) for s in "pn" for t in "pn"}
res = dict(n=len(repl), publishers=row[4], accuracy=acc, gap_p=row[5], gap_n=row[6], interaction=row[7], cluster_low=row[8], cluster_high=row[9],
           inter_agency=float(np.mean([r["p"] == r["n"] for r in repl])), largest_publisher_removed=dict(zip(("interaction_low","interaction_high"), sens[1][-2:])),
           draws=10000, seed=42, definition="rev-q2/YINELEME_TANIMI.md")
(OUT/"replication_lr.json").write_text(json.dumps(res, indent=2), encoding="utf8"); print(json.dumps(res, indent=1))
