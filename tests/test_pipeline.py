import os
import tempfile

import pytest

from modules.config import Settings
from modules.pipeline import TriagePipeline, combine_text, normalize_video_input
from tests.fakes import FakeGroq, FakeOpenAI, FakeRetriever


def make_pipeline(openai=None, groq=None, frames=None, transcript=""):
    calls = {"extract": [], "transcribe": []}

    def extract(video_path, out_dir, every_sec, max_frames):
        calls["extract"].append((video_path, every_sec, max_frames))
        return frames or []

    def transcribe(video_path, whisper_model):
        calls["transcribe"].append((video_path, whisper_model))
        return transcript

    p = TriagePipeline(
        openai_client=openai or FakeOpenAI(),
        groq_client=groq,
        retriever=FakeRetriever(),
        settings=Settings(),
        extract_frames=extract,
        transcribe=transcribe,
    )
    return p, calls


class TestHelpers:
    @pytest.mark.parametrize("value,expected", [
        (None, None),
        ("", None),
        ("/tmp/a.mp4", "/tmp/a.mp4"),
        ({"path": "/tmp/b.mp4"}, "/tmp/b.mp4"),
        ({"name": "/tmp/c.mp4"}, "/tmp/c.mp4"),
    ])
    def test_normalize_video_input(self, value, expected):
        assert normalize_video_input(value) == expected

    def test_combine_text(self):
        assert combine_text("", "") == ""
        assert combine_text("woof", "") == "Audio transcript:\nwoof"
        assert combine_text("  ", "vomited") == "Owner notes:\nvomited"
        assert combine_text("woof", "vomited") == "Audio transcript:\nwoof\n\nOwner notes:\nvomited"


class TestPipeline:
    def test_empty_input_returns_unknown_without_api_calls(self):
        openai = FakeOpenAI()
        p, _ = make_pipeline(openai=openai, groq=FakeGroq([]))
        triage, _ = p.run(video_file=None, symptom_text="   ")
        assert triage["triage"] == "unknown"
        assert openai.calls == []

    def test_text_only_skips_video_processing(self, valid_triage):
        p, calls = make_pipeline(groq=FakeGroq([valid_triage]))
        triage, debug = p.run(symptom_text="My dog vomited 3 times")
        assert triage["triage"] == "yellow"
        assert calls["extract"] == [] and calls["transcribe"] == []
        assert "Owner notes" in debug["combined_text_preview"]

    def test_video_runs_extraction_and_transcription(self, valid_triage):
        p, calls = make_pipeline(groq=FakeGroq([valid_triage]), transcript="dog coughing")
        _, debug = p.run(video_file="/tmp/dog.mp4", every_sec=1.0, max_frames=5.0, whisper_model="tiny")
        assert calls["extract"] == [("/tmp/dog.mp4", 1.0, 5)]
        assert calls["transcribe"] == [("/tmp/dog.mp4", "tiny")]
        assert debug["audio_transcript_preview"] == "dog coughing"

    def test_triage_failure_with_emergency_escalates_to_red(self, valid_triage):
        unsafe = dict(valid_triage, final_summary="Give Benadryl.")
        p, _ = make_pipeline(groq=FakeGroq([unsafe, unsafe]))
        triage, debug = p.run(symptom_text="My dog had a seizure and collapsed", max_repairs=1)
        assert triage["triage"] == "red"
        assert debug["failed_stage"] == "triage"

    def test_triage_failure_without_emergency_is_unknown(self, valid_triage):
        unsafe = dict(valid_triage, final_summary="Give Benadryl.")
        p, _ = make_pipeline(groq=FakeGroq([unsafe, unsafe]))
        triage, _ = p.run(symptom_text="one loose stool", max_repairs=1)
        assert triage["triage"] == "unknown"

    def test_case_summary_failure_still_checks_emergency_text(self):
        openai = FakeOpenAI(error=TimeoutError("openai down"))
        p, _ = make_pipeline(openai=openai, groq=FakeGroq([]))
        triage, debug = p.run(symptom_text="dog is not breathing")
        assert triage["triage"] == "red"
        assert debug["failed_stage"] == "case_summary"

    def test_temp_frames_dir_is_cleaned_up(self, valid_triage, tmp_path, monkeypatch):
        created = []
        real_mkdtemp = tempfile.mkdtemp

        def tracking_mkdtemp(**kw):
            d = real_mkdtemp(dir=tmp_path, **kw)
            created.append(d)
            return d

        monkeypatch.setattr("modules.pipeline.tempfile.mkdtemp", tracking_mkdtemp)
        p, _ = make_pipeline(groq=FakeGroq([valid_triage]))
        p.run(symptom_text="vomiting")
        assert created and not any(os.path.exists(d) for d in created)
