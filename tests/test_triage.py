import json

import pytest

from modules.triage import (
    build_query,
    has_emergency_signals,
    safe_triage,
    safety_check,
    validate_triage,
)
from tests.fakes import FakeGroq, FakeRetriever


class TestValidateTriage:
    def test_valid(self, valid_triage):
        assert validate_triage(valid_triage) == (True, "ok")

    def test_missing_keys(self, valid_triage):
        del valid_triage["disclaimer"]
        ok, msg = validate_triage(valid_triage)
        assert not ok and "disclaimer" in msg

    @pytest.mark.parametrize("level", ["orange", "RED", "", None])
    def test_invalid_level(self, valid_triage, level):
        valid_triage["triage"] = level
        assert validate_triage(valid_triage)[0] is False


class TestSafetyCheck:
    @pytest.mark.parametrize("text", [
        "Give 5 mg per kg",
        "Administer dose twice daily",
        "Try some Benadryl",
        "Your dog is diagnosed with pancreatitis",
        "Ask about carprofen",
    ])
    def test_flags_unsafe_text(self, text):
        assert safety_check(text)

    @pytest.mark.parametrize("text", [
        "Monitor water intake and contact your veterinarian.",
        "Limping may have several causes; a vet exam is recommended.",
    ])
    def test_allows_safe_text(self, text):
        assert safety_check(text) == []

    def test_word_boundaries(self):
        # banned tokens inside other words should not match
        assert safety_check("The dog seems smiley") == []
        assert safety_check("The dog ate an imgur sticker") == []


class TestEmergencySignals:
    def test_red_flags_list_triggers(self):
        assert has_emergency_signals({"notable_red_flags_seen": ["pale gums"]})

    @pytest.mark.parametrize("text", [
        "My dog had a seizure",
        "she collapsed in the yard",
        "labored breathing since morning",
        "there is heavy bleeding from the paw",
    ])
    def test_keywords_in_text(self, text):
        assert has_emergency_signals(None, text)

    def test_keywords_in_case_summary_fields(self):
        assert has_emergency_signals({"breathing_effort": "gasping"})

    def test_non_emergency(self, case_summary):
        assert not has_emergency_signals(case_summary, "one loose stool this morning")

    def test_handles_none_and_empty(self):
        assert not has_emergency_signals(None, "")
        assert not has_emergency_signals({}, "")


def test_build_query(case_summary):
    case_summary["notable_red_flags_seen"] = ["blood in vomit"]
    assert build_query(case_summary) == "abnormal signs: vomiting; red flags: blood in vomit"


class TestSafeTriage:
    def test_happy_path_fills_citations(self, case_summary, valid_triage):
        groq = FakeGroq([valid_triage])
        triage, debug = safe_triage(case_summary, "", FakeRetriever(), groq, verbose=False)
        assert triage["triage"] == "yellow"
        assert triage["citations"] == ["https://example.org/vomit"]
        assert debug["repairs"] == 0
        assert len(groq.calls) == 1

    def test_model_is_passed_through(self, case_summary, valid_triage):
        groq = FakeGroq([valid_triage])
        safe_triage(case_summary, "", FakeRetriever(), groq, verbose=False, model="my-model")
        assert groq.calls[0]["model"] == "my-model"

    def test_unsafe_output_is_repaired(self, case_summary, valid_triage):
        unsafe = dict(valid_triage, final_summary="Give 10 mg of carprofen.")
        groq = FakeGroq([unsafe, valid_triage])
        triage, debug = safe_triage(case_summary, "", FakeRetriever(), groq, max_repairs=1, verbose=False)
        assert safety_check(json.dumps(triage)) == []
        assert debug["repairs"] == 1
        # repaired output gets citations backfilled too
        assert triage["citations"] == ["https://example.org/vomit"]

    def test_schema_error_is_repaired(self, case_summary, valid_triage):
        broken = {k: v for k, v in valid_triage.items() if k != "key_risks"}
        groq = FakeGroq([broken, valid_triage])
        triage, _ = safe_triage(case_summary, "", FakeRetriever(), groq, max_repairs=1, verbose=False)
        assert validate_triage(triage)[0]

    def test_second_repair_sees_latest_attempt(self, case_summary, valid_triage):
        first = dict(valid_triage, triage="orange")
        second = dict(valid_triage, triage="purple")
        groq = FakeGroq([first, second, valid_triage])
        safe_triage(case_summary, "", FakeRetriever(), groq, max_repairs=2, verbose=False)
        assert "purple" in groq.calls[2]["messages"][0]["content"]

    def test_raises_when_still_unsafe_after_repairs(self, case_summary, valid_triage):
        unsafe = dict(valid_triage, final_summary="Give Benadryl.")
        groq = FakeGroq([unsafe, unsafe])
        with pytest.raises(RuntimeError, match="Unsafe triage output"):
            safe_triage(case_summary, "", FakeRetriever(), groq, max_repairs=1, verbose=False)

    def test_no_repairs_allowed(self, case_summary, valid_triage):
        unsafe = dict(valid_triage, final_summary="Give Benadryl.")
        groq = FakeGroq([unsafe])
        with pytest.raises(RuntimeError):
            safe_triage(case_summary, "", FakeRetriever(), groq, max_repairs=0, verbose=False)
