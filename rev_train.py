import gzip, json, re
from collections import Counter
from pathlib import Path
from pilot import RESULTS, classify
from temporal import CUTOFF, cohort, normalize
import rev_data

OUT = Path(__file__).resolve().parent/"data"/"rev"; OUT.mkdir(parents=True, exist_ok=True)
REPL = ("2026-10-01", "2026-12-01")

def rows(stream, keep, stats, need_nist=True):
    for c in stream:
        stats["raw"] += 1
        if c["vulnStatus"] == "Rejected": continue
        date = c["published"][:10]
        if not keep(c, date): continue
        stats["eligible_dates_status"] += 1
        pattern, refs = classify(c)
        if not refs["publisher"] or (need_nist and not refs["nist"]): continue
        stats["publisher_reference"] += 1
        if refs["nist"]: stats["both_sources"] += 1
        elif "nist" in pattern.split("+"): stats["ambiguous_nist_excluded"] += 1; continue
        text = next((d["value"] for d in c["descriptions"] if d["lang"] == "en"), "")
        if len(text.strip()) < 20 or re.search(r"\bCVSS\b", text, flags=re.I): continue
        stats["eligible_text"] += 1
        yield (c["id"], c["sourceIdentifier"].lower(), text, refs["publisher"]["baseSeverity"],
               refs["nist"]["baseSeverity"] if refs["nist"] else None, date, c["lastModified"][:10])

def train_keep(c, date):
    y = int(c["id"].split("-")[1])
    return 2021 <= y <= 2025 and "2021" <= date[:4] <= "2025" and c["lastModified"][:10] < CUTOFF

def dump(name, rs):
    K = ("cve", "publisher", "text", "p", "n", "published")
    with gzip.open(OUT/name, "wt", encoding="utf8") as f:
        for r in rs: f.write(json.dumps(dict(zip(K, r)), ensure_ascii=False)+"\n")

if __name__ == "__main__":
    st = {k: Counter() for k in ("train", "old", "test", "repl")}
    train_all = list(rows(rev_data.records("train2125"), train_keep, st["train"]))
    old = list(cohort(2024, st["old"])); assert len(old) == 11096

    known_old = {normalize(r[2]) for r in old}
    test = [r for r in cohort(2026, st["test"]) if normalize(r[2]) not in known_old]
    assert len(test) == 39916 and sum(r[4] is not None for r in test) == 5178
    repl_pool = list(rows(rev_data.records("repl2026"), lambda c, d: c["id"].startswith("CVE-2026-") and REPL[0] <= d < REPL[1],
                          st["repl"], need_nist=False))

    held = {normalize(r[2]) for r in test} | {normalize(r[2]) for r in repl_pool}
    train = [r for r in train_all if normalize(r[2]) not in held]
    known = {normalize(r[2]) for r in train} | known_old
    repl = [r for r in repl_pool if normalize(r[2]) not in known]
    repl_paired = [r for r in repl if r[4] is not None]

    sub = {r[0] for r in train_all if r[0].startswith("CVE-2024-") and r[5].startswith("2024")}
    ids_old = {r[0] for r in old}

    tids = {r[0] for r in train}; ttext = {normalize(r[2]) for r in train}
    leak = dict(id_test=len(tids & {r[0] for r in test}), id_repl=len(tids & {r[0] for r in repl}),
                text_test=sum(normalize(r[2]) in ttext for r in test), text_repl=sum(normalize(r[2]) in ttext for r in repl))
    years = Counter(r[5][:4] for r in train); idy = Counter(r[0].split("-")[1] for r in train)
    dist = {src: {y: dict(Counter(r[3+i] for r in train if r[5][:4] == y)) for y in sorted(years)} for i, src in enumerate(("publisher", "nist"))}
    summary = dict(definition="CVE kimlik yılı 2021-2025 ve yayın yılı 2021-2025, 31 Aralık 2025 arşivi c778af07, iki kaynak, CVSS 3.1, temporal.cohort filtreleri",
                   n_before_heldout_text_removal=len(train_all), removed_matching_test_or_replication_text=len(train_all)-len(train),
                   n=len(train), publishers=len({r[1] for r in train}), by_publication_year=dict(sorted(years.items())), by_id_year=dict(sorted(idy.items())),
                   class_distribution=dist, overall={s: dict(Counter(r[3+i] for r in train)) for i, s in enumerate(("publisher", "nist"))},
                   e2024_reproduction=dict(subset=len(sub), old=len(ids_old), equal=sub == ids_old, only_new=len(sub-ids_old), only_old=len(ids_old-sub)),
                   leakage=leak, flow={k: dict(v) for k, v in st.items()},
                   replication=dict(archive=rev_data.SETS["repl2026"][0], archive_time="2026-12-08T09:06:05Z", published_from=REPL[0], published_to_exclusive=REPL[1],
                                    publisher_n=len(repl), paired_n=len(repl_paired), removed_matching_train_text=len(repl_pool)-len(repl)))
    (RESULTS/"train_expanded_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf8")
    dump("train2125.jsonl.gz", train); dump("repl2026.jsonl.gz", repl)
    print(json.dumps({k: summary[k] for k in ("n", "removed_matching_test_or_replication_text", "by_publication_year", "e2024_reproduction", "leakage", "overall")}, indent=1, ensure_ascii=False))
    print("repl", summary["replication"])
