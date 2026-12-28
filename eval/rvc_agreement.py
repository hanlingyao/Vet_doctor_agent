"""Agreement between LABELING_GUIDE.md (applied by hand) and the RVC vets' derived time frames.

Two label files, both NOT blind (the annotator had seen the vets' derived time frames):
  - rvc_guide_labels_v2.jsonl: guide v2.0 (commit 8d82f63).
  - rvc_guide_labels_v3.jsonl: guide v3.0, which was revised AFTER seeing the v2.0-vs-RVC
    disagreements. Its agreement is therefore not an independent validation.
  - rvc_guide_labels_v3.1.jsonl: guide v3.1 (frozen). Same labels as v3.0; only flags change
    (§3.3 "otherwise well" default). v3.1 was not revised against RVC.
Reported for transparency only. RVC labels never change, and RVC never feeds prompts.

Usage: python -m eval.rvc_agreement [v2|v3|v3.1]   (needs eval/data/generated/rvc_cases.jsonl)
"""
import json
import sys
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ORDER = {"red": 0, "yellow": 1, "green": 2}


def load(version):
    vet = {c["id"]: c for c in map(json.loads, open(DATA / "generated" / "rvc_cases.jsonl"))}
    guide = {g["id"]: g for g in map(json.loads, open(DATA / f"rvc_guide_labels_{version}.jsonl"))}
    assert set(vet) == set(guide), "id mismatch"
    return vet, guide


def report(version):
    vet, guide = load(version)
    n = len(vet)
    agree = [i for i in vet if vet[i]["label"] == guide[i]["guide_label"]]
    needs_vet = [i for i in vet if guide[i]["guide_label"] == "needs_vet"]
    placed = [i for i in vet if i not in needs_vet]
    unflagged = [i for i in placed if not guide[i]["flags"]]
    print(f"== guide {version} ==")
    print(f"agreement, all cases (needs_vet counted as disagreement): {len(agree)}/{n} = {len(agree) / n:.0%}")
    print(f"agreement, excluding needs_vet: {len(agree)}/{len(placed)}")
    print(f"agreement, excluding needs_vet/borderline/insufficient_info: "
          f"{sum(1 for i in unflagged if i in agree)}/{len(unflagged)}")
    red = [i for i in vet if vet[i]["label"] == "red"]
    print(f"vet-red cases labeled red by guide: {sum(guide[i]['guide_label'] == 'red' for i in red)}/{len(red)}")
    print("confusion (vet -> guide):",
          dict(sorted(Counter((vet[i]["label"], guide[i]["guide_label"]) for i in vet).items())))
    print("disagreements:")
    for i in sorted(set(vet) - set(agree), key=lambda s: (int(s[4:-1]), s[-1])):
        v, g = vet[i], guide[i]
        if g["guide_label"] == "needs_vet":
            direction = "needs_vet"
        elif ORDER[g["guide_label"]] < ORDER[v["label"]]:
            direction = "guide MORE urgent"
        else:
            direction = "guide LESS urgent"
        print(f"  {i:8s} vet={v['label']:6s}({v['vet_timeframe_derived']:10s}) guide={g['guide_label']:9s} "
              f"{direction:17s} {g['rule']} {g['flags'] or ''}")
    print()


def main(argv=None):
    versions = (argv if argv is not None else sys.argv[1:]) or ["v2", "v3", "v3.1"]
    for v in versions:
        report(v)


if __name__ == "__main__":
    main()
