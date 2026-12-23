import csv
import gzip
import json
import lzma
import os
import re
from random import Random
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from uuid import uuid4

from fetch import valid_input, COMMIT, FILES, KEV_COMMIT, RAW, RELEASE, ROOT, UP, digest

RESULTS = Path(os.environ["F2_RESULTS"]) if os.environ.get("F2_RESULTS") else ROOT / "results"
MODELS = ("lr_direct", "phi35_lora_direct_test")
PREDICTION_HASH = {
    MODELS[0]: "08826c925bbcd4afd18db49b8b0ffca08dd6806014584318a16dd7571d64159a",
    MODELS[1]: "04bc1fe533285aff03c8b86bb0ac5d3ac4eaadc7bc48428a735af5d41fa7ee75",
}
SOURCE = "nvd@nist.gov"
TIERS = {"LOW", "MEDIUM", "HIGH", "CRITICAL", "NONE"}
COMPONENTS = {
    "attack_vector": "attackVector", "attack_complexity": "attackComplexity",
    "privileges_required": "privilegesRequired", "user_interaction": "userInteraction",
    "scope": "scope", "confidentiality": "confidentialityImpact",
    "integrity": "integrityImpact", "availability": "availabilityImpact",
}

def feed_items(path):

    with lzma.open(path, "rt", encoding="utf-8") as stream:
        header = []
        for line in stream:
            if line.strip() == '"cve_items": [':
                break
            header.append(line)
        else:
            raise ValueError(f"cve_items bulunamadı: {path}")
        expected = json.loads("".join(header) + '"cve_items": []}')["cve_count"]
        lines = []
        count = 0
        for line in stream:
            if not lines and line.startswith("  ]"):
                break
            lines.append(line)
            if line.rstrip() in ("    },", "    }"):
                yield json.loads("".join(lines).rstrip().removesuffix(","))
                count += 1
                lines.clear()
        else:
            raise ValueError("Eksik kayıt dizisi")
        if lines or count != expected or stream.read().strip() != "}":
            raise ValueError(f"Eksik veri: {count}/{expected}")

def source_role(entry, publisher):
    source = (entry.get("source") or "").strip().lower()
    if source == SOURCE:
        return "nist"
    if source and source == publisher.strip().lower():
        return "publisher"
    return "other"

def single_vector(entries):

    vectors = {v["vectorString"] for v in entries}
    return entries[0] if len(vectors) == 1 else None

def classify(cve):
    by_role = defaultdict(list)
    for entry in cve["metrics"].get("cvssMetricV31", []):
        data = entry["cvssData"]
        if (data["version"] != "3.1" or not data["vectorString"].startswith("CVSS:3.1/")
                or data["baseSeverity"] not in TIERS or not 0 <= data["baseScore"] <= 10):
            raise ValueError(f"Geçersiz CVSS 3.1: {cve['id']}")
        by_role[source_role(entry, cve["sourceIdentifier"])].append(data)
    pattern = "+".join(role for role in ("nist", "publisher", "other") if by_role[role])
    return pattern or "none", {r: single_vector(by_role[r]) for r in ("nist", "publisher")}

def kev_before_publication(added, published):

    return added is not None and added < published

def matches_truth(truth, reference):
    severity, score, components = truth
    return bool(reference and severity == reference["baseSeverity"] and score == reference["baseScore"]
                and all(components[key] == reference[field] for key, field in COMPONENTS.items()))

