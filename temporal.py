import gzip
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from fetch import FILES, RAW, digest
from history import archive, records, REVISIONS
from pilot import RESULTS, classify, feed_items, standardized_rows, write_table
from ranking import HIGH, SOURCES, cluster_summary, paired_counts

CUTOFF = "2026-01-01"
TEST_END = "2026-10-01"

def normalize(text):
    return " ".join(text.casefold().split())

def estimate_from_selected(selection, models):

    for model in models:
        for minimum in (1,5,20,50):
            support = [s for (name,_),s in selection.items() if name == model and
                       all(s[f]["n"] >= minimum for f in (True,False))]
            if not support:
                continue
            selected = sum((s[True] for s in support),Counter())
            other = sum((s[False] for s in support),Counter())
            total = selected+other
            target = total["correct"]/total["n"]
            naive = selected["correct"]/selected["n"]
            weighted = sum((s[True]["n"]+s[False]["n"])*s[True]["correct"]/s[True]["n"]
                           for s in support)/total["n"]
            yield model,minimum,len(support),total["n"],selected["n"],target,naive,weighted,naive-target,weighted-target

def cohort(year, stats):
    path = RAW/f"CVE-{year}.json.xz"
    if year == 2026 and digest(path) != FILES[path.name][1]:
        raise ValueError(f"Kesit özeti: {path}")
    stream = records("training") if year == 2024 else feed_items(path)
    for c in stream:
        stats["raw"] += 1
        if c["vulnStatus"] == "Rejected":
            continue
        date = c["published"][:10]
        if year == 2024:
            if not date.startswith("2024-") or c["lastModified"][:10] >= CUTOFF:
                continue
        elif not CUTOFF <= date < TEST_END:
            continue
        stats["eligible_dates_status"] += 1
        pattern, refs = classify(c)
        if not refs["publisher"] or (year == 2024 and not refs["nist"]):
            continue
        stats["publisher_reference"] += 1
        if refs["nist"]:
            stats["both_sources"] += 1
        elif "nist" in pattern.split("+"):
            stats["ambiguous_nist_excluded"] += 1
            continue
        text = next((d["value"] for d in c["descriptions"] if d["lang"] == "en"), "")

        if len(text.strip()) < 20 or re.search(r"\bCVSS\b", text, flags=re.I):
            continue
        stats["eligible_text"] += 1
        yield (c["id"], c["sourceIdentifier"].lower(), text, refs["publisher"]["baseSeverity"],
               refs["nist"]["baseSeverity"] if refs["nist"] else None, date, c["lastModified"][:10])

