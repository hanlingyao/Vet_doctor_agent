"""PetQA labels from the veterinarian's answer (label_basis=vet_answer, label_method=llm_extracted).

Pipeline per question (PetQA test split, dog, diagnosis type, pilot items excluded):
  1. An LLM reads ONLY the veterinarian's answer and copies out any sentence that states how soon
     the owner should get veterinary care. It must not infer urgency from the symptoms, and
     conditional advice ("if symptoms appear / if it gets worse, go right away") does not count.
  2. Code checks every copied sentence and phrase really occurs in the answer (verbatim).
  3. Code re-rejects conditional sentences and maps each phrase to red/yellow/green with
     LABELING_GUIDE.md §1.1. The LLM's own category must agree with the code's, otherwise the
     statement is dropped. If the kept statements map to different labels, the item is dropped.

Nothing here writes PetQA text to a tracked file: the full extraction log (with quotes) goes to
eval/data/generated/ (git-ignored). Only q_id/label/flags are ever meant to be committed.

The extraction model must differ from the triage model under test (modules.config).

Usage:
  python -m eval.vet_extract --estimate              # pool size, token count, cost estimate (no API)
  python -m eval.vet_extract --limit 20              # trial run on 20 random pool items
  python -m eval.vet_extract                         # full run
"""
import argparse
import json
import random
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from eval import labels as L
from eval.petqa import RAW_EN, TYPE_DIAGNOSIS, load_raw

DATA = Path(__file__).resolve().parent / "data"
OUT_DIR = DATA / "generated"
EXTRACTIONS = OUT_DIR / "petqa_vet_extractions.jsonl"  # contains quotes: git-ignored, never commit

DEFAULT_MODEL = "gpt-4.1-mini"
# USD per 1M tokens (input, output); check current pricing before a paid run.
PRICES = {"gpt-4.1-mini": (0.40, 1.60), "gpt-4o-mini": (0.15, 0.60), "gpt-4.1": (2.00, 8.00)}
PROMPT_VERSION = "v1"
SAMPLE_SEED = 20261230

# §1.1 categories the LLM may assign; code maps them (and re-derives them from the phrase).
CATEGORIES = {
    "go_now": ("red", []),                      # emergency / go immediately / seek immediate care
    "may_be_emergency": ("red", ["borderline"]),  # "may / could be an emergency"
    "call_now": ("yellow", ["borderline"]),      # call/contact the vet immediately (a call, not "go")
    "same_day": ("yellow", []),                  # as soon as possible / ASAP / promptly / today / within 24 h
    "within_days": ("green", ["borderline"]),    # within 24-48 h / 2-3 days / a few days
    "routine": ("green", []),                    # schedule an appointment / not an emergency / monitor at home
}
ORDER = {"red": 0, "yellow": 1, "green": 2}

SYSTEM_PROMPT = """You extract how urgently a veterinarian told a dog owner to seek veterinary care.

You are given ONLY the veterinarian's answer. Use nothing else: do not judge the dog's symptoms
yourself and do not infer urgency from how serious a condition sounds.

Find every sentence in which the veterinarian states WHEN the owner should get veterinary care
(go to / visit / take the dog to a vet or hospital, call the vet), or says it is NOT urgent.
Include a statement only if it is UNCONDITIONAL advice for this dog right now.
EXCLUDE:
- conditional advice: "if symptoms appear / persist / get worse", "if he eats a lot, go right away",
  "when you notice X, visit", "in case of ..."
- advice with no time at all: "visit a hospital for an accurate diagnosis", "consult your vet"
- general statements about a disease ("pyometra is an emergency condition") that do not tell
  this owner when to go.

For each statement return:
- "sentence": the full sentence, copied character-for-character from the answer
- "phrase": the shortest exact substring of that sentence that states the timing
  (e.g. "as soon as possible", "immediately", "is not an emergency")
- "category": one of
    "go_now"           emergency / go immediately / right away / seek immediate care
    "may_be_emergency" it may or could be an emergency
    "call_now"         call or contact the vet immediately / right away (a phone call)
    "same_day"         as soon as possible / ASAP / promptly / today / same day / within 24 hours
    "within_days"      within 24-48 hours / within 2-3 days / within a few days
    "routine"          schedule an appointment / not an emergency / no need to rush / monitor at home

Reply with JSON only: {"statements": [ ... ]}. Use {"statements": []} if there is none."""


# ---------------------------------------------------------------- deterministic checks (§1.1)

