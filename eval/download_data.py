"""Download third-party evaluation data into eval/data/raw/ (git-ignored).

Nothing downloaded here is committed:
  - PetQA is CC BY-NC-ND 4.0 (no redistribution of original or modified text).
  - The RVC figshare dataset record has no license field, so the xlsx stays local.

Usage: python eval/download_data.py [--force]
"""
import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parent / "data" / "raw"
USER_AGENT = "vet-triage-agent-eval/0.1"

# (local path, url, sha256 of the version these scripts were written against)
FILES = [
    ("rvc/dogweb_dataset.xlsx",
     "https://ndownloader.figshare.com/files/60375362",
     "4b246b6c9f37254eaee7c47dc415318ff706b71db5554a0fd84a31d990eba12c"),
    ("rvc/pone.0339723.s001.docx",
     "https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0339723.s001",
     "0c9376d3eaa304453c5fb78df143e881227389820412fd3084264d36648ddab6"),
    ("petqa/test_translated_en.json",
     "https://huggingface.co/datasets/humane-lab/PetQA/resolve/main/data/TEXT_ONLY/test_translated_en.json",
     "ff92e44e8c24d92ed7b7dc3f8836ee5f37e61c99e2875ddfd33f6151e6a8100c"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="re-download even if the file exists")
    args = ap.parse_args()

    mismatches = 0
    for rel, url, expected in FILES:
        dest = RAW / rel
        if dest.exists() and not args.force:
            print(f"exists   {rel}")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            print(f"download {rel}")
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as out:
                out.write(resp.read())
        actual = sha256(dest)
        if actual != expected:
            mismatches += 1
            print(f"  WARNING: checksum differs from the reviewed version ({actual[:12]}… != {expected[:12]}…); "
                  "the upstream file may have changed — re-check before using it.")
    sys.exit(1 if mismatches else 0)


if __name__ == "__main__":
    main()
