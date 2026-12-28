# modules/audio_utils.py
import whisper

_MODEL_CACHE = {}

def _get_whisper_model(whisper_model: str):
    if whisper_model not in _MODEL_CACHE:
        _MODEL_CACHE[whisper_model] = whisper.load_model(whisper_model)
    return _MODEL_CACHE[whisper_model]

def transcribe_video_audio(video_path: str, whisper_model="base") -> str:
    model = _get_whisper_model(whisper_model)
    result = model.transcribe(video_path)
    return (result.get("text") or "").strip()
