"""Gradio web UI for the Vet Triage Agent.

Usage:
    python app.py            # http://127.0.0.1:7860
    python app.py --share    # also create a temporary public gradio.live link
"""
import argparse
import json
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

from modules.config import Settings

BADGES = {
    "red": "🔴 **RED (Urgent)**",
    "yellow": "🟡 **YELLOW (Soon)**",
    "green": "🟢 **GREEN (Monitor)**",
}


def _to_md_list(items):
    if not items:
        return "_(none)_"
    return "\n".join(f"- {x}" for x in items)


def render(triage_obj, debug_obj):
    level = (triage_obj.get("triage") or "").lower()
    badge = BADGES.get(level, f"⚪ **{triage_obj.get('triage', 'unknown')}**")
    return (
        badge,
        triage_obj.get("final_summary", ""),
        _to_md_list(triage_obj.get("key_risks", [])),
        _to_md_list(triage_obj.get("what_to_monitor", [])),
        _to_md_list(triage_obj.get("when_to_seek_vet", [])),
        _to_md_list(triage_obj.get("vet_visit_checklist", [])),
        _to_md_list(triage_obj.get("citations", [])),
        triage_obj.get("disclaimer", ""),
        debug_obj.get("audio_transcript_preview", ""),
        debug_obj.get("evidence_preview", ""),
        json.dumps(triage_obj, ensure_ascii=False, indent=2),
        json.dumps(debug_obj, ensure_ascii=False, indent=2, default=str),
    )


def build_pipeline(settings: Settings):
    from groq import Groq
    from openai import OpenAI

    from modules.pipeline import TriagePipeline
    from modules.rag_store import get_retriever, load_vectorstore

    if not Path(settings.persist_dir).exists():
        raise SystemExit(
            f"Knowledge base not found at '{settings.persist_dir}/'. "
            "Run `python scripts/build_index.py` first."
        )
    vs = load_vectorstore(settings.persist_dir, embedding_model=settings.embedding_model)
    return TriagePipeline(
        openai_client=OpenAI(),
        groq_client=Groq(),
        retriever=get_retriever(vs, k=settings.retriever_k),
        settings=settings,
    )


def build_ui(pipeline) -> gr.Blocks:
    def run_and_render(video_file, symptom_text, every_sec, max_frames, whisper_model, max_repairs):
        triage_obj, debug_obj = pipeline.run(
            video_file=video_file,
            symptom_text=symptom_text,
            every_sec=every_sec,
            max_frames=max_frames,
            whisper_model=whisper_model,
            max_repairs=max_repairs,
        )
        return render(triage_obj, debug_obj)

    with gr.Blocks(title="Vet Triage Agent") as demo:
        gr.Markdown("## 🐶 Vet Triage Agent")

        with gr.Row():
            with gr.Column(scale=5):
                video = gr.Video(label="Upload dog video (optional)", format="mp4")
                symptom_text = gr.Textbox(
                    label="Describe symptoms or concerns (optional)",
                    placeholder="e.g. My dog vomited 3 times today, seems tired, and is not eating much.",
                    lines=4,
                )
                with gr.Accordion("⚙️ Advanced settings", open=False):
                    every_sec = gr.Slider(0.5, 5.0, value=2.0, step=0.5, label="Frame sampling interval (sec)")
                    max_frames = gr.Slider(1, 30, value=10, step=1, label="Max frames")
                    whisper_model = gr.Dropdown(["tiny", "base", "small", "medium"], value="base", label="Whisper model")
                    max_repairs = gr.Slider(0, 3, value=1, step=1, label="Max JSON repair attempts")
                run_btn = gr.Button("🚀 Run Triage", variant="primary")
                gr.Markdown("Provide a video, text notes, or both. At least one input is required.")

            with gr.Column(scale=7):
                badge = gr.Markdown("—")
                summary = gr.Textbox(label="Summary (non-diagnostic)", lines=3)
                with gr.Tabs():
                    with gr.Tab("Risks"):
                        risks_md = gr.Markdown()
                    with gr.Tab("Monitor"):
                        monitor_md = gr.Markdown()
                    with gr.Tab("When to seek vet"):
                        when_md = gr.Markdown()
                    with gr.Tab("Checklist"):
                        checklist_md = gr.Markdown()
                gr.Markdown("**Citations**")
                citations_md = gr.Markdown()
                disclaimer = gr.Textbox(label="Disclaimer", lines=2)

        with gr.Accordion("🔎 Debug", open=False):
            transcript_preview = gr.Textbox(label="Audio transcript preview", lines=4)
            evidence_preview = gr.Textbox(label="Retrieved evidence preview", lines=6)
            triage_json = gr.Code(label="Triage JSON", language="json")
            debug_json = gr.Code(label="Debug JSON", language="json")

        run_btn.click(
            fn=run_and_render,
            inputs=[video, symptom_text, every_sec, max_frames, whisper_model, max_repairs],
            outputs=[
                badge, summary,
                risks_md, monitor_md, when_md, checklist_md,
                citations_md, disclaimer,
                transcript_preview, evidence_preview,
                triage_json, debug_json,
            ],
        )
    return demo


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--share", action="store_true", help="create a public gradio.live link")
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()

    load_dotenv()
    pipeline = build_pipeline(Settings())
    build_ui(pipeline).launch(share=args.share, server_port=args.port, show_error=True)


if __name__ == "__main__":
    main()
