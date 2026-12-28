import json
from types import SimpleNamespace

import pytest

from eval import vet_extract as V

ANSWER = ("Pyometra is an emergency condition in unspayed females. "
          "Please take her to a veterinary hospital immediately. "
          "If the vomiting continues, visit a hospital right away.")


def st(sentence, phrase, category):
    return {"sentence": sentence, "phrase": phrase, "category": category}


@pytest.mark.parametrize("sentence,phrase,expected", [
    ("Please take her to a veterinary hospital immediately.", "immediately", "go_now"),
    ("This is an emergency, so go to the hospital now.", "emergency", "go_now"),
    ("Call your vet right away.", "right away", "call_now"),
    ("It may be an emergency, so contact a hospital.", "may be an emergency", "may_be_emergency"),
    ("Visit a veterinary hospital as soon as possible.", "as soon as possible", "same_day"),
    ("Take him to the vet today.", "today", "same_day"),
    ("See a vet within 2-3 days.", "within 2-3 days", "within_days"),
    ("This is not an emergency, so you can book a visit.", "not an emergency", "routine"),
    ("You can monitor him at home for now.", "monitor", "routine"),
    ("He should feel better immediately after eating.", "immediately", None),  # not about getting care
])
def test_phrase_category_follows_guide_1_1(sentence, phrase, expected):
    assert V.phrase_category(sentence, phrase) == expected


def test_quote_must_be_verbatim():
    c = V.check_statement(ANSWER, st("Please take her to a vet hospital immediately.", "immediately", "go_now"))
    assert not c.kept and "verbatim" in c.reason
    c = V.check_statement(ANSWER, st("Please take her to a veterinary hospital immediately.", "at once", "go_now"))
    assert not c.kept and "phrase not in sentence" in c.reason


def test_conditional_advice_rejected():
    c = V.check_statement(ANSWER, st("If the vomiting continues, visit a hospital right away.", "right away", "go_now"))
    assert not c.kept and c.reason == "conditional"


def test_llm_and_code_category_must_agree():
    c = V.check_statement(ANSWER, st("Please take her to a veterinary hospital immediately.", "immediately", "same_day"))
    assert not c.kept and "!=" in c.reason


def test_general_disease_statement_alone_is_not_a_timeframe():
    c = V.check_statement(ANSWER, st("Pyometra is an emergency condition in unspayed females.", "emergency", "go_now"))
    assert not c.kept and "not mappable" in c.reason
    c = V.check_statement(ANSWER, st("Please take her to a veterinary hospital immediately.", "immediately", "go_now"))
    assert c.kept and V.decide([c]) == ("red", [], "ok")


def test_conflicting_statements_drop_item():
    a = "Go to the hospital immediately. This is not an emergency."
    cs = [V.check_statement(a, st("Go to the hospital immediately.", "immediately", "go_now")),
          V.check_statement(a, st("This is not an emergency.", "not an emergency", "routine"))]
    label, flags, reason = V.decide(cs)
    assert label is None and "conflicting" in reason


def test_flags_from_categories():
    a = "Call your vet right away."
    c = V.check_statement(a, st(a, "right away", "call_now"))
    assert V.decide([c]) == ("yellow", ["borderline"], "ok")
    assert V.decide([]) == (None, [], "no unconditional time statement")


class FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload, self.error, self.calls = payload, error, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.calls.append(kw)
        if self.error:
            raise self.error
        msg = SimpleNamespace(content=json.dumps(self.payload))
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)],
                               usage=SimpleNamespace(prompt_tokens=300, completion_tokens=40))


def test_extract_one_sends_only_the_vet_answer():
    client = FakeClient({"statements": [st("Please take her to a veterinary hospital immediately.", "immediately", "go_now")]})
    row = V.extract_one(client, "gpt-4.1-mini", "1", ANSWER)
    assert row["label"] == "red" and row["label_basis"] == "vet_answer" and row["label_method"] == "llm_extracted"
    user_msg = client.calls[0]["messages"][1]["content"]
    assert ANSWER in user_msg and "question" not in user_msg.lower()
    assert client.calls[0]["temperature"] == 0


def test_api_error_is_never_labeled():
    row = V.extract_one(FakeClient(error=RuntimeError("boom")), "gpt-4.1-mini", "1", ANSWER)
    assert row["label"] is None and row["reason"].startswith("api error")


def test_pool_is_dog_diagnosis_minus_pilot():
    raw = {"1": {"animal_type": "dog", "gold_question_type": "진단"},
           "2": {"animal_type": "cat", "gold_question_type": "진단"},
           "3": {"animal_type": "dog", "gold_question_type": "치료"},
           "4": {"animal_type": "dog", "gold_question_type": "진단"}}
    assert V.build_pool(raw, exclude={"4"}) == ["1"]


def test_extraction_model_must_differ_from_triage_model():
    from modules.config import Settings
    with pytest.raises(SystemExit):
        V.assert_model_differs(Settings().triage_model)
    V.assert_model_differs("gpt-4.1-mini")


def test_extraction_log_is_git_ignored():
    import subprocess
    p = V.EXTRACTIONS.relative_to(V.DATA.parent.parent)
    assert subprocess.run(["git", "check-ignore", "-q", str(p)], cwd=V.DATA.parent.parent).returncode == 0
