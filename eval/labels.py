"""Append-only label store for human annotation.

Each save appends one JSON line; the latest line per item id wins. Nothing is ever
rewritten in place, so an interrupted session cannot corrupt earlier work.
Label files hold only ids, labels, flags and notes — never PetQA text.
"""
import json
import os
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

LABELS_DIR = Path(__file__).resolve().parent / "data" / "labels"
PETQA_LABELS = LABELS_DIR / "petqa_labels.jsonl"
SYNTHETIC_REVIEWS = LABELS_DIR / "synthetic_reviews.jsonl"

LABELS = ("red", "yellow", "green")
NEEDS_VET = "needs_vet"  # enough information, but the guide cannot place it; excluded from main metrics
PETQA_CHOICES = LABELS + (NEEDS_VET, "discard")
SYNTHETIC_CHOICES = LABELS + (NEEDS_VET, "reject")
NO_BASIS = ("discard", NEEDS_VET)  # labels that take no label_basis
LABEL_BASES = ("vet_answer", "guide")
FLAGS = ("borderline", "insufficient_info", "mt_puppy")


class LabelError(ValueError):
    pass


def validate(record: dict, kind: str) -> None:
    label = record.get("label")
    flags = record.get("flags") or []
    if any(f not in FLAGS for f in flags):
        raise LabelError(f"unknown flag in {flags}")
    if kind == "petqa":
        if label not in PETQA_CHOICES:
            raise LabelError(f"label must be one of {PETQA_CHOICES}")
        if label in NO_BASIS:
            if record.get("label_basis") is not None:
                raise LabelError(f"{label} takes no label basis")
        elif record.get("label_basis") not in LABEL_BASES:
            raise LabelError("choose a label basis (vet_answer or guide)")
    elif kind == "synthetic":
        if label not in SYNTHETIC_CHOICES:
            raise LabelError(f"label must be one of {SYNTHETIC_CHOICES}")
        if "mt_puppy" in flags:
            raise LabelError("mt_puppy applies to PetQA only")
    else:
        raise LabelError(f"unknown kind {kind}")


def append(path: Path, record: dict, kind: str) -> dict:
    validate(record, kind)
    rec = dict(record)
    rec["flags"] = sorted(set(rec.get("flags") or []))
    rec["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return rec


def load_latest(path: Path, key: str) -> Dict[str, dict]:
    latest: Dict[str, dict] = {}
    if not path.exists():
        return latest
    with open(path) as f:
        for line in f:
            if line.strip():
                rec = json.loads(line)
                latest[str(rec[key])] = rec
    return latest


def first_unlabeled(ids: List[str], done: Iterable[str]) -> int:
    done = set(done)
    for i, item_id in enumerate(ids):
        if item_id not in done:
            return i
    return len(ids) - 1 if ids else 0


def same_as_saved(saved: Optional[dict], label, basis, flags, note) -> bool:
    if not saved:
        return False
    return (saved.get("label") == label and saved.get("label_basis") == basis
            and sorted(saved.get("flags") or []) == sorted(flags or [])
            and (saved.get("note") or "") == (note or ""))
