# modules/pipeline.py
"""End-to-end triage pipeline: video/text -> case summary -> RAG triage.

Heavy dependencies (OpenCV, Whisper) are imported lazily so the pipeline logic
can be unit-tested without them; frame extraction and transcription are also
injectable for the same reason."""
import shutil
import tempfile
from typing import Any, Callable, Dict, List, Optional, Tuple

from .config import Settings
from .summarizer import build_case_summary
from .triage import has_emergency_signals, safe_triage

DISCLAIMER = "This tool is for informational use only and is not a diagnosis."

FrameExtractor = Callable[..., List[str]]
Transcriber = Callable[..., str]


def _default_extract_frames(video_path, out_dir, every_sec, max_frames):
    from .video_utils import extract_frames_by_seconds
    return extract_frames_by_seconds(video_path, out_dir=out_dir, every_sec=every_sec, max_frames=max_frames)


def _default_transcribe(video_path, whisper_model):
    from .audio_utils import transcribe_video_audio
    return transcribe_video_audio(video_path, whisper_model=whisper_model)


def normalize_video_input(video_file) -> Optional[str]:
    """Gradio may hand us a path string, a dict, or a file-like wrapper."""
    if video_file is None:
        return None
    if isinstance(video_file, str):
        return video_file or None
    if isinstance(video_file, dict):
        return video_file.get("path") or video_file.get("name")
    return str(video_file)


def combine_text(audio_text: str, symptom_text: str) -> str:
    parts = []
    if (audio_text or "").strip():
        parts.append(f"Audio transcript:\n{audio_text.strip()}")
    if (symptom_text or "").strip():
        parts.append(f"Owner notes:\n{symptom_text.strip()}")
    return "\n\n".join(parts).strip()


def empty_input_result() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    triage_obj = {
        "triage": "unknown",
        "final_summary": "Please upload a video or enter symptom notes.",
        "key_risks": [],
        "what_to_monitor": [],
        "when_to_seek_vet": [],
        "vet_visit_checklist": [],
        "citations": [],
        "disclaimer": DISCLAIMER,
    }
    debug_out = {
        "audio_transcript_preview": "",
        "user_symptom_text": "",
        "query": None,
        "sources": None,
        "evidence_preview": "",
        "raw_model_output": "",
        "case_summary": None,
    }
    return triage_obj, debug_out


def degraded_triage_result(audio_text: str, symptom_text: str, combined_text: str,
                           case_summary: Optional[Dict[str, Any]], error: BaseException,
                           failed_stage: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Fallback when automated triage fails. Never guesses a confident level:
    escalates to red if anything looks like an emergency, else 'unknown'."""
    summary_dict = case_summary if isinstance(case_summary, dict) else None
    emergency = has_emergency_signals(summary_dict, combined_text)

    if emergency:
        triage_level = "red"
        final_summary = (
            "Automated triage could not be completed, but signs consistent with a possible "
            "emergency (e.g. seizure, collapse, breathing difficulty, uncontrolled bleeding) "
            "were detected. Seek emergency veterinary care immediately."
        )
        when_to_seek_vet = ["Seek emergency veterinary care immediately."]
    else:
        triage_level = "unknown"
        final_summary = (
            "Automated triage could not be completed for this case. This does not rule out "
            "a serious problem - if your pet shows seizures, collapse, difficulty breathing, "
            "uncontrolled bleeding, or unresponsiveness, seek emergency care immediately. "
            "Otherwise, contact your veterinarian to review these observations."
        )
        when_to_seek_vet = ["Contact your veterinarian to review these observations as soon as possible."]

    triage_obj = {
        "triage": triage_level,
        "final_summary": final_summary,
        "key_risks": ["Automated analysis was unavailable; risk could not be assessed."],
        "what_to_monitor": [],
        "when_to_seek_vet": when_to_seek_vet,
        "vet_visit_checklist": [],
        "citations": [],
        "disclaimer": DISCLAIMER + " Automated analysis failed for this case; please consult a veterinarian.",
    }
    debug_out = {
        "audio_transcript_preview": (audio_text or "")[:1200],
        "user_symptom_text": symptom_text,
        "combined_text_preview": (combined_text or "")[:1500],
        "query": None,
        "sources": None,
        "evidence_preview": "",
        "raw_model_output": "",
        "case_summary": case_summary,
        "failed_stage": failed_stage,
        "error": repr(error),
    }
    return triage_obj, debug_out


class TriagePipeline:
    def __init__(self, openai_client, groq_client, retriever,
                 settings: Optional[Settings] = None,
                 extract_frames: Optional[FrameExtractor] = None,
                 transcribe: Optional[Transcriber] = None):
        self.openai_client = openai_client
        self.groq_client = groq_client
        self.retriever = retriever
        self.settings = settings or Settings()
        self.extract_frames = extract_frames or _default_extract_frames
        self.transcribe = transcribe or _default_transcribe

    def run(self, video_file=None, symptom_text: str = "", every_sec: float = 2.0,
            max_frames: int = 10, whisper_model: str = "base",
            max_repairs: int = 1) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        symptom_text = (symptom_text or "").strip()
        video_path = normalize_video_input(video_file)

        if not video_path and not symptom_text:
            return empty_input_result()

        frames: List[str] = []
        audio_text = ""
        frames_dir = tempfile.mkdtemp(prefix="frames_")
        try:
            if video_path:
                frames = self.extract_frames(video_path, frames_dir, every_sec, int(max_frames))
                audio_text = self.transcribe(video_path, whisper_model)

            combined_text = combine_text(audio_text, symptom_text)

            try:
                case_summary = build_case_summary(
                    frames, combined_text,
                    client=self.openai_client,
                    model=self.settings.summarizer_model,
                )
            except Exception as e:
                print(f"[pipeline] case summary failed, returning degraded result: {e!r}")
                return degraded_triage_result(audio_text, symptom_text, combined_text,
                                              None, e, failed_stage="case_summary")

            try:
                triage_obj, debug = safe_triage(
                    case_summary, combined_text, self.retriever, self.groq_client,
                    max_repairs=int(max_repairs), verbose=False,
                    model=self.settings.triage_model,
                )
            except Exception as e:
                print(f"[pipeline] triage failed, returning degraded result: {e!r}")
                return degraded_triage_result(audio_text, symptom_text, combined_text,
                                              case_summary, e, failed_stage="triage")

            debug_out = {
                "audio_transcript_preview": audio_text[:1200],
                "user_symptom_text": symptom_text,
                "combined_text_preview": combined_text[:1500],
                "query": debug.get("query"),
                "sources": debug.get("sources"),
                "evidence_preview": (debug.get("evidence") or "")[:2500],
                "raw_model_output": (debug.get("raw") or "")[:2500],
                "case_summary": case_summary,
                "repairs": debug.get("repairs", 0),
            }
            return triage_obj, debug_out
        finally:
            shutil.rmtree(frames_dir, ignore_errors=True)
