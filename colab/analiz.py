import csv, gzip, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from null_analiz import IX, R
D = Path(sys.argv[1]); OUT = R/"colab"; OUT.mkdir(exist_ok=True); B = 10000
REF = ("publisher_tier", "nist_tier"); H = {"HIGH", "CRITICAL"}
def blocks(rows, pred, hit=None):
    ps = sorted({r["publisher"] for r in rows}); g = {p: [] for p in ps}
    for r in rows: g[r["publisher"]].append(r)
    M = np.zeros((len(ps), 5))
    for i, p in enumerate(ps):
        rs = g[p]; M[i, 0] = len(rs); P = np.bincount([IX.get(r[pred], 5) for r in rs], minlength=6)
        for j, ref in enumerate(REF):
            Q = np.bincount([IX[r[ref]] for r in rs], minlength=6)
            M[i, 1+2*j] = sum(r[pred] == r[ref] for r in rs); M[i, 2+2*j] = (P*Q)[:5].sum()/len(rs)
    return M
def ci(v, n, dr): return [100*v.sum()/n.sum(), *np.percentile(100*(dr@v)/(dr@n), [2.5, 97.5])]
def table(rows, models, base, name):
    ps = len({r["publisher"] for r in rows}); dr = np.random.default_rng(42).multinomial(ps, np.full(ps, 1/ps), size=B)
    MB = blocks(rows, base); res = []
    for m in models:
        M = blocks(rows, m); n = M[:, 0]; x = dict(kume=name, model=m, n=int(n.sum()), gecersiz=sum(r[m] not in IX for r in rows),
            isaretlenen=sum(r[m] in H for r in rows), uyum_yayinci=100*M[:, 1].sum()/n.sum(), uyum_nist=100*M[:, 3].sum()/n.sum())
        for k, v in dict(fark=M[:, 3]-M[:, 1], fark_icerik=(M[:, 3]-M[:, 4])-(M[:, 1]-M[:, 2]),
                         etk=(M[:, 3]-M[:, 1])-(MB[:, 3]-MB[:, 1]),
                         etk_icerik=((M[:, 3]-M[:, 4])-(M[:, 1]-M[:, 2]))-((MB[:, 3]-MB[:, 4])-(MB[:, 1]-MB[:, 2]))).items():
            x[k], x[k+"_alt"], x[k+"_ust"] = ci(v, n, dr)
        same = [r for r in rows if r["publisher_tier"] == r["nist_tier"]]; Sb = blocks(same, m); k = len(Sb)
        ds = np.random.default_rng(42).multinomial(k, np.full(k, 1/k), size=B)
        x["beceri"], x["beceri_alt"], x["beceri_ust"] = ci(Sb[:, 3]-Sb[:, 4], Sb[:, 0], ds); x["kapi"] = x["beceri_alt"] > 0
        res.append(x)
        print(f"{name:14s}{m:30s} yay {x['uyum_yayinci']:5.1f} nist {x['uyum_nist']:5.1f} icerik farki {x['fark_icerik']:6.2f} [{x['fark_icerik_alt']:.1f},{x['fark_icerik_ust']:.1f}] etk(-{base}) {x['etk']:6.2f} [{x['etk_alt']:.1f},{x['etk_ust']:.1f}] icerik {x['etk_icerik']:6.2f} [{x['etk_icerik_alt']:.1f},{x['etk_icerik_ust']:.1f}] beceri {x['beceri']:.1f} [{x['beceri_alt']:.1f},{x['beceri_ust']:.1f}] gecersiz {x['gecersiz']}")
    return res
