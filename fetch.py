import hashlib
import json
import lzma
import re
import tarfile
from urllib.error import HTTPError
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.request import urlopen
from shutil import copyfileobj

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CVSS_DATA_DIR", ROOT / "data"))
RAW = DATA / "raw"
UP = DATA / "upstream"
COMMIT = "6b3322205585137d273ee2bf9c5a8b3460da982f"
RELEASE = "v2026.12.02-010015"
KEV_COMMIT = "cba9bd5ebbcdf6e914d9398f08009795aca87dec"
BASE = f"https://github.com/fkie-cad/nvd-json-data-feeds/releases/download/{RELEASE}"
FILES = {
    "CVE-2024.json.xz": (f"{BASE}/CVE-2024.json.xz", "1b4ddebe614c1bb7f29d7501a31f4e458371bf05d61fea0f4dd9d3a36f44bae7"),
    "CVE-2026.json.xz": (f"{BASE}/CVE-2026.json.xz", "6084f8234a931de6914c8f80c061da68eabacb489ab710a8121a5c76bdc4912b"),
    "kev.json": (f"https://raw.githubusercontent.com/cisagov/kev-data/{KEV_COMMIT}/known_exploited_vulnerabilities.json", "c376a07bbfb5b1b9e59210b4836b47fa7bd3008671f74b925a62e5821538f69f"),
}

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

# The release and the tagged files store the same records in different layouts.
TAG_URL = f"https://codeload.github.com/fkie-cad/nvd-json-data-feeds/tar.gz/{RELEASE}"
FEEDS = {
    "CVE-2024.json.xz": (39384, "1b8747c9ddf003ff8ff5e12122e0568f53442b0e093fec8fa824a0395eb05444"),
    "CVE-2026.json.xz": (101299, "7056d6964cf534169d45e5c86b7214104cf9b4dcd6e3820eb8a0b141ebc828d9"),
}


def rebuild_feed(name, records, target):
    """Recreate the FKIE release JSON from its tagged, individual JSON files."""
    count, expected = FEEDS[name]
    if len(records) != count:
        raise ValueError(f"{name}: expected {count} records, found {len(records)}")
    metadata = dict(timestamp="2026-12-02T01:00:15+00:00", cve_count=count,
                    feed_name=name.split('.')[0], source="fkie-cad/nvd-json-data-feeds")
    header = json.dumps(metadata, indent=2)[:-2] + ',\n  "cve_items": [\n'
    sha = hashlib.sha256()
    with lzma.open(target, "wb", preset=6) as f:
        def emit(data):
            sha.update(data)
            f.write(data)
        emit(header.encode())
        for i, key in enumerate(sorted(records)):
            if i:
                emit(b",\n")
            emit(b"    " + records[key].rstrip().replace(b"\n", b"\n    "))
        emit(b"\n  ]\n}")
    if sha.hexdigest() != expected:
        raise ValueError(f"Uncompressed feed digest mismatch for {name}: {sha.hexdigest()}")


def download_tag(names):
    """Scan the tag once, never extracting paths or replacing cached feeds."""
    pending = {name.split('.')[0]: name for name in names}
    records = {feed: {} for feed in pending}
    with urlopen(TAG_URL, timeout=600) as response, tarfile.open(fileobj=response, mode="r|gz") as tar:
        for member in tar:
            if not member.isfile():
                continue
            parts = member.name.split("/")
            if len(parts) != 4 or parts[1] not in pending:
                continue
            key = Path(parts[-1]).stem
            if not re.fullmatch(parts[1] + r"-\d{4,}\.json", parts[-1]):
                continue
            group = records[parts[1]]
            if key in group:
                raise ValueError(f"Duplicate record {key}")
            group[key] = tar.extractfile(member).read()
            name = pending[parts[1]]
            if len(group) == FEEDS[name][0]:
                with tempfile.TemporaryDirectory(dir=RAW) as scratch:
                    temp = Path(scratch) / name
                    rebuild_feed(name, group, temp)
                    if not (RAW/name).exists():
                        temp.rename(RAW/name)
                group.clear()
                del pending[parts[1]]
                if not pending:
                    return
    raise ValueError(f"Missing or incomplete feeds in {RELEASE}: {pending}")


def valid_input(path, actual=None):
    """Prefer the release SHA-256. A repacked XZ must match every uncompressed byte."""
    if (actual or digest(path)) == FILES[path.name][1]:
        return True
    if path.name not in FEEDS:
        return False
    with lzma.open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == FEEDS[path.name][1]


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    if not UP.exists():
        with tempfile.TemporaryDirectory(dir=UP.parent) as scratch:
            clone = Path(scratch) / "repo"
            subprocess.run(["git", "init", str(clone)], check=True)
            subprocess.run(["git", "-C", str(clone), "fetch", "--depth=1",
                            "https://github.com/jessiedong01/cvss-cwe-prediction.git", COMMIT], check=True)
            subprocess.run(["git", "-C", str(clone), "checkout", "--detach", COMMIT], check=True)
            clone.rename(UP)
    head = subprocess.check_output(["git", "-C", str(UP), "rev-parse", "HEAD"], text=True).strip()
    if head != COMMIT:
        raise ValueError(f"Beklenmeyen tahmin deposu sürümü: {head}")
    missing = []
    for name, (url, expected) in FILES.items():
        target = RAW / name
        if not target.exists():
            with tempfile.NamedTemporaryFile(dir=RAW, delete=False) as tmp:
                staging = Path(tmp.name)
            try:
                with urlopen(url, timeout=120) as response, staging.open("wb") as out:
                    copyfileobj(response, out)
                if expected and digest(staging) != expected:
                    raise ValueError(f"SHA-256 uyuşmuyor: {name}")
                os.replace(staging, target)
            except HTTPError as exc:
                if exc.code != 404 or name not in FEEDS:
                    raise
                missing.append(name)
                print(f"{name}: HTTP 404, using tag {RELEASE}", flush=True)
            finally:
                staging.unlink(missing_ok=True)
    if missing:
        download_tag(missing)
    for name in FILES:
        target = RAW / name
        if not valid_input(target):
            raise ValueError(f"SHA-256 uyuşmuyor: {target}")
        print(name, digest(target), flush=True)

if __name__ == "__main__":
    fetch()
