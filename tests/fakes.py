"""Fake API clients and sample data so the pipeline runs without network or API keys."""
import json
from types import SimpleNamespace


VALID_TRIAGE = {
    "triage": "yellow",
    "final_summary": "Repeated vomiting; a vet visit within 24 hours may be appropriate.",
    "key_risks": ["dehydration"],
    "what_to_monitor": ["water intake"],
    "when_to_seek_vet": ["if vomiting continues"],
    "vet_visit_checklist": ["note number of episodes"],
    "citations": [],
    "disclaimer": "Not a diagnosis.",
}

CASE_SUMMARY = {
    "visible_observations": ["dog lying down"],
    "suspected_abnormal_signs": ["vomiting"],
    "behavior_state": "tired",
    "breathing_effort": "normal",
    "mobility": "normal",
    "notable_red_flags_seen": [],
    "audio_clues": [],
    "summary_1to2_sentences": "Dog vomited several times.",
}


class FakeRetriever:
    def __init__(self, docs=None):
        self.docs = docs if docs is not None else [
            SimpleNamespace(page_content="Vomiting can be caused by dietary indiscretion.",
                            metadata={"source": "https://example.org/vomit"}),
        ]
        self.queries = []

    def invoke(self, query):
        self.queries.append(query)
        return self.docs


class FakeGroq:
    """Returns queued string responses from chat.completions.create."""
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        item = self._responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        content = item if isinstance(item, str) else json.dumps(item)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class FakeOpenAI:
    """Returns a fixed case summary (or raises) from responses.create."""
    def __init__(self, summary=None, error=None):
        self.summary = summary if summary is not None else CASE_SUMMARY
        self.error = error
        self.calls = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=json.dumps(self.summary))
