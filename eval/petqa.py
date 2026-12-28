"""PetQA (Kim et al., EMNLP 2026; CC BY-NC-ND 4.0) — candidate screening and loading.

No PetQA text is ever written to a tracked file. Tracked files hold only q_ids,
our own labels, and screening metadata:
  eval/data/petqa_candidates.jsonl  q_id + pool, in shuffled order (read by the annotation tool)
  eval/data/petqa_screening.jsonl   q_id + suspected tier + matched terms (NOT shown in the tool)

Screening is a keyword heuristic used only to choose which questions to annotate.
It is not a label.

Usage: python -m eval.petqa   (needs eval/download_data.py first)
"""
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List

DATA = Path(__file__).resolve().parent / "data"
RAW_EN = DATA / "raw" / "petqa" / "test_translated_en.json"
CANDIDATES = DATA / "petqa_candidates.jsonl"
SCREENING = DATA / "petqa_screening.jsonl"
PILOT = DATA / "petqa_pilot.jsonl"  # random trial-labeling subset, shown first in the tool
PILOT_SIZE = 20
PILOT_SEED = 20261229

SEED = 20261228
TYPE_DIAGNOSIS, TYPE_TREATMENT, TYPE_BASIC, TYPE_OTHER = "진단", "치료", "기초 수의학", "기타"
TARGET = {"suspected_red": 65, "suspected_green": 45, "other": 40}  # ~150 total

SUSPECTED_RED = {
    "toxin": r"\b(chocolate|grapes?|raisins?|xylitol|rat poison|poison(ed|ing)?|onions?|antifreeze|insecticide|pesticide|ibuprofen|acetaminophen|tylenol)\b",
    "swallowed_object": r"\b(swallow(ed)?|ate|eaten|ingest(ed)?)\b[^.?!]{0,40}\b(bones?|sock|toy|plastic|string|battery|stick|corn ?cob|skewer|needle|pills?|tablets?|medicine|cigarettes?|wipes?|bag|packaging|wrapper)\b",
    "seizure": r"\b(seizures?|convuls\w*|fits?\b|epilep\w*)",
    "collapse": r"\b(collaps\w*|faint\w*|unconscious|unresponsive|passed out|can'?t (stand|get up)|cannot (stand|get up))",
    "bleeding": r"\b(bleed\w*|blood\w*|bloody)\b",
    "breathing": r"\b(difficulty breathing|trouble breathing|labou?red|gasping|choking|struggling to breathe|can'?t breathe|blue (tongue|gums))",
    "urinary": r"\b(can'?t|cannot|unable to|not) (urinate|pee)\b|\bstraining\b",
    "trauma": r"\b(hit by a car|car accident|fell (from|off)|fall from|run over|bitten by)\b",
    "bloat": r"\b(bloat\w*|swollen (belly|abdomen|stomach)|distended)\b",
    "heat": r"\b(heat ?stroke|overheat\w*)\b",
    "vomit_repeat": r"\b(vomit\w*|throw\w* up)\b[^.?!]{0,60}\b(\d+|several|many|repeated\w*|keeps?|continuous\w*) (times|times a day)\b",
    "eye_acute": r"\b(eyes?)\b[^.?!]{0,40}\b(bulg\w*|popp\w*|cloud\w*|can'?t open|shut|squint\w*)\b",
}
SUSPECTED_GREEN = {
    "once": r"\b(once|one time|a single time)\b",
    "mild": r"\b(slight(ly)?|mild(ly)?|a little|a bit)\b",
    "otherwise_well": r"\b(eats? well|eating well|playing well|plays well|active|energetic|in good spirits|otherwise (fine|normal|healthy)|seems? fine|acts? normal)\b",
    "benign_behaviour": r"\b(reverse sneez\w*|sneez\w*|hiccups?|eats? grass|eating grass|yawn\w*)\b",
    # slow / minor topics that usually do not need a vet within 24 h
    "minor_topic": r"\b(itch\w*|scratch\w*|lick(s|ing)? (its|his|her) paws?|dandruff|hair loss|shedding|tear stains?|bad breath|tartar|ear wax|dry nose|nails?|warts?|skin tags?|lumps?|bumps?|fatty|dry skin|rash)\b",
}
# Any of these disqualifies a question from the suspected-green tier.
WARNING_SIGNS = r"\b(sudden\w*|unable|can'?t|cannot|letharg\w*|weak\w*|not eating|won'?t eat|refus\w*|vomit\w*|diarrh\w*|blood\w*|pain\w*|whin\w*|yelp\w*|trembl\w*|limp\w*|fever|rapid\w*|worse\w*|spread\w*|growing)\b"
# Bleeding in the context of a heat cycle is expected, not a red flag.
ESTRUS = r"\b(heat|estrus|season|period)\b"
EXCLUDE = {
    # husbandry / non-clinical
    "husbandry": r"\b(vaccin\w*|which food|what food|brand|feed(ing)? amount|how much (food|to feed)|training|bath(e|ing)?|groom\w*|neuter(ing)? (age|timing)|when (to|should I) (neuter|spay)|breed(ing)?\b|mating|heat cycle)\b",
    # already diagnosed + medication question
    "diagnosed_medication": r"\b(diagnosed|prescribed|medication|dosage|dose|tablets? (twice|daily)|after (the )?surgery|post-?op)\b[^.?!]*\b(medic\w*|drug|dose|dosage|pills?|tablets?|prescri\w*)\b",
}


