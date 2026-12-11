import gzip, json, re, sys, tarfile
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from fetch import RAW, digest

SETS = {"train2125": ("c778af07d2fa184d31154d5a51607eb7ee939409", range(2021, 2026)),
        "repl2026": ("217a643ba6b9baa9574e9fbcb85347c1b0ce5229", range(2026, 2027))}

def path(name):
    rev, years = SETS[name]
    return RAW/f"fkie-{rev}-{years[0]}_{years[-1]}.jsonl.gz"

def download(name):
    rev, years = SETS[name]; out = path(name)
    if out.exists(): return
    want = re.compile(r"/CVE-(%s)/" % "|".join(map(str, years)))
    with NamedTemporaryFile(dir=RAW, delete=False) as t: staging = Path(t.name)
    try:
        n = 0
        url = f"https://codeload.github.com/fkie-cad/nvd-json-data-feeds/tar.gz/{rev}"
        with urlopen(url, timeout=600) as r, tarfile.open(fileobj=r, mode="r|gz") as tar, staging.open("wb") as raw, \
             gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as o:
            for it in tar:
                if not it.isfile() or not want.search(it.name): continue
                key = Path(it.name).stem
                if not re.fullmatch(r"CVE-\d{4}-\d{4,}", key): continue
                row = json.load(tar.extractfile(it)); assert row["id"] == key, key
                o.write((json.dumps(row, ensure_ascii=False, separators=(",", ":"))+"\n").encode()); n += 1
        assert n; staging.replace(out); print(name, n, digest(out), flush=True)
    finally:
        staging.unlink(missing_ok=True)

def records(name):
    with gzip.open(path(name), "rt", encoding="utf8") as f:
        for line in f: yield json.loads(line)

if __name__ == "__main__":
    download(sys.argv[1])