def evaluate(out):
    flow = {str(year): Counter() for year in (2024,2026)}
    if os.environ.get("F2_TRAIN"):
        with gzip.open(os.environ["F2_TRAIN"],"rt",encoding="utf8") as f:
            train = [(r["cve"],r["publisher"],r["text"],r["p"],r["n"],r["published"],None) for r in map(json.loads,f)]
        flow["2024"]["external_train_file"] = len(train)
    else:
        train = list(cohort(2024,flow["2024"]))
    known = {normalize(r[2]) for r in train}
    publisher_test = [r for r in cohort(2026,flow["2026"]) if normalize(r[2]) not in known]
    paired_mask = np.array([r[4] is not None for r in publisher_test],dtype=bool)
    test = [r for r in publisher_test if r[4] is not None]
    flow["2026"]["publisher_after_train_text_exclusion"] = len(publisher_test)
    flow["2026"]["paired_after_train_text_exclusion"] = len(test)
    if not train or not test:
        raise ValueError("Yetersiz dönem örneklemi")
    vec = TfidfVectorizer(ngram_range=(1,2), min_df=2, max_features=50000, sublinear_tf=True)
    x = vec.fit_transform([r[2] for r in train])
    x_publisher = vec.transform([r[2] for r in publisher_test])
    xt = x_publisher[paired_mask]
    preds = []
    selection = defaultdict(lambda: defaultdict(Counter))
    for i in (3,4):
        with threadpool_limits(limits=1):
            model = LogisticRegression(C=1, max_iter=1000, random_state=42)
            model.fit(x, [r[i] for r in train])
            all_values = model.predict(x_publisher)
            preds.append(all_values[paired_mask])
        train_ref = SOURCES[i-3]
        for row,val in zip(publisher_test,all_values):
            cell = selection[train_ref,row[1]][row[4] is not None]
            cell["n"] += 1
            cell["correct"] += val == row[3]
    write_table(out/"temporal_publisher_cells.csv",["train_reference","publisher","has_nist","n","correct"],
                [(m,p,flag,v["n"],v["correct"]) for (m,p),sides in sorted(selection.items())
                 for flag,v in sorted(sides.items())])
    write_table(out/"temporal_standardized.csv",["train_reference","min_per_arm","publishers","n",
                "with_nist","without_nist","difference","cluster_low","cluster_high"],
                standardized_rows(selection,models=SOURCES))
    write_table(out/"temporal_reweighting.csv",["train_reference","min_per_arm","publishers","target_n",
                "selected_n","observed_target_accuracy","selected_accuracy","weighted_accuracy",
                "naive_minus_target","weighted_minus_target"],estimate_from_selected(selection,SOURCES))
    raw = []
    for m in SOURCES:
        for flag in (False,True):
            total = sum((sides[flag] for (name,_),sides in selection.items() if name==m),Counter())
            raw.append((m,flag,total["n"],total["correct"],total["correct"]/total["n"]))
    write_table(out/"temporal_selection.csv",["train_reference","has_nist","n","correct","accuracy"],raw)
    cells = defaultdict(lambda: np.zeros((2,6),dtype=int))
    rows = []
    for row,a,b in zip(test,*preds):
        key,pub,_,p,n,date,updated = row
        cells[pub] += paired_counts(a,b,(p,n))
        rows.append((key,pub,date,updated,p,n,a,b))
    write_table(out/"temporal_cases.csv", ["cve","publisher","published","last_modified",
                "publisher_tier","nist_tier","trained_publisher","trained_nist"], rows)
    cluster_summary(cells,out,"temporal")
    summary = []
    for i,train_ref in enumerate(SOURCES):
        for j,test_ref in enumerate(SOURCES):
            labels = np.array([r[3+j] for r in test])
            high = np.isin(labels,list(HIGH))
            flagged = np.isin(preds[i],list(HIGH))
            summary.append((train_ref,test_ref,len(test),np.mean(preds[i]==labels),high.sum(),
                            np.mean(~flagged[high]),np.mean(flagged[~high])))
    write_table(out/"temporal_scores.csv",["train_reference","test_reference","n","accuracy",
                "n_high","high_miss_rate","false_high_rate"],summary)
    checks = []
    for i,train_ref in enumerate(SOURCES):
        labels_train = [r[3+i] for r in train]
        most_common = Counter(labels_train).most_common(1)[0][0]
        with threadpool_limits(limits=1):
            balanced = LogisticRegression(C=1,max_iter=1000,random_state=42,class_weight="balanced")
            balanced.fit(x,labels_train)
            balanced_pred = balanced.predict(xt)
        for variant,values in (("standard",preds[i]),("balanced",balanced_pred),
                               ("majority",np.full(len(test),most_common))):
            for j,test_ref in enumerate(SOURCES):
                labels_test = np.array([r[3+j] for r in test])
                recall = [np.mean(values[labels_test==tier]==tier) for tier in np.unique(labels_test)]
                checks.append((variant,train_ref,test_ref,len(test),np.mean(values==labels_test),
                               np.mean(recall),most_common))
    write_table(out/"temporal_controls.csv",["method","train_reference","test_reference","n","accuracy",
                "macro_recall","train_majority_class"],checks)
    info = dict(training_cutoff=CUTOFF,test_end_exclusive=TEST_END,flow=flow,train_n=len(train),
                train_publishers=len({r[1] for r in train}),test_publishers=len(cells),
                training_commit=REVISIONS["training"],training_sha256=digest(archive("training")),
                test_sha256=FILES["CVE-2026.json.xz"][1],numpy=np.__version__,sklearn=sklearn.__version__,seed=42)
    (out/"temporal_manifest.json").write_text(json.dumps(info,indent=2),encoding="utf8")

if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=RESULTS) as staging:
        evaluate(Path(staging))
        for file in Path(staging).iterdir():
            file.replace(RESULTS/file.name)
