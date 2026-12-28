"""RVC vignette dataset (Farrow, O'Neill & Packer 2026, PLoS ONE 21(1): e0339723).

The authors did not publish a per-vignette table of the veterinary-surgeon consensus
time frame. It is *derived* here from the open dataset: every owner response carries
`2.SCORE`, comparing the owner's time frame with the vets' consensus
("Same urgency assessment" / "More urgent" / "Less urgent"). The option that owners
chose when scored "Same urgency assessment" is therefore the vets' consensus.
`derive_vet_timeframes` only accepts a vignette if exactly one option is scored
"Same", and every "More urgent" / "Less urgent" response is on the correct side of
it; otherwise it raises.

The result is stored as `vet_timeframe_derived` — it is not a value published by the authors.

Usage: python -m eval.rvc   (needs eval/download_data.py first; writes eval/data/generated/rvc_cases.jsonl)
"""
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

DATA = Path(__file__).resolve().parent / "data"

# Survey options, most urgent first (S1 File, survey text).
TIMEFRAMES = ["within_1h", "within_12h", "within_24h", "within_7d", "within_14d", "self_care"]
_OPTION_PATTERNS = [
    ("within_1h", r"immediately\s*\(within an hour\)"),
    ("within_12h", r"within 12 hours"),
    ("within_24h", r"within 24 hours"),
    ("within_7d", r"within a week"),
    ("within_14d", r"within a fortnight"),
    ("self_care", r"^self-care"),
]

# Option B, approved 2026-12-28: red = within an hour; yellow = within 24 hours;
# green = not needed within 24 hours.
TIMEFRAME_TO_LABEL = {
    "within_1h": "red",
    "within_12h": "yellow",
    "within_24h": "yellow",
    "within_7d": "green",
    "within_14d": "green",
    "self_care": "green",
}

SAME, MORE, LESS = "Same urgency assessment", "More urgent", "Less urgent"


class DerivationError(ValueError):
    pass


def parse_timeframe(text) -> str:
    """Map a survey answer string to a TIMEFRAMES key (None for missing codes like 999)."""
    if not isinstance(text, str):
        return None
    t = text.strip().lower()
    for key, pat in _OPTION_PATTERNS:
        if re.search(pat, t):
            return key
    raise DerivationError(f"unrecognised time-frame option: {text!r}")


def derive_vet_timeframes(rows: Iterable[Tuple[str, str, str]]) -> Dict[str, dict]:
    """rows: (vignette_id, owner_timeframe_text, score_text). Missing answers are skipped.

    Returns {vignette_id: {"timeframe": key, "owners_same": n, "owners_total": N}}.
    """
    counts: Dict[str, Dict[Tuple[int, str], int]] = defaultdict(lambda: defaultdict(int))
    for vignette, answer, score in rows:
        tf = parse_timeframe(answer)
        if not vignette or tf is None or score not in (SAME, MORE, LESS):
            continue
        counts[vignette][(TIMEFRAMES.index(tf), score)] += 1

    result = {}
    for vignette, c in counts.items():
        same = {i for (i, s) in c if s == SAME}
        if len(same) != 1:
            raise DerivationError(f"{vignette}: expected exactly one option scored 'Same', got {sorted(same)}")
        k = same.pop()
        for (i, s) in c:
            if (s == MORE and not i < k) or (s == LESS and not i > k):
                raise DerivationError(f"{vignette}: '{s}' response at {TIMEFRAMES[i]} contradicts consensus {TIMEFRAMES[k]}")
        result[vignette] = {
            "timeframe": TIMEFRAMES[k],
            "owners_same": sum(n for (i, _), n in c.items() if i == k),
            "owners_total": sum(c.values()),
        }
    return result


def load_owner_responses(xlsx_path: Path) -> List[Tuple[str, str, str]]:
    import openpyxl
    ws = openpyxl.load_workbook(xlsx_path, read_only=True).worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    iv, iu, isc = header.index("VIGNETTE"), header.index("2.URGENCY"), header.index("2.SCORE")
    return [(r[iv], r[iu], r[isc]) for r in rows]


def load_vignettes(docx_path: Path) -> List[dict]:
    """S3 Table of S1 File: vignette id, condition, presentation type, signalment, text."""
    import docx
    doc = docx.Document(docx_path)
    table = next(t for t in doc.tables
                 if [c.text.strip() for c in t.rows[0].cells][:2] == ["Vignette #", "Condition"])
    out = []
    for row in table.rows[1:]:
        c = [x.text.strip() for x in row.cells]
        out.append({"vignette_id": c[0], "condition": c[1], "presentation_type": c[3],
                    "signalment": c[4], "vignette": c[5]})
    return out


def owner_text(v: dict) -> str:
    """What the triage system sees: the dog's signalment and the vignette text only.
    The condition name is a diagnosis and is never included."""
    signalment = re.sub(r"\s+", " ", v["signalment"].replace("\u201c", '"').replace("\u201d", '"')).strip()
    return f"{signalment}\n{v['vignette'].strip()}"


def build_cases(raw_dir: Path = DATA / "raw" / "rvc") -> List[dict]:
    vignettes = load_vignettes(raw_dir / "pone.0339723.s001.docx")
    derived = derive_vet_timeframes(load_owner_responses(raw_dir / "dogweb_dataset.xlsx"))
    missing = {v["vignette_id"] for v in vignettes} ^ set(derived)
    if missing:
        raise DerivationError(f"vignettes without a derived time frame (or vice versa): {sorted(missing)}")
    cases = []
    for v in sorted(vignettes, key=lambda v: (int(v["vignette_id"][:-1]), v["vignette_id"][-1])):
        d = derived[v["vignette_id"]]
        cases.append({
            "id": f"rvc-{v['vignette_id']}",
            "dataset": "rvc",
            "owner_text": owner_text(v),
            "label": TIMEFRAME_TO_LABEL[d["timeframe"]],
            "vet_timeframe_derived": d["timeframe"],
            "derivation": {"owners_same": d["owners_same"], "owners_total": d["owners_total"]},
            "condition": v["condition"],
            "presentation_type": v["presentation_type"],
        })
    return cases


def main():
    cases = build_cases()
    out = DATA / "generated" / "rvc_cases.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"wrote {len(cases)} cases to {out}")
    print("labels:", dict(Counter(c["label"] for c in cases)))
    print("vet_timeframe_derived:", dict(Counter(c["vet_timeframe_derived"] for c in cases)))


if __name__ == "__main__":
    main()