def _match(patterns: Dict[str, str], text: str) -> List[str]:
    return [name for name, p in patterns.items() if re.search(p, text, flags=re.IGNORECASE)]


def screen(record: dict) -> dict:
    """Return screening metadata for one PetQA record (None if excluded)."""
    if record.get("animal_type") != "dog":
        return None
    qtype = record.get("gold_question_type")
    if qtype not in (TYPE_DIAGNOSIS, TYPE_TREATMENT):
        return None  # pure knowledge / other
    text = record.get("question_en") or ""
    excluded = _match(EXCLUDE, text)
    if excluded:
        return None
    red = _match(SUSPECTED_RED, text)
    if red == ["bleeding"] and re.search(ESTRUS, text, flags=re.IGNORECASE):
        red = []
    green = _match(SUSPECTED_GREEN, text)
    warning = re.search(WARNING_SIGNS, text, flags=re.IGNORECASE)
    if red:
        tier = "suspected_red"
    elif not warning and (len(green) >= 2 or {"benign_behaviour", "minor_topic"} & set(green)):
        tier = "suspected_green"
    else:
        tier = "other"
    pool = "diagnosis" if qtype == TYPE_DIAGNOSIS else "treatment"
    return {"q_id": str(record["q_id"]), "pool": pool, "screen_tier": tier, "matched": red or green}


def select(records: List[dict]) -> List[dict]:
    """Pick ~150 candidates, diagnosis pool first, topping up from treatment."""
    rng = random.Random(SEED)
    screened = [s for s in (screen(r) for r in records) if s]
    chosen = []
    for tier, n in TARGET.items():
        for pool in ("diagnosis", "treatment"):
            group = sorted((s for s in screened if s["screen_tier"] == tier and s["pool"] == pool), key=lambda s: int(s["q_id"]))
            rng.shuffle(group)
            take = n - sum(1 for c in chosen if c["screen_tier"] == tier)
            chosen.extend(group[:max(take, 0)])
    rng.shuffle(chosen)  # annotation order must not reveal the tier
    return chosen


def select_pilot(candidate_ids: List[str], n: int = PILOT_SIZE, seed: int = PILOT_SEED) -> List[str]:
    """Uniform random sample of candidates (not stratified by screening tier)."""
    return random.Random(seed).sample(sorted(candidate_ids), n)


def write_pilot() -> List[str]:
    with open(CANDIDATES) as f:
        ids = [json.loads(line)["q_id"] for line in f if line.strip()]
    pilot = select_pilot(ids)
    with open(PILOT, "w") as f:
        for q in pilot:
            f.write(json.dumps({"q_id": q}) + "\n")
    return pilot


def load_raw(path: Path = RAW_EN) -> Dict[str, dict]:
    with open(path) as f:
        return {str(r["q_id"]): r for r in json.load(f)}


def main():
    records = list(load_raw().values())
    chosen = select(records)
    with open(CANDIDATES, "w") as f:
        for c in chosen:
            f.write(json.dumps({"q_id": c["q_id"], "pool": c["pool"]}) + "\n")
    with open(SCREENING, "w") as f:
        for c in chosen:
            f.write(json.dumps(c) + "\n")
    all_screened = [s for s in (screen(r) for r in records) if s]
    print("eligible after exclusions:", len(all_screened), dict(Counter((s["screen_tier"], s["pool"]) for s in all_screened)))
    print("selected:", len(chosen), dict(Counter((c["screen_tier"], c["pool"]) for c in chosen)))


if __name__ == "__main__":
    main()
