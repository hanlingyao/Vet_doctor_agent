import pytest

from modules import openai_utils
from modules.openai_utils import call_with_retry, parse_json_loose


class TestParseJsonLoose:
    def test_plain_json(self):
        assert parse_json_loose('{"a": 1}') == {"a": 1}

    def test_json_wrapped_in_markdown_and_prose(self):
        text = 'Sure! Here it is:\n```json\n{"triage": "red", "x": [1, 2]}\n```\nHope that helps.'
        assert parse_json_loose(text) == {"triage": "red", "x": [1, 2]}

    @pytest.mark.parametrize("text", ["", None, "no json here", "} backwards {"])
    def test_no_object_raises(self, text):
        with pytest.raises(ValueError):
            parse_json_loose(text)


class TestCallWithRetry:
    @pytest.fixture(autouse=True)
    def no_sleep(self, monkeypatch):
        monkeypatch.setattr(openai_utils.time, "sleep", lambda s: None)

    def test_returns_first_success(self):
        assert call_with_retry(lambda: 42) == 42

    def test_retries_transient_errors_then_succeeds(self):
        attempts = {"n": 0}

        def flaky():
            attempts["n"] += 1
            if attempts["n"] < 3:
                raise TimeoutError("slow")
            return "ok"

        assert call_with_retry(flaky, max_retries=3) == "ok"
        assert attempts["n"] == 3

    def test_gives_up_after_max_retries(self):
        attempts = {"n": 0}

        def always_timeout():
            attempts["n"] += 1
            raise TimeoutError("slow")

        with pytest.raises(RuntimeError, match="failed after retries"):
            call_with_retry(always_timeout, max_retries=2)
        assert attempts["n"] == 2

    def test_non_retryable_error_propagates_immediately(self):
        attempts = {"n": 0}

        def bad_request():
            attempts["n"] += 1
            raise ValueError("bad request")

        with pytest.raises(ValueError):
            call_with_retry(bad_request, max_retries=3)
        assert attempts["n"] == 1
