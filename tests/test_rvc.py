import pytest

from eval.rvc import (
    LESS, MORE, SAME, TIMEFRAME_TO_LABEL, TIMEFRAMES, DerivationError,
    derive_vet_timeframes, owner_text, parse_timeframe,
)

OPT = {
    "within_1h": "seek veterinary advice and care immediately (within an hour)",
    "within_12h": "seek veterinary advice and care within 12 hours",
    "within_24h": "seek veterinary advice and care within 24 hours",
    "within_7d": "seek veterinary advice and care within a week (7 days)",
    "within_14d": "seek veterinary advice and care within a fortnight (two weeks - 14 days)",
    "self_care": "self-care (don't seek veterinary advice and care immediately, try to manage the condition at home)",
}


class TestParseTimeframe:
    @pytest.mark.parametrize("key", TIMEFRAMES)
    def test_all_options(self, key):
        assert parse_timeframe(OPT[key]) == key

    def test_docx_variant_with_en_dash_and_curly_quote(self):
        assert parse_timeframe("seek veterinary advice and care within a fortnight (two weeks – 14 days)") == "within_14d"
        assert parse_timeframe("self-care (don’t seek veterinary advice …)") == "self_care"

    @pytest.mark.parametrize("missing", [None, 999])
    def test_missing_codes(self, missing):
        assert parse_timeframe(missing) is None

    def test_unknown_text_raises(self):
        with pytest.raises(DerivationError):
            parse_timeframe("go whenever")


class TestDerive:
    def test_consensus_is_the_option_scored_same(self):
        rows = [
            ("3B", OPT["within_1h"], MORE),
            ("3B", OPT["within_12h"], SAME),
            ("3B", OPT["within_12h"], SAME),
            ("3B", OPT["within_24h"], LESS),
            ("3B", OPT["self_care"], LESS),
            ("3B", 999, 999),
        ]
        out = derive_vet_timeframes(rows)
        assert out == {"3B": {"timeframe": "within_12h", "owners_same": 2, "owners_total": 5}}

    def test_multiple_vignettes(self):
        rows = [("1A", OPT["within_7d"], SAME), ("2B", OPT["within_1h"], SAME), ("2B", OPT["within_12h"], LESS)]
        out = derive_vet_timeframes(rows)
        assert out["1A"]["timeframe"] == "within_7d" and out["2B"]["timeframe"] == "within_1h"

    def test_two_options_scored_same_raises(self):
        rows = [("1A", OPT["within_7d"], SAME), ("1A", OPT["within_24h"], SAME)]
        with pytest.raises(DerivationError, match="exactly one"):
            derive_vet_timeframes(rows)

    def test_no_option_scored_same_raises(self):
        with pytest.raises(DerivationError, match="exactly one"):
            derive_vet_timeframes([("1A", OPT["within_7d"], LESS)])

    def test_contradictory_direction_raises(self):
        # a 'More urgent' answer that is actually less urgent than the consensus
        rows = [("1A", OPT["within_12h"], SAME), ("1A", OPT["within_7d"], MORE)]
        with pytest.raises(DerivationError, match="contradicts"):
            derive_vet_timeframes(rows)


def test_label_mapping_is_option_b():
    assert [TIMEFRAME_TO_LABEL[k] for k in TIMEFRAMES] == ["red", "yellow", "yellow", "green", "green", "green"]


def test_owner_text_excludes_condition_name():
    v = {"vignette_id": "3B", "condition": "Gastrointestinal Foreign Body", "presentation_type": "Emergency",
         "signalment": "‘Alfie' is a 5 year old dog", "vignette": "Alfie has been vomiting every hour."}
    text = owner_text(v)
    assert "Alfie has been vomiting" in text
    assert "Foreign Body" not in text and "Emergency" not in text
