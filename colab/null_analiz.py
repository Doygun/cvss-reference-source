import csv, sys
import numpy as np
from pathlib import Path
import os
R = Path(os.environ["F2_RESULTS"]) if os.environ.get("F2_RESULTS") else Path(__file__).resolve().parents[1]/"results"
T = ["NONE","LOW","MEDIUM","HIGH","CRITICAL"]; IX = {t:i for i,t in enumerate(T)}

def parts(rows, pred, ref, level="publisher"):
    out = {}
    g = {}
    for r in rows: g.setdefault(r["publisher"] if level == "publisher" else "all", []).append(r)
    for k, rs in g.items():
        P = np.bincount([IX.get(r[pred], 5) for r in rs], minlength=6); Q = np.bincount([IX[r[ref]] for r in rs], minlength=6)
        out[k] = (len(rs), sum(r[pred] == r[ref] for r in rs), float((P*Q)[:5].sum())/len(rs))
    return out

def run(rows, a, b, draws=10000):
    ps = sorted({r["publisher"] for r in rows}); M = {}
    for m in (a, b):
        for ref in ("publisher_tier", "nist_tier"):
            d = parts(rows, m, ref); M[m, ref] = np.array([d[p] for p in ps])
    D = np.random.default_rng(42).multinomial(len(ps), np.full(len(ps), 1/len(ps)), size=draws)
    n = M[a, "nist_tier"][:, 0]; S = lambda v: (100*v.sum()/n.sum(), *np.percentile(100*(D@v)/(D@n), [2.5, 97.5]))
    for m in (a, b):
        for k, name in ((1, "gozlenen"), (2, "null"),):
            print(f"{m:18s} {name:9s} yayinci {100*M[m,'publisher_tier'][:,k].sum()/n.sum():6.2f}  NIST {100*M[m,'nist_tier'][:,k].sum()/n.sum():6.2f}")
        v = (M[m,"nist_tier"][:,1]-M[m,"nist_tier"][:,2])-(M[m,"publisher_tier"][:,1]-M[m,"publisher_tier"][:,2])
        print(f"{m:18s} NIST-yayinci farkinin icerik bolumu %.2f [%.2f, %.2f]" % S(v))
    I = lambda k: (M[b,"nist_tier"][:,k]-M[a,"nist_tier"][:,k])-(M[b,"publisher_tier"][:,k]-M[a,"publisher_tier"][:,k])
    for lab, v in (("etkilesim gozlenen", I(1)), ("etkilesim null (dagilim)", I(2)), ("etkilesim icerik", I(1)-I(2))):
        print(f"{lab:26s} %.2f [%.2f, %.2f]" % S(v))

if __name__ == "__main__":
    r = list(csv.DictReader(open(R/"paired_cases.csv", encoding="utf8")))
    print("== 2024 LR/Phi"); run(r, "lr", "phi")
    print("== 2024 VulDB'siz"); run([x for x in r if x["publisher"] != "cna@vuldb.com"], "lr", "phi")
    t = list(csv.DictReader(open(R/"temporal_cases.csv", encoding="utf8")))
    print("== 2026 yayinci/NIST etiketli LR"); run(t, "trained_publisher", "trained_nist")
    for lev in ("publisher", "all"):
        for m in ("lr", "phi"): print(lev, m, {ref: [round(100*sum(x[k] for x in parts(r, m, ref, lev).values())/len(r), 2) for k in (1, 2)] for ref in ("publisher_tier", "nist_tier")})
