from collections import Counter

from history import REVISIONS, archive, records
from fetch import digest
from pilot import RESULTS, MODELS, classify, load_predictions, matches_truth, write_table
from ranking import SOURCES

def evaluate():
    pred, truth = load_predictions()
    seen = set()
    audit = Counter()
    score = Counter()
    for c in records("benchmark"):
        key = c["id"]
        if key not in truth:
            continue
        if key in seen:
            raise ValueError(key)
        seen.add(key)
        metrics = c["metrics"]
        expected = None
        for version in ("cvssMetricV31","cvssMetricV30"):
            entries = metrics.get(version,[])
            if entries:
                primaries = [e for e in entries if e.get("type") == "Primary"]
                nist = [e for e in primaries if e.get("source") == "nvd@nist.gov"]
                expected = (nist or primaries or entries)[0]["cvssData"]
                break
        audit["same_reference"] += matches_truth(truth[key],expected)
        _, refs = classify(c)
        if c["vulnStatus"] == "Rejected" or not all(refs.values()):
            continue
        audit["both_sources"] += 1
        for m in MODELS:
            for s in SOURCES:
                score[m,s] += pred[m][key] == refs[s]["baseSeverity"]
    write_table(RESULTS/"october_scores.csv",["model","reference","n","correct","accuracy"],
                [(m,s,audit["both_sources"],v,v/audit["both_sources"]) for (m,s),v in score.items()])
    write_table(RESULTS/"october_snapshot.csv",["commit","sha256","prediction_n","matched_keys",
                "matched_severity_score_components","both_sources"],[(REVISIONS["benchmark"],
                digest(archive("benchmark")),len(truth),len(seen),audit["same_reference"],audit["both_sources"])])

if __name__ == "__main__":
    evaluate()
