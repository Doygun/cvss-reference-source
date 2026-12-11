import csv
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from fetch import RAW
from pilot import RESULTS, write_table

REVISION = "6aa910f4f529cd83e23b5805dd15ca80f2a4f984"

def base_metrics(vector):
    parts = vector.split("/")
    if parts[0] != "CVSS:3.1":
        raise ValueError(vector)
    keys = ("AV","AC","PR","UI","S","C","I","A")
    values = {}
    for token in parts[1:]:
        key,value = token.split(":")
        if key in values:
            raise ValueError(vector)
        values[key] = value
    return tuple(values[key] for key in keys)

def audit_record(case):
    key = case["cve"]
    number = key.split("-")[-1]
    group = (number[:-3].lstrip("0") or "0") + "xxx"
    folder = RAW / "scope" / REVISION
    folder.mkdir(exist_ok=True,parents=True)
    path = folder/f"{key}.json"
    if not path.exists():
        url = f"https://raw.githubusercontent.com/CVEProject/cvelistV5/{REVISION}/cves/2024/{group}/{key}.json"
        for attempt in range(3):
            try:
                with urlopen(url,timeout=30) as resp:
                    payload = resp.read()
                data = json.loads(payload)
                if data["cveMetadata"]["cveId"] != key:
                    raise ValueError(key)
                with NamedTemporaryFile(dir=folder,delete=False) as tmp:
                    tmp.write(payload)
                Path(tmp.name).replace(path)
                break
            except HTTPError as exc:
                if exc.code == 404:
                    return (key,"missing",None,None,None,None,None,None,None)
                if attempt == 2:
                    raise
            except (URLError,TimeoutError):
                if attempt == 2:
                    raise
            time.sleep(1+attempt)
    cna = json.loads(path.read_bytes())["containers"]["cna"]
    metrics = [m for m in cna.get("metrics",[]) if "cvssV3_1" in m]
    matching = [m for m in metrics if base_metrics(m["cvssV3_1"]["vectorString"]) ==
                base_metrics(case["publisher_v31"])]
    scenarios = {s["value"].strip() for m in matching for s in m.get("scenarios",[]) if s.get("value")}
    products = {(a.get("vendor","").casefold(),a.get("product","").casefold())
                for a in cna.get("affected",[]) if a.get("product")}
    return (key,"read",len(matching)>0,len(metrics),len(products),len(cna.get("affected",[])),
            bool(scenarios),any(s.casefold() not in ("general","default") for s in scenarios),
            cna.get("providerMetadata",{}).get("orgId"))

if __name__ == "__main__":
    with (RESULTS/"paired_cases.csv").open(encoding="utf8",newline="") as f:
        cases = sorted(csv.DictReader(f),key=lambda r:r["cve"])
    sample = random.Random(42).sample(cases,120)
    with ThreadPoolExecutor(max_workers=4) as pool:
        audited = list(pool.map(audit_record,sample))
    write_table(RESULTS/"scope_sample.csv",["cve","status","cna_vector_matches","v31_entries",
                "named_vendor_products","affected_entries","scenario_supplied","specific_scenario",
                "cna_org_id"],audited)