def save(name, rows):
    if not rows: return
    with open(OUT/name, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
load = lambda f: list(csv.DictReader(open(R/f, encoding="utf8")))
Arows = []
for veri, f, base in (("paired2024", "paired_cases.csv", "lr"), ("test2026", "temporal_cases.csv", "trained_nist")):
    rows = load(f); ms = []
    for p in sorted(D.glob(f"A_*_{veri}.jsonl")):
        d = {x["cve"]: x["tier"] for x in map(json.loads, p.read_text("utf8").splitlines())}
        eks = {r["cve"] for r in rows}-d.keys()
        if eks: print("ATLANDI (eksik", len(eks), ")", p.name); continue
        m = p.stem[2:-len(veri)-1]; ms.append(m)
        for r in rows: r[m] = d[r["cve"]]
    old = ["lr", "phi"] if veri == "paired2024" else ["trained_publisher", "trained_nist"]
    Arows += table(rows, old+ms, base, veri)
    Arows += table([r for r in rows if r["publisher"] != "cna@vuldb.com"], old+ms, base, veri+"-VulDB")
save("deneyA.csv", Arows)

T = list(IX); test = {}
for l in gzip.open(Path(__file__).resolve().parent/"paket"/"test2026.jsonl.gz", "rt", encoding="utf8"):
    r = json.loads(l); test[r["cve"]] = r
Brows, cov = [], []
for enc in sorted({p.name[2:].rsplit("_", 2)[0] for p in D.glob("B_*.json.gz")}):
    runs = {}
    for p in D.glob(f"B_{enc}_[pn]_*.json.gz"):
        d = json.load(gzip.open(p)); src, seed = p.name[:-8].rsplit("_", 2)[1:]
        runs[src, seed] = dict(zip(d["cve"], np.argmax(d["prob"], 1)))
    seeds = sorted({s for k, s in runs if k == "p"} & {s for k, s in runs if k == "n"})
    if not all(len(v) == len(test) for v in runs.values()): print("ATLANDI (kısmi)", enc); continue
    pair = [r for r in test.values() if r["n"]]; ps = sorted({r["publisher"] for r in pair}); ix = {p: i for i, p in enumerate(ps)}
    V = np.zeros((len(ps), 5))
    acc = {k: [] for k in ("pp", "pn", "np", "nn")}
    for s in seeds:
        rows = [dict(publisher=r["publisher"], publisher_tier=r["p"], nist_tier=r["n"], P=T[runs["p", s][r["cve"]]], N=T[runs["n", s][r["cve"]]]) for r in pair]
        MP, MN = blocks(rows, "P"), blocks(rows, "N"); n = MP[:, 0]
        V += np.c_[n, MN[:, 1]-MP[:, 1], MN[:, 3]-MP[:, 3], MN[:, 2]-MP[:, 2], MN[:, 4]-MP[:, 4]]/len(seeds)
        for k, v in (("pp", MP[:, 1]), ("pn", MP[:, 3]), ("np", MN[:, 1]), ("nn", MN[:, 3])): acc[k].append(v)
    for label, keep in (("tum", np.ones(len(ps), bool)), ("VulDB'siz", np.array([p != "cna@vuldb.com" for p in ps]))):
        W = V[keep]; dr = np.random.default_rng(42).multinomial(len(W), np.full(len(W), 1/len(W)), size=B); n = W[:, 0]
        ac = {k: [100*u[keep].sum()/n.sum() for u in v] for k, v in acc.items()}
        x = dict(kodlayici=enc, kume=label, tohum=len(seeds), **{k: np.mean(v) for k, v in ac.items()}, **{k+"_ss": np.std(v, ddof=1) if len(v) > 1 else 0 for k, v in ac.items()})
        for k, v in dict(yayinci_ucu=W[:, 1], nist_ucu=W[:, 2], etk=W[:, 2]-W[:, 1], etk_null=W[:, 4]-W[:, 3], etk_icerik=(W[:, 2]-W[:, 4])-(W[:, 1]-W[:, 3])).items(): x[k], x[k+"_alt"], x[k+"_ust"] = ci(v, n, dr)
        Brows.append(x); print(enc, label, {k: (round(float(v), 2) if not isinstance(v, (str, int)) else v) for k, v in x.items()})
    for src in "pn":
        for has in (True, False):
            rs = [r for r in test.values() if bool(r["n"]) == has]
            cov.append(dict(kodlayici=enc, etiket=src, nist_var=has, n=len(rs), uyum=100*np.mean([np.mean([T[runs[src, s][r["cve"]]] == r["p"] for r in rs]) for s in seeds])))
save("deneyB.csv", Brows); save("deneyB_kapsam.csv", cov)
