"""The triage system must only ever receive the owner's text — never the vet's answer,
the label, the rationale, or any other annotation. These tests send cases through the
real pipeline (with fake LLM clients) and inspect every payload that would leave the
process."""
import json
from types import SimpleNamespace

import pytest

from eval.inputs import INPUT_FIELD, make_petqa_case, run_case, system_input
from modules.config import Settings
from modules.pipeline import TriagePipeline
from tests.fakes import CASE_SUMMARY, VALID_TRIAGE, FakeGroq, FakeOpenAI

OWNER = "My dog vomited three times today but is drinking water."
SECRET = "ZZSECRET"

# Every annotation field any dataset carries, each holding a unique sentinel.
ANNOTATION_FIELDS = [
    "label", "suggested_label", "label_basis", "rationale", "source_url", "flags", "note",
    "vet_answer", "gold_answer", "gold_answer_en", "gold_disease", "gold_question_type",
    "condition", "presentation_type", "vet_timeframe_derived", "derivation", "category",
    "status", "screen_tier", "matched",
]


def poisoned_case(dataset):
    case = {"id": f"{dataset}-1", "dataset": dataset, INPUT_FIELD: OWNER}
    for f in ANNOTATION_FIELDS:
        case[f] = f"{SECRET}_{f}"
    return case


class CapturingRetriever:
    def __init__(self):
        self.queries = []

    def invoke(self, query):
        self.queries.append(query)
        return [SimpleNamespace(page_content="Vomiting can have many causes.", metadata={"source": "kb"})]


def run_and_capture(case):
    openai, groq, retriever = FakeOpenAI(summary=CASE_SUMMARY), FakeGroq([VALID_TRIAGE]), CapturingRetriever()
    pipeline = TriagePipeline(openai, groq, retriever, settings=Settings(),
                              extract_frames=lambda *a: pytest.fail("no video expected"),
                              transcribe=lambda *a: pytest.fail("no video expected"))
    run_case(pipeline, case)
    return json.dumps([openai.calls, groq.calls, retriever.queries], default=str)


@pytest.mark.parametrize("dataset", ["synthetic", "rvc", "petqa"])
def test_no_annotation_reaches_any_llm_call(dataset):
    payloads = run_and_capture(poisoned_case(dataset))
    assert OWNER in payloads  # the owner text does get through
    assert SECRET not in payloads


class GuardedCase(dict):
    """A case that fails the test if anything other than the input field is read."""
    def __getitem__(self, key):
        if key != INPUT_FIELD:
            raise AssertionError(f"system_input read forbidden field {key!r}")
        return super().__getitem__(key)

    def get(self, key, default=None):
        if key not in (INPUT_FIELD, "id"):
            raise AssertionError(f"system_input read forbidden field {key!r}")
        return super().get(key, default)


def test_system_input_reads_only_owner_text():
    case = GuardedCase(poisoned_case("petqa"))
    assert system_input(case) == OWNER


def test_petqa_case_does_not_carry_the_vet_answer():
    raw = {"q_id": "42", "question_en": OWNER, "question": "원문", "gold_answer": "답변",
           "gold_answer_en": f"{SECRET} go to the hospital", "gold_disease": SECRET, "gold_question_type": "진단"}
    label = {"q_id": "42", "label": "yellow", "label_basis": "vet_answer", "flags": [], "note": SECRET}
    case = make_petqa_case("42", raw, label)
    assert case[INPUT_FIELD] == OWNER
    assert SECRET not in json.dumps(case, ensure_ascii=False)
    assert "원문" not in json.dumps(case, ensure_ascii=False)


@pytest.mark.parametrize("bad", ["", "   ", None])
def test_empty_owner_text_is_rejected(bad):
    with pytest.raises(ValueError):
        system_input({"id": "x", INPUT_FIELD: bad})