CONDITIONAL = re.compile(
    r"\b(if|when|whenever|unless|in case|in the event|should (?:it|they|symptoms?|signs?|this|he|she)\b"
    r"|once (?:you|symptoms?|signs?)|as long as|otherwise)\b", re.I)

_PHRASE_RULES: List[Tuple[str, re.Pattern]] = [
    # order matters: negated / hedged forms before plain ones
    ("routine", re.compile(r"\b(not (?:an? )?(?:emergency|urgent)|no need to (?:rush|hurry|go immediately)"
                           r"|(?:doesn't|does not|don't|do not) need to (?:rush|hurry|go immediately)"
                           r"|schedul\w* (?:an? )?(?:appointment|visit|check-?up)|monitor\w*|observ\w*"
                           r"|resolves? on (?:its|their) own|rest for a few days)\b", re.I)),
    ("may_be_emergency", re.compile(r"\b(may|might|could) be (?:an? )?emergency\b", re.I)),
    ("within_days", re.compile(r"\b(within (?:24\s*(?:-|–|to)\s*48 hours|(?:2|two)\s*(?:-|–|to)\s*(?:3|three) days"
                               r"|a few days|1\s*(?:-|–|to)\s*2 days))\b", re.I)),
    ("same_day", re.compile(r"\b(as soon as possible|asap|promptly|today|same[- ]day|within (?:a day|24 hours|the day))\b", re.I)),
    ("go_now", re.compile(r"\b(emergency|immediately|right away|right now|at once|without delay|immediate)\b", re.I)),
]
CALL = re.compile(r"\b(call|contact|phone|consult)\w*\b", re.I)
GO = re.compile(r"\b(go|visit|take|bring|seen|examined|hospital|clinic|emergency room|er)\b", re.I)


def phrase_category(sentence: str, phrase: str) -> Optional[str]:
    """§1.1 category from the exact timing phrase (and its sentence), or None if unmappable."""
    for cat, pat in _PHRASE_RULES:
        if pat.search(phrase):
            if cat == "go_now" and CALL.search(sentence) and not GO.search(sentence):
                return "call_now"
            if cat == "go_now" and not (GO.search(sentence) or CALL.search(sentence)):
                return None  # no action for the owner ("X is an emergency condition", "eats immediately")
            return cat
    return None


@dataclass
class Checked:
    sentence: str
    phrase: str
    llm_category: str
    code_category: Optional[str]
    kept: bool
    reason: str


def check_statement(answer: str, st: dict) -> Checked:
    sentence, phrase, cat = (st.get("sentence") or "").strip(), (st.get("phrase") or "").strip(), st.get("category")
    def out(kept, reason, code=None):
        return Checked(sentence, phrase, cat, code, kept, reason)
    if not sentence or not phrase:
        return out(False, "empty")
    if sentence not in answer:
        return out(False, "sentence not verbatim in answer")
    if phrase not in sentence:
        return out(False, "phrase not in sentence")
    if cat not in CATEGORIES:
        return out(False, f"unknown llm category {cat!r}")
    if CONDITIONAL.search(sentence):
        return out(False, "conditional")
    code = phrase_category(sentence, phrase)
    if code is None:
        return out(False, "phrase not mappable by §1.1", code)
    if code != cat:
        return out(False, f"llm category {cat} != code category {code}", code)
    return out(True, "ok", code)


def decide(checked: List[Checked]) -> Tuple[Optional[str], List[str], str]:
    """Item label from the kept statements: (label, flags, reason)."""
    kept = [c for c in checked if c.kept]
    if not kept:
        return None, [], "no unconditional time statement"
    colors = {CATEGORIES[c.code_category][0] for c in kept}
    if len(colors) > 1:
        return None, [], f"conflicting statements {sorted(colors, key=ORDER.get)}"
    color = colors.pop()
    flags = sorted({f for c in kept for f in CATEGORIES[c.code_category][1]})
    return color, flags, "ok"


# ---------------------------------------------------------------- pool, LLM call, run

def pilot_ids() -> set:
    return set(L.load_latest(L.PETQA_LABELS, "q_id"))


def build_pool(raw: Dict[str, dict], exclude: set) -> List[str]:
    """PetQA test split (the only split downloaded), dogs, diagnosis questions, minus pilot items."""
    ids = [q for q, r in raw.items()
           if r.get("animal_type") == "dog" and r.get("gold_question_type") == TYPE_DIAGNOSIS and q not in exclude]
    return sorted(ids, key=int)


