"""The only path from an evaluation case to the triage system.

The system may see the owner's words and nothing else: never the vet's answer,
the gold label, the rationale, the source, the condition name or any flag.
Every case therefore carries its system input in exactly one field, `owner_text`,
and `system_input` reads only that field. tests/test_input_isolation.py enforces this.
"""
from typing import Any, Dict

INPUT_FIELD = "owner_text"


def system_input(case: Dict[str, Any]) -> str:
    text = case[INPUT_FIELD]
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"case {case.get('id')!r} has no owner text")
    return text


def make_petqa_case(q_id: str, raw_record: Dict[str, Any], label_record: Dict[str, Any]) -> Dict[str, Any]:
    """Build an eval case from a PetQA record and our label. The vet answer is deliberately
    not copied into the case, so it cannot reach the system by accident."""
    return {
        "id": f"petqa-{q_id}",
        "dataset": "petqa",
        INPUT_FIELD: raw_record["question_en"],
        "label": label_record["label"],
        "label_basis": label_record.get("label_basis"),
        "flags": list(label_record.get("flags") or []),
    }


def run_case(pipeline, case: Dict[str, Any], **run_kwargs):
    """Run the triage pipeline on one case, text only (no video)."""
    return pipeline.run(video_file=None, symptom_text=system_input(case), **run_kwargs)
