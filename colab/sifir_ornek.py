import argparse, gzip, json, os, time
from pathlib import Path
from istem import SCHEMA, SYSTEM, USER, vector
from cvss31 import score, tier
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--model"); a.add_argument("--veri", choices=["paired2024", "test2026"])
    a.add_argument("--cikti"); a.add_argument("--limit", type=int); a.add_argument("--mock", action="store_true"); a = a.parse_args()
    BASE = Path(__file__).resolve().parent
    rows = [json.loads(l) for l in gzip.open(BASE/"paket"/f"{a.veri}.jsonl.gz", "rt", encoding="utf8")]
    if a.veri == "test2026": rows = [r for r in rows if r["n"]]
    rows = rows[:a.limit]
    out = Path(a.cikti); out.mkdir(parents=True, exist_ok=True)
    f = out/f"A_{a.model.split('/')[-1]}_{a.veri}.jsonl"
    done = set()
    if f.exists():
        good = []
        for l in f.read_text("utf8").splitlines():
            try: done.add(json.loads(l)["cve"]); good.append(l)
            except (json.JSONDecodeError, KeyError): pass
        f.write_text("".join(x+"\n" for x in good), "utf8")
    todo = [r for r in rows if r["cve"] not in done]
    print(f.name, "kalan", len(todo), "/", len(rows), flush=True)
    if not todo: raise SystemExit
    if a.mock:
        import random; rnd = random.Random(1)
        gen = lambda ms: [json.dumps({k: rnd.choice(v["enum"]) for k, v in SCHEMA["properties"].items()}) for _ in ms]
        meta = {"mock": True}
    else:
        import torch, transformers, vllm
        from huggingface_hub import model_info
        rev = model_info(a.model).sha
        meta = dict(vllm=vllm.__version__, transformers=transformers.__version__, torch=torch.__version__, gpu=__import__('subprocess').getoutput('nvidia-smi --query-gpu=name --format=csv,noheader'))
        llm = vllm.LLM(a.model, revision=rev, dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=.9, seed=42)
        try:
            from vllm.sampling_params import StructuredOutputsParams as G; key = "structured_outputs"
        except ImportError:
            from vllm.sampling_params import GuidedDecodingParams as G; key = "guided_decoding"
        try: g = G(json=SCHEMA, disable_any_whitespace=True)
        except TypeError: g = G(json=SCHEMA)
        sp = vllm.SamplingParams(temperature=0, max_tokens=256, seed=42, **{key: g})
        kw = {"chat_template_kwargs": {"enable_thinking": False}} if "Qwen3" in a.model else {}
        gen = lambda ms: [o.outputs[0].text for o in llm.chat(ms, sp, use_tqdm=False, **kw)]
        meta["revision"] = rev
    (out/f"{f.stem}.meta.json").write_text(json.dumps(dict(model=a.model, zaman=time.strftime("%Y-%m-%d %H:%M"), **meta), indent=1), "utf8")
    for i in range(0, len(todo), 500):
        part = todo[i:i+500]; t = time.time()
        raw = gen([[dict(role="system", content=SYSTEM), dict(role="user", content=USER.format(text=r["text"][:4000]))] for r in part])
        with f.open("a", encoding="utf8") as w:
            for r, x in zip(part, raw):
                try: v = vector(json.loads(x))
                except json.JSONDecodeError: v = None
                s = score(v) if v else None
                w.write(json.dumps(dict(cve=r["cve"], raw=x, vec=v, score=s, tier=tier(s) if v else None))+"\n")
            w.flush(); os.fsync(w.fileno())
        print(f"{i+len(part)}/{len(todo)}  {time.time()-t:.0f} sn", flush=True)
