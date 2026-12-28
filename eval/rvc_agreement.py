"""Agreement between LABELING_GUIDE.md (applied by hand) and the RVC vets' derived time frames.

Guide labels in eval/data/rvc_guide_labels.jsonl were assigned after the guide was frozen
(commit 8d82f63), but NOT blind: the annotator had already seen the vets' derived time frames.
Reported for transparency only; RVC never feeds back into the guide or prompts.

Usage: python -m eval.rvc_agreement   (needs eval/data/generated/rvc_cases.jsonl)
"""
import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
ORDER = {"red": 0, "yellow": 1, "green": 2}


def main():
    vet = {c["id"]: c for c in map(json.loads, open(DATA / "generated" / "rvc_cases.jsonl"))}
    guide = {g["id"]: g for g in map(json.loads, open(DATA / "rvc_guide_labels.jsonl"))}
    assert set(vet) == set(guide), "id mismatch"
    agree = [i for i in vet if vet[i]["label"] == guide[i]["guide_label"]]
    print(f"agreement: {len(agree)}/{len(vet)} = {len(agree) / len(vet):.0%}")
    flagged = [i for i in vet if not guide[i]["flags"]]
    print(f"agreement excluding borderline/insufficient_info: "
          f"{sum(1 for i in flagged if i in agree)}/{len(flagged)}")
    print("confusion (vet -> guide):", dict(Counter((vet[i]["label"], guide[i]["guide_label"]) for i in vet)))
    print("\ndisagreements:")
    for i in sorted(set(vet) - set(agree), key=lambda s: (int(s[4:-1]), s[-1])):
        v, g = vet[i], guide[i]
        direction = "guide MORE urgent" if ORDER[g["guide_label"]] < ORDER[v["label"]] else "guide LESS urgent"
        print(f"  {i:8s} vet={v['label']:6s}({v['vet_timeframe_derived']:10s}) guide={g['guide_label']:6s} "
              f"{direction:17s} {g['rule']} {g['flags'] or ''}")


if __name__ == "__main__":
    main()