def assert_model_differs(model: str) -> None:
    from modules.config import Settings
    triage = Settings().triage_model
    if model.strip().lower() == triage.strip().lower():
        raise SystemExit(f"extraction model {model} is the triage model under test")


def call_llm(client, model: str, answer: str) -> Tuple[List[dict], dict]:
    resp = client.chat.completions.create(
        model=model, temperature=0, response_format={"type": "json_object"},
        messages=[{"role": "system", "content": SYSTEM_PROMPT},
                  {"role": "user", "content": "Veterinarian's answer:\n\"\"\"\n" + answer + "\n\"\"\""}])
    data = json.loads(resp.choices[0].message.content)
    usage = {"input_tokens": resp.usage.prompt_tokens, "output_tokens": resp.usage.completion_tokens}
    return list(data.get("statements") or []), usage


def extract_one(client, model: str, q_id: str, answer: str) -> dict:
    t0 = time.time()
    try:
        statements, usage = call_llm(client, model, answer)
        error = None
    except Exception as e:  # recorded, never silently labeled
        statements, usage, error = [], {"input_tokens": 0, "output_tokens": 0}, f"{type(e).__name__}: {e}"
    checked = [check_statement(answer, s) for s in statements if isinstance(s, dict)]
    label, flags, reason = (None, [], f"api error: {error}") if error else decide(checked)
    return {"q_id": q_id, "label": label, "flags": flags, "reason": reason,
            "label_basis": "vet_answer", "label_method": "llm_extracted",
            "model": model, "prompt_version": PROMPT_VERSION, "latency_s": round(time.time() - t0, 2),
            **usage, "statements": [c.__dict__ for c in checked]}


def estimate(pool: List[str], raw: Dict[str, dict], model: str, out_tokens_per_item: int = 80) -> dict:
    try:
        import tiktoken
        enc = tiktoken.get_encoding("o200k_base")
        count = lambda s: len(enc.encode(s))
    except Exception:
        count = lambda s: len(s) // 4
    sys_tokens = count(SYSTEM_PROMPT) + 20
    inp = sum(sys_tokens + count(raw[q]["gold_answer_en"]) for q in pool)
    out = out_tokens_per_item * len(pool)
    pin, pout = PRICES.get(model, (None, None))
    cost = None if pin is None else inp / 1e6 * pin + out / 1e6 * pout
    return {"model": model, "items": len(pool), "calls": len(pool), "input_tokens": inp,
            "output_tokens_assumed": out, "usd": None if cost is None else round(cost, 4)}


def summarize(rows: List[dict]) -> dict:
    labeled = [r for r in rows if r["label"]]
    return {"items": len(rows), "labeled": len(labeled),
            "labels": dict(Counter(r["label"] for r in labeled)),
            "borderline": sum("borderline" in r["flags"] for r in labeled),
            "dropped_reasons": dict(Counter(r["reason"].split(" [")[0] if r["label"] is None else "labeled" for r in rows)),
            "api_errors": sum(r["reason"].startswith("api error") for r in rows),
            "input_tokens": sum(r["input_tokens"] for r in rows), "output_tokens": sum(r["output_tokens"] for r in rows)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--limit", type=int, help="random sample of N pool items (trial run)")
    ap.add_argument("--estimate", action="store_true", help="no API calls: pool size and cost estimate")
    args = ap.parse_args(argv)

    assert_model_differs(args.model)
    raw = load_raw(RAW_EN)
    pool = build_pool(raw, pilot_ids())
    if args.estimate:
        print(json.dumps(estimate(pool, raw, args.model), indent=2))
        return
    if args.limit:
        pool = sorted(random.Random(SAMPLE_SEED).sample(pool, args.limit), key=int)

    from dotenv import load_dotenv
    from openai import OpenAI
    load_dotenv()
    client = OpenAI()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = EXTRACTIONS.with_name(EXTRACTIONS.stem + (f"_trial{args.limit}" if args.limit else "") + ".jsonl")
    rows = []
    with open(out, "w") as f:
        for q in pool:
            row = extract_one(client, args.model, q, raw[q]["gold_answer_en"])
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    s = summarize(rows)
    pin, pout = PRICES.get(args.model, (0, 0))
    s["usd"] = round(s["input_tokens"] / 1e6 * pin + s["output_tokens"] / 1e6 * pout, 4)
    print(json.dumps(s, indent=2))
    print(f"log (contains PetQA quotes, git-ignored): {out}")


if __name__ == "__main__":
    main()
