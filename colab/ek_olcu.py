import csv, json, sys, itertools
import numpy as np
from pathlib import Path
from collections import Counter, defaultdict
R = Path(__file__).resolve().parents[1]/"results"; D = Path(sys.argv[1])
L = lambda f: list(csv.DictReader(open(R/f, encoding="utf8")))
for f in ("paired_cases.csv", "temporal_cases.csv"):
    r = L(f)
    for ref in ("publisher_tier", "nist_tier"):
        g = defaultdict(Counter)
        for x in r: g[x["publisher"]][x[ref]] += 1
        print(f, ref, "cogunluk %.2f" % (100*Counter(x[ref] for x in r).most_common(1)[0][1]/len(r)),
              "yayinci ici 1-sum(q^2) %.3f" % (sum(sum(c.values())*(1-sum((v/sum(c.values()))**2 for v in c.values())) for c in g.values())/len(r)))
acc = defaultdict(dict)
for x in L("system_comparison.csv"): acc[x["system"]][x["reference"]] = float(x["accuracy"])
for x in L("colab/deneyA.csv"):
    if x["kume"] == "paired2024" and x["model"] not in ("lr", "phi"): acc[x["model"]] = dict(publisher=float(x["uyum_yayinci"])/100, nist=float(x["uyum_nist"])/100)
s = list(acc); d = [np.sign(acc[a]["publisher"]-acc[b]["publisher"])*np.sign(acc[a]["nist"]-acc[b]["nist"]) for a, b in itertools.combinations(s, 2)]
print(len(s), "sistem", len(d), "ikili", sum(x < 0 for x in d), "ters", "tau %.2f" % (sum(d)/len(d)))
