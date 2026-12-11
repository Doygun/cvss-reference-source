import hashlib
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.request import urlopen
from shutil import copyfileobj

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
UP = ROOT / "data" / "upstream"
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
            finally:
                staging.unlink(missing_ok=True)
        if expected and digest(target) != expected:
            raise ValueError(f"SHA-256 uyuşmuyor: {target}")
        print(name, digest(target), flush=True)

if __name__ == "__main__":
    fetch()
