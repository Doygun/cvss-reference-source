import sys; sys.path.insert(0,".")
import csv,gzip,json,numpy as np
import review_capacity as rc
from pilot import MODELS,UP,RESULTS
from ranking import HIGH
rows=sorted(csv.DictReader((RESULTS/"paired_cases.csv").open(encoding="utf8")),key=lambda r:r["cve"]); keys=[r["cve"] for r in rows]
G=[]
for m in MODELS:
    s={r["cve_id"]:r["pred_cvss_score"]+(10*rc.TIER[r["pred_severity"]] if m=="lr_direct" else 0) for r in map(json.loads,gzip.open(UP/"results"/f"preds_{m}.jsonl.gz","rt",encoding="utf8"))}
    G.append(np.unique(-np.array([s[k] for k in keys]),return_inverse=True)[1])
h=np.array([r["nist_tier"] in HIGH for r in rows]); w=np.ones(len(keys))
ks=np.array([6900,7000,7100,7200,7230,7255,7280,7300,7400,7500,7600])
d=[rc.missed_rate(g,w,h,ks) for g in G]
for k,a,b in zip(ks,*d): print(k,f"LR {100*a:.2f} Phi {100*b:.2f} fark {100*(b-a):.2f}")

fl=[]
for m in MODELS:
    s={r["cve_id"]:r["pred_severity"] in HIGH for r in map(json.loads,gzip.open(UP/"results"/f"preds_{m}.jsonl.gz","rt",encoding="utf8"))}
    fl.append(np.array([s[k] for k in keys]))
print("own flagged",[int(f.sum()) for f in fl])
_,pub=np.unique([r["publisher"] for r in rows],return_inverse=True); M=pub.max()+1
hp=np.array([r["publisher_tier"] in HIGH for r in rows])
D=np.random.default_rng(42).multinomial(M,np.full(M,1/M),size=10000)
out=[]
for d in D:
    w=d[pub].astype(float); row=[]
    for f in fl:
        b=np.array([max(1,int(round((w*f).sum())))])
        row+= [rc.missed_rate(G[1],w,hh,b)[0]-rc.missed_rate(G[0],w,hh,b)[0] for hh in (hp,h)]
    out.append(row)
out=np.array(out)
for j,name in enumerate(["LR-bütçe yayıncı","LR-bütçe NIST","Phi-bütçe yayıncı","Phi-bütçe NIST"]):
    lo,me,hi=np.quantile(out[:,j],[.025,.5,.975]); print(name,f"{100*lo:.2f} {100*me:.2f} {100*hi:.2f}")
np.save(RESULTS/"rev"/"capacity_ownbudget_boot.npy",out)
