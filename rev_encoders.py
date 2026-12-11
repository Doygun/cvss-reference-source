import csv, gzip, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "colab")
from null_analiz import IX
from sklearn.metrics import f1_score
macro_f1 = lambda pred, ref: f1_score(ref, pred, labels=sorted(set(ref)), average="macro", zero_division=0)
T = list(IX); D = Path("colab/sonuc_rev"); OUT = Path("results/rev/E2021_2025/replication")
L = lambda p: [json.loads(l) for l in gzip.open(p, "rt", encoding="utf8")]
repl = L("colab/drive_F2_CVSS_rev/paket_rev/repl2026.jsonl.gz")
test = [r for r in L("colab/paket/test2026.jsonl.gz") if r["n"]]
lr = {r["cve"]: r for r in csv.DictReader(open(OUT/"replication_cases.csv", encoding="utf8"))}
ps = sorted({r["publisher"] for r in repl}); g = np.array([ps.index(r["publisher"]) for r in repl])
dr = np.random.default_rng(42).multinomial(len(ps), np.full(len(ps), 1/len(ps)), size=10000)
def stat(preds):
    hit = lambda src, ref: np.mean([[a == r[ref] for a, r in zip(s, repl)] for s in preds[src]], 0)
    gp, gn = hit("n", "p")-hit("p", "p"), hit("n", "n")-hit("p", "n")
    W = np.array([[np.sum(g == i), gp[g == i].sum(), gn[g == i].sum()] for i in range(len(ps))])
    v = W[:, 2]-W[:, 1]; lo, hi = np.percentile(100*(dr@v)/(dr@W[:, 0]), [2.5, 97.5])
    acc = {f"{s}>{t}": 100*float(np.mean(hit(s, t))) for s in "pn" for t in "pn"}
    return dict(n=len(repl), **acc, gap_p=100*W[:, 1].sum()/len(repl), gap_n=100*W[:, 2].sum()/len(repl), interaction=100*v.sum()/len(repl), low=lo, high=hi)
rows = [dict(model="LR", seeds=1, **stat({s: [[lr[r["cve"]]["trained_publisher" if s == "p" else "trained_nist"] for r in repl]] for s in "pn"}))]
f1 = []
for enc in ("roberta-base", "SecureBERT", "ModernBERT-base"):
    run = {(s, k): json.load(gzip.open(D/f"B_{enc}_{s}_{k}.json.gz")) for s in "pn" for k in "123"}
    assert all(d["ek_cve"] == [r["cve"] for r in repl] and d["info"]["egitim"] == "train2125.jsonl.gz" for d in run.values())
    rows.append(dict(model=enc, seeds=3, **stat({s: [[T[i] for i in np.argmax(run[s, k]["ek_prob"], 1)] for k in "123"] for s in "pn"})))
    for s, ref in (("p", "p"), ("n", "n"), ("p", "n"), ("n", "p")):
        vals = []
        for k in "123":
            d = dict(zip(run[s, k]["cve"], np.argmax(run[s, k]["prob"], 1)))
            vals.append(macro_f1([T[d[r["cve"]]] for r in test], [r[ref] for r in test]))
        f1.append(dict(model=enc, train=s, reference=ref, n=len(test), macro_f1=100*np.mean(vals), sd=100*np.std(vals, ddof=1)))
loss = [dict(training=k, model=enc, label=s, seeds=3, final_loss_mean=float(np.mean(v)), final_loss_sd=float(np.std(v, ddof=1)), final_loss_min=min(v), final_loss_max=max(v))
        for k, d in (("E2024", Path("colab/sonuc")), ("E2021_2025", D)) for enc in ("roberta-base", "SecureBERT", "ModernBERT-base") for s in "pn"
        for v in [[json.load(gzip.open(d/f"B_{enc}_{s}_{t}.json.gz"))["info"]["son_kayip"] for t in "123"]]]
for name, data in (("replication_encoders.csv", rows), ("../rev/macro_f1_encoders.csv", f1), ("../rev/encoder_final_loss.csv", loss)):
    with open(OUT/name, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, data[0].keys()); w.writeheader(); w.writerows(data)
for x in rows + f1 + loss: print({k: round(v, 2) if isinstance(v, float) else v for k, v in x.items()})
