import argparse
import gzip
import hashlib
import json
import re
import tarfile
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from fetch import RAW, digest

REVISIONS = {"training": "c778af07d2fa184d31154d5a51607eb7ee939409",
             "benchmark": "d95de71625e7cb658803ee4d583edd5553259240"}
CONTENT_SHA = {"training":"9228f8173ad11fb8679c178714b46c8d0c3da9cedde2047bb7ad9a21955defad",
               "benchmark":"31309bb2b13a7ac24769c198371739ebee39d54de1f30b2f6b362fe6a4c8e12c"}

def archive(name):
    return RAW / f"fkie-{REVISIONS[name]}-2024.jsonl.gz"

def download(name):
    rev = REVISIONS[name]
    RAW.mkdir(parents=True, exist_ok=True)
    path = archive(name)
    if path.exists():
        return
    url = f"https://codeload.github.com/fkie-cad/nvd-json-data-feeds/tar.gz/{rev}"
    with NamedTemporaryFile(dir=RAW, delete=False) as temp:
        staging = Path(temp.name)
    try:
        count = 0
        with urlopen(url, timeout=240) as response, tarfile.open(fileobj=response,mode="r|gz") as tar, staging.open("wb") as raw:
            with gzip.GzipFile(filename="",mode="wb",fileobj=raw,mtime=0) as output:
                for item in tar:
                    if not item.isfile() or "/CVE-2024/" not in item.name:
                        continue
                    key = Path(item.name).stem
                    if not re.fullmatch(r"CVE-2024-\d{4,}",key):
                        continue
                    row = json.load(tar.extractfile(item))
                    if row["id"] != key:
                        raise ValueError(key)
                    output.write((json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n").encode())
                    count += 1
        if not count:
            raise ValueError("Boş arşiv")
        staging.replace(path)
        print(name,count,digest(path),flush=True)
    finally:
        staging.unlink(missing_ok=True)

def records(name):
    with gzip.open(archive(name),"rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest() != CONTENT_SHA[name]:
            raise ValueError(f"Tarihsel kesit özeti farklı: {name}")
    with gzip.open(archive(name), "rt", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name",choices=list(REVISIONS))
    download(parser.parse_args().name)
