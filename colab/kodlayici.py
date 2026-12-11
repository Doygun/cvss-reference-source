import argparse, gzip, json, random, time
from pathlib import Path
import numpy as np, torch, transformers
from transformers import AutoModelForSequenceClassification as M, AutoTokenizer as Tk, get_linear_schedule_with_warmup as sched
a = argparse.ArgumentParser(); a.add_argument("--model"); a.add_argument("--cikti"); a.add_argument("--tohum", type=int, nargs="+", default=[1, 2, 3])
a.add_argument("--limit", type=int); a.add_argument("--epoch", type=int, default=4)

a.add_argument("--paket", default="paket"); a.add_argument("--egitim", default="train.jsonl.gz"); a.add_argument("--ek_test"); a = a.parse_args()
BASE = Path(__file__).resolve().parent; T = ["NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
L = lambda n: [json.loads(l) for l in gzip.open(BASE/a.paket/n, "rt", encoding="utf8")][:a.limit]
tr, te = L(a.egitim), L("test2026.jsonl.gz"); ek = L(a.ek_test) if a.ek_test else []; out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
dev = "cuda" if torch.cuda.is_available() else "cpu"; amp = lambda: torch.autocast(dev, torch.bfloat16, enabled=dev == "cuda")
tk = Tk.from_pretrained(a.model)
enc = lambda rs: [tk(r["text"], truncation=True, max_length=256)["input_ids"] for r in rs]
X, Z, ZE = enc(tr), enc(te), enc(ek)
def batch(ids): return {k: v.to(dev) for k, v in tk.pad({"input_ids": ids}, return_tensors="pt").items()}
for seed in a.tohum:
    for src in ("p", "n"):
        f = out/f"B_{a.model.split('/')[-1]}_{src}_{seed}.json.gz"
        if f.exists(): print("var", f.name); continue
        random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); t = time.time()
        m = M.from_pretrained(a.model, num_labels=5, ignore_mismatched_sizes=True).to(dev)
        y = torch.tensor([T.index(r[src]) for r in tr]); n = len(tr); steps = a.epoch*((n+31)//32)
        opt = torch.optim.AdamW(m.parameters(), lr=2e-5, weight_decay=.01); sc = sched(opt, steps//10, steps)
        for ep in range(a.epoch):
            m.train(); perm = torch.randperm(n).tolist(); tot = 0.
            for i in range(0, n, 32):
                b = perm[i:i+32]
                with amp(): loss = torch.nn.functional.cross_entropy(m(**batch([X[j] for j in b])).logits.float(), y[b].to(dev))
                loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.); opt.step(); sc.step(); opt.zero_grad(); tot += loss.item()*len(b)
            print(f.name, "epoch", ep+1, "kayip %.4f" % (tot/n), flush=True)
            assert np.isfinite(tot)
        m.eval()
        def tahmin(Z):
            order = sorted(range(len(Z)), key=lambda j: len(Z[j])); P = np.zeros((len(Z), 5), np.float32)
            with torch.no_grad(), amp():
                for i in range(0, len(Z), 256):
                    b = order[i:i+256]; P[b] = m(**batch([Z[j] for j in b])).logits.float().softmax(-1).cpu().numpy()
            return P
        P, PE = tahmin(Z), tahmin(ZE)
        info = dict(egitim=a.egitim, model=a.model, revision=getattr(m.config, "_commit_hash", None), etiket=src, tohum=seed, epoch=a.epoch, n_egitim=n, son_kayip=tot/n, sure=time.time()-t,
                    torch=torch.__version__, transformers=transformers.__version__, gpu=torch.cuda.get_device_name() if dev == "cuda" else "cpu")
        tmp = f.with_suffix(".tmp")
        with gzip.open(tmp, "wt") as w: json.dump(dict(info=info, cve=[r["cve"] for r in te], prob=np.round(P, 4).tolist(), ek_cve=[r["cve"] for r in ek], ek_prob=np.round(PE, 4).tolist()), w)
        tmp.replace(f); del m, opt; torch.cuda.empty_cache(); print("bitti", f.name, "%.0f sn" % info["sure"], flush=True)