def load_predictions():
    predictions = {}
    truth = {}
    for model in MODELS:
        values = {}
        with gzip.open(UP / "results" / f"preds_{model}.jsonl.gz", "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                key = row["cve_id"]
                if key in values or not re.fullmatch(r"CVE-2024-\d{4,}", key):
                    raise ValueError(f"Geçersiz test anahtarı: {key}")
                label = (row["true_severity"], row["true_cvss_score"], row["true_components"])
                if truth.setdefault(key, label) != label:
                    raise ValueError(f"Modellerin referansı farklı: {key}")
                values[key] = row.get("pred_severity") if row["parsed"] else None
        predictions[model] = values
    if any(v.keys() != truth.keys() for v in predictions.values()):
        raise ValueError("Eşlenik model örneklemleri farklı")
    return predictions, truth

def wilson(correct, n):
    p, z = correct / n, 1.959964
    center = p + z*z/(2*n)
    radius = z * ((p*(1-p) + z*z/(4*n))/n)**0.5
    scale = 1 + z*z/n
    return max(0, (center-radius)/scale), min(1, (center+radius)/scale)

def write_table(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(header)
        writer.writerows(rows)

def standardized_rows(cells, models=MODELS):

    for model in models:
        for minimum in (1, 5, 20, 50):
            valid = [sides for (m, _), sides in cells.items() if m == model
                     and all(sides[flag]["n"] >= minimum for flag in (True, False))]
            size = sum(s[True]["n"] + s[False]["n"] for s in valid)
            if size:
                weights = [s[True]["n"] + s[False]["n"] for s in valid]
                rates = [sum(w * s[flag]["correct"]/s[flag]["n"] for w,s in zip(weights,valid))/size
                         for flag in (True, False)]

                contributions = [w * (s[True]["correct"]/s[True]["n"] - s[False]["correct"]/s[False]["n"])
                                 for w,s in zip(weights,valid)]
                rng = Random(42)
                diffs = []
                draws = int(os.environ.get("F2_DRAWS", 2000))
                for _ in range(draws):
                    draw = rng.choices(range(len(valid)), k=len(valid))
                    diffs.append(sum(contributions[i] for i in draw)/sum(weights[i] for i in draw))
                diffs.sort()
                yield model, minimum, len(valid), size, *rates, rates[0]-rates[1], diffs[int(.025*draws)-1], diffs[int(.975*draws)-1]

def analyze(out):
    hashes = {name: digest(RAW / name) for name in FILES}
    if any(not valid_input(RAW / name, hashes[name]) for name in FILES):
        raise ValueError("Girdi özeti farklı. fetch.py kayıtlarını kontrol edin.")
    kev = {r["cveID"]: date.fromisoformat(r["dateAdded"])
           for r in json.loads((RAW / "kev.json").read_text(encoding="utf-8"))["vulnerabilities"]}
    pred_hash = {m:digest(UP/"results"/f"preds_{m}.jsonl.gz") for m in MODELS}
    if pred_hash != PREDICTION_HASH:
        raise ValueError("Tahmin dosyası özeti farklı")
    predictions, truth = load_predictions()
    coverage, scores, agreement = Counter(), defaultdict(Counter), Counter()
    cells = defaultdict(lambda: defaultdict(Counter))
    for model, values in predictions.items():
        scores[model, "upstream_all"] = Counter(n=len(truth),
            correct=sum(value == truth[key][0] for key, value in values.items()),
            unusable_prediction=sum(value not in TIERS for value in values.values()))
    seen = set()
    matched = set()
    for year in (2024, 2026):
        for cve in feed_items(RAW / f"CVE-{year}.json.xz"):
            key = cve["id"]
            if key in seen:
                raise ValueError(f"Tekrarlanan CVE: {key}")
            seen.add(key)
            published = date.fromisoformat(cve["published"][:10])
            pattern, refs = classify(cve)
            status = "rejected" if cve["vulnStatus"] == "Rejected" else "included"
            coverage[year, published.strftime("%Y-%m"), status, pattern] += 1
            if key not in truth:
                continue
            matched.add(key)
            agreement[pattern, matches_truth(truth[key], refs["nist"]),
                      matches_truth(truth[key], refs["publisher"])] += 1
            if status == "rejected":
                continue
            has_nist = "nist" in pattern.split("+")
            groups = []
            if refs["publisher"]:
                tier = refs["publisher"]["baseSeverity"]
                groups.extend([("publisher_all", tier),
                               ("publisher_with_nist" if has_nist else "publisher_without_nist", tier)])
                if refs["nist"]:
                    groups.append(("both_sources_nist_reference", refs["nist"]["baseSeverity"]))
                    groups.append(("both_sources_publisher_reference", tier))
            if refs["nist"]:
                groups.append(("nist_all", refs["nist"]["baseSeverity"]))
                if kev_before_publication(kev.get(key), published):
                    groups.append(("nist_kev_before_publication", refs["nist"]["baseSeverity"]))
            for model, values in predictions.items():
                prediction = values[key]
                if refs["publisher"]:
                    cell = cells[model, cve["sourceIdentifier"].lower()][has_nist]
                    cell["n"] += 1
                    cell["correct"] += prediction == refs["publisher"]["baseSeverity"]
                for group, tier in groups:
                    result = scores[model, group]
                    result["n"] += 1
                    result["correct"] += prediction == tier
                    result["unusable_prediction"] += prediction not in TIERS
    if not matched:
        raise ValueError("Tahminlerle arşiv arasında eşleşme yok")
    write_table(out/"coverage.csv", ["id_year","published_month","status","v31_sources","n"],
                [(*key,n) for key,n in sorted(coverage.items())])
    write_table(out/"reference_agreement.csv", ["v31_sources","matches_nist_vector","matches_publisher_vector","n"],
                [(*key,n) for key,n in sorted(agreement.items())])
    rows = []
    for (model, group), counts in sorted(scores.items()):
        n, correct = counts["n"], counts["correct"]
        rows.append((model, group, n, correct, counts["unusable_prediction"],
                     correct/n, *wilson(correct,n)))
    write_table(out/"accuracy.csv", ["model","group","n","correct","unusable_prediction","accuracy",
                                     "wilson_low","wilson_high"], rows)
    write_table(out/"publisher_cells.csv", ["model","source_identifier","has_nist","n","correct"],
                [(m,p,flag,c["n"],c["correct"]) for (m,p),s in sorted(cells.items())
                 for flag,c in sorted(s.items())])
    adjusted = list(standardized_rows(cells))
    write_table(out/"standardized.csv", ["model","min_per_arm","publishers","n","with_nist",
                "without_nist","difference","cluster_boot_low","cluster_boot_high"], adjusted)
    manifest = dict(release=RELEASE, kev_commit=KEV_COMMIT, prediction_commit=COMMIT,
                    sha256=hashes, prediction_sha256=pred_hash,
                    prediction_count=len(truth), matched=len(matched), unmatched=sorted(truth.keys()-matched))
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    for row in rows:
        print(row[0], row[1], row[2], f"{row[5]:.2%}")
    print("Eslestirme:", len(matched), "/", len(truth))
    for row in adjusted:
        if row[1] == 20:
            print("Yayinci standardizasyonu:", row)

if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    staging = RESULTS / (".run-" + uuid4().hex)
    staging.mkdir()
    try:
        analyze(staging)
        for path in staging.iterdir():
            path.replace(RESULTS/path.name)
    finally:
        for path in staging.iterdir():
            path.unlink()
        staging.rmdir()
