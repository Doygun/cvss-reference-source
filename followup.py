import json
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from fetch import RAW, FILES, digest
from pilot import RESULTS, classify, feed_items, write_table

REVISIONS = {
    "2026-02-10":"caa48909ae5dd005dbc491cb95d9a14207ee26cc",
    "2026-02-18":"57471e89d3e5f8f68c3c021070812268a0f034c3",
    "2026-02-26":"5546bbf64a7c6297f4fcffcf17c9ce3b38a597ed",
    "2026-03-06":"a408539a838e806ce1eb4506bc5e1ed8b14fb34e",
    "2026-03-09":"c45519df7b6ab031945ef31db1fd208a1177df8d",
    "2026-06-02":"16379bcc8b21d112542cc1946037cbe670aa4ae1",
    "2026-06-10":"9914129d5cd4c408f688b221044a79de70a1d2cd",
    "2026-06-18":"f2700ee900ed3c928ba6ed2c891cea986171423a",
    "2026-06-26":"f6ce062c0b135979ca3fa841abbb3098885deefd",
    "2026-06-29":"f9fca418549515e91ebac0845d44b2f77ad5f1bc",
}

def at_day90(task):
    day,key = task
    rev = REVISIONS[day]
    folder = RAW/"day90"/rev
    folder.mkdir(exist_ok=True,parents=True)
    path = folder/f"{key}.json"
    prefix = key[:-2]+"xx"
    url = f"https://raw.githubusercontent.com/fkie-cad/nvd-json-data-feeds/{rev}/CVE-2026/{prefix}/{key}.json"
    if not path.exists():
        for attempt in range(4):
            try:
                with urlopen(url,timeout=30) as f:
                    payload = f.read()
                if json.loads(payload)["id"] != key:
                    raise ValueError(key)
                with NamedTemporaryFile(dir=folder,delete=False) as tmp:
                    tmp.write(payload)
                Path(tmp.name).replace(path)
                break
            except HTTPError as exc:
                if exc.code == 404:
                    return day,key,"absent",None
                if attempt==3 or exc.code not in (429,500,502,503,504):
                    raise
            except (URLError,TimeoutError):
                if attempt==3:
                    raise
            time.sleep(2**attempt)
    row = json.loads(path.read_bytes())
    cutoff = date.fromisoformat(day)+timedelta(days=90)
    if date.fromisoformat(row["lastModified"][:10]) > cutoff:
        raise ValueError("İleri tarihli kayıt: "+key)
    if row["published"][:10] != day or row["vulnStatus"]=="Rejected":
        return day,key,"revised_date_or_rejected",None
    return day,key,"eligible",classify(row)[0]

def run():
    path = RAW/"CVE-2026.json.xz"
    if digest(path) != FILES[path.name][1]:
        raise ValueError("2026 arşiv özeti")
    frame = defaultdict(list)
    for row in feed_items(path):
        day = row["published"][:10]
        if day in REVISIONS:
            frame[day].append(row["id"])
    rng = random.Random(42)
    tasks = []
    for day in REVISIONS:
        ids = sorted(frame[day])
        if not ids:
            raise ValueError(day)
        tasks.extend((day,key) for key in rng.sample(ids,min(40,len(ids))))
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(at_day90,tasks))
    write_table(RESULTS/"day90_cases.csv",["published","cve","status_90","sources_90"],results)
    counts = defaultdict(Counter)
    for day,key,status,pattern in results:
        counts[day]["sampled"] += 1
        counts[day][status] += 1
        if status=="eligible":
            roles = pattern.split("+")
            for role in ("nist","publisher"):
                counts[day][role] += role in roles
            counts[day]["both"] += "nist" in roles and "publisher" in roles
    write_table(RESULTS/"day90_coverage.csv",["published","target_day","archive_commit",
                "december_frame","sampled","eligible","absent","revised_date_or_rejected","nist",
                "publisher","both"],[(day,date.fromisoformat(day)+timedelta(days=90),rev,len(frame[day]),
                *[counts[day][k] for k in ("sampled","eligible","absent","revised_date_or_rejected",
                "nist","publisher","both")]) for day,rev in REVISIONS.items()])

if __name__ == "__main__":
    run()
