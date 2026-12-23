"""Evaluate frozen direct predictions against publisher, CISA-ADP and NIST classes.

Run from the repository root with python cisa_reference.py. Agreements are percentages. Gaps
(Phi minus LR), shifts (NIST gap minus initial gap) and intervals are in pp.
"""
import csv
from collections import defaultdict

import numpy as np

from fetch import RAW, RELEASE, valid_input
from pilot import (MODELS, PREDICTION_HASH, RESULTS, TIERS, classify,
                   feed_items, single_vector, source_role)
from ranking import EXTRA, load_system

CISA = "134c704f-9b21-4f2e-91b3-4a467353bcc0"
DRAWS, SEED = 10_000, 42


def cohorts():
    path = RAW / "CVE-2024.json.xz"
    if not valid_input(path):
        raise ValueError("Unexpected CVE-2024 feed")
    systems = {}
    for model in (*MODELS, *EXTRA):
        systems[model], digest = load_system(model)
        if model in PREDICTION_HASH and digest != PREDICTION_HASH[model]:
            raise ValueError(model)
    lr, phi = (systems[m] for m in MODELS)
    if any(pred.keys() != lr.keys() for pred in systems.values()):
        raise ValueError("Different test identifiers")

    paired, cisa, absent = {}, {}, {}
    seen = set()
    for cve in feed_items(path):
        key = cve["id"]
        if key not in lr or cve["vulnStatus"] == "Rejected":
            continue
        if key in seen:
            raise ValueError(key)
        seen.add(key)
        _, refs = classify(cve)
        if not refs["nist"]:
            continue
        publisher = cve["sourceIdentifier"].lower()
        metrics = cve["metrics"].get("cvssMetricV31", [])
        adp = single_vector([m["cvssData"] for m in metrics
                             if (m.get("source") or "").strip().lower() == CISA])
        if not (refs["publisher"] or adp):
            continue
        if lr[key] not in TIERS or phi[key] not in TIERS:
            raise ValueError(f"Invalid direct prediction for {key}")
        common = refs["nist"]["baseSeverity"], lr[key], phi[key]
        if refs["publisher"]:
            paired[key] = publisher, refs["publisher"]["baseSeverity"], *common
        if adp:
            cisa[key] = publisher, adp["baseSeverity"], *common
            # Conflicting publisher vectors do not constitute an absent score.
            if not any(source_role(m, publisher) == "publisher" for m in metrics):
                absent[key] = cisa[key]
    with (RESULTS / "paired_cases.csv").open(encoding="utf-8-sig") as f:
        original = list(csv.DictReader(f))
    fields = ("publisher", "publisher_tier", "nist_tier", "lr", "phi")
    if len(original) != len(paired) or paired != {
            r["cve"]: tuple(r[k] for k in fields) for r in original}:
        raise ValueError("Paired records or predictions differ from the main analysis")
    return paired, cisa, absent


def summarize(rows, reference, subset, drop=0):
    # One row per publisher with counts for both models on both references.
    groups = defaultdict(lambda: np.zeros(6, dtype=np.int64))
    for pub, a, b, lr, phi in rows.values():
        groups[pub] += (1, a == b, lr == a, phi == a, lr == b, phi == b)
    names = sorted(groups)
    blocks = np.stack([groups[p] for p in names])
    m = len(names)
    draws = np.random.default_rng(SEED).multinomial(m, np.full(m, 1/m), size=DRAWS)
    # Keep the original cluster multiplicities for omissions, as in review_contrasts.py.
    order = np.argsort(-blocks[:, 0], kind="stable")
    removed = [f"{names[i]} ({blocks[i, 0]})" for i in order[:drop]]
    keep = order[drop:]
    sample = draws[:, keep] @ blocks[keep]
    n, matches, lr_a, phi_a, lr_n, phi_n = blocks[keep].sum(axis=0)
    result = dict(release=RELEASE, first=reference, second="NIST", subset=subset,
                  omitted=" | ".join(removed), n=n, publishers=len(keep), draws=DRAWS,
                  seed=SEED, source_matches=matches, source_agreement=100*matches/n,
                  lr_first=100*lr_a/n, phi_first=100*phi_a/n,
                  lr_nist=100*lr_n/n, phi_nist=100*phi_n/n)
    ga = (sample[:, 3] - sample[:, 2]) / sample[:, 0]
    gn = (sample[:, 5] - sample[:, 4]) / sample[:, 0]
    for name, count, dist in (("gap_first", phi_a-lr_a, ga),
                              ("gap_nist", phi_n-lr_n, gn),
                              ("shift", phi_n-lr_n-phi_a+lr_a, gn-ga)):
        result[name] = 100*count/n
        result[name+"_low"], result[name+"_high"] = 100*np.quantile(dist, [.025, .975])
    return result


def main():
    paired, cisa, absent = cohorts()
    baseline = summarize(paired, "publisher", "all")
    with (RESULTS / "review/publisher_sensitivity.csv").open(encoding="utf-8-sig") as f:
        check = next(r for r in csv.DictReader(f)
                     if r["cohort"] == "paired_cases.csv" and r["top_removed"] == "0")
    values = ["gap_first", "gap_nist", "gap_first_low", "gap_first_high",
              "gap_nist_low", "gap_nist_high", "shift_low", "shift_high"]
    columns = ["p_gap", "n_gap", "p_low", "p_high", "n_low", "n_high",
               "interaction_low", "interaction_high"]
    np.testing.assert_allclose([baseline[k] for k in values],
                               [100*float(check[c]) for c in columns], atol=1e-10, rtol=0)
    if [round(baseline[k], 2) for k in ("shift", "shift_low", "shift_high")] != [6.12, 2.34, 9.50]:
        raise ValueError("Main shift did not replicate")
    output = [baseline, summarize(cisa, "CISA-ADP", "all"),
              summarize(absent, "CISA-ADP", "no_publisher_v31"),
              summarize(cisa, "CISA-ADP", "omit_two_largest", drop=2)]
    with (RESULTS / "cisa_reference.csv").open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=baseline, lineterminator="\n")
        writer.writeheader()
        for row in output:
            writer.writerow({k: f"{v:.8f}" if isinstance(v, np.floating) else v
                             for k, v in row.items()})


if __name__ == "__main__":
    main()
