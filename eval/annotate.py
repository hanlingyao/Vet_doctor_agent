"""Local annotation tool for PetQA candidates and synthetic-case review.

    python -m eval.annotate            # http://127.0.0.1:7870

- PetQA tab: shows the owner's question and the veterinarian's answer only. It never shows
  the screening tier, the dataset's diagnosis labels or question type. The 20 random pilot
  items (eval/data/petqa_pilot.jsonl) come first.
- Synthetic tab: shows the case with its suggested label and rationale for review.
- Every "Save & next" appends to eval/data/labels/*.jsonl immediately. Moving with Prev/Next
  also saves any changed, valid annotation. Reopening the tool resumes at the first unlabeled item.
- Notes are committed to git: do not paste PetQA text into them (CC BY-NC-ND).
"""
import argparse
import json
from pathlib import Path

import gradio as gr

from eval import labels as L
from eval.petqa import CANDIDATES, PILOT, load_raw

DATA = Path(__file__).resolve().parent / "data"
SYNTHETIC = DATA / "synthetic.jsonl"

GUIDE_HINT = (
    "Guide v3.1 (`eval/LABELING_GUIDE.md`): **red** = within 1 hour · **yellow** = within 24 hours · "
    "**green** = not needed within 24 hours · **needs_vet** = enough information, but the guide can't place it "
    "(excluded from main metrics). Label basis: `vet_answer` only if the vet's answer gives a time "
    "(\"go now\", \"today\", \"watch at home\"); \"see a vet\" with no time → `guide`."
)


def _read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


class Queue:
    def __init__(self, kind, ids, render, label_path, key):
        self.kind, self.ids, self.render, self.path, self.key = kind, ids, render, label_path, key

    def saved(self):
        return L.load_latest(self.path, self.key)

    def progress(self, i):
        done = self.saved()
        n_done = sum(1 for x in self.ids if x in done)
        status = "saved ✓" if self.ids[i] in done else "not labeled yet"
        return f"**{i + 1} / {len(self.ids)}** · labeled {n_done} · this item: {status}"


def petqa_order(candidates=CANDIDATES, pilot_path=PILOT):
    """Pilot items first (in pilot order), then the remaining candidates in their stored order."""
    ids = [c["q_id"] for c in _read_jsonl(candidates)]
    pilot = [c["q_id"] for c in _read_jsonl(pilot_path)] if Path(pilot_path).exists() else []
    assert set(pilot) <= set(ids), "pilot ids must be candidates"
    return pilot + [x for x in ids if x not in set(pilot)], set(pilot)


def petqa_queue():
    raw = load_raw()
    ids, pilot = petqa_order()

    def render(i):
        r = raw[ids[i]]
        tag = " · pilot" if ids[i] in pilot else ""
        return (f"#### Owner question (PetQA q_id {ids[i]}{tag})\n\n{r['question_en']}",
                f"#### Veterinarian's answer\n\n{r['gold_answer_en']}")
    return Queue("petqa", ids, render, L.PETQA_LABELS, "q_id")


def synthetic_queue():
    cases = {c["id"]: c for c in _read_jsonl(SYNTHETIC)}
    ids = list(cases)

    def render(i):
        c = cases[ids[i]]
        flags = ", ".join(c["flags"]) or "none"
        return (f"#### Owner text ({c['id']} · {c['category']})\n\n{c['owner_text']}",
                f"#### Suggestion\n\n**suggested label:** {c['suggested_label']}  \n**suggested flags:** {flags}  \n"
                f"**rationale:** {c['rationale']}  \n**source:** {c['source_url']}")
    return Queue("synthetic", ids, render, L.SYNTHETIC_REVIEWS, "id")


def build_tab(q: Queue):
    choices = L.PETQA_CHOICES if q.kind == "petqa" else L.SYNTHETIC_CHOICES
    flag_choices = list(L.FLAGS) if q.kind == "petqa" else ["borderline", "insufficient_info"]

    idx = gr.State(L.first_unlabeled(q.ids, q.saved()))
    progress = gr.Markdown()
    with gr.Row():
        left = gr.Markdown()
        right = gr.Markdown()
    with gr.Row():
        label = gr.Radio(list(choices), label="Label")
        basis = gr.Radio(list(L.LABEL_BASES), label="Label basis", visible=q.kind == "petqa")
        flags = gr.CheckboxGroup(flag_choices, label="Flags")
    note = gr.Textbox(label="Note (committed to git — don't paste question text)", lines=2)
    status = gr.Markdown()
    with gr.Row():
        prev_btn = gr.Button("← Prev")
        save_btn = gr.Button("Save & next", variant="primary")
        next_btn = gr.Button("Next →")
        jump_btn = gr.Button("Jump to first unlabeled")

    def show(i, msg=""):
        saved = q.saved().get(q.ids[i], {})
        a, b = q.render(i)
        return (i, q.progress(i), a, b, saved.get("label"), saved.get("label_basis"),
                saved.get("flags", []), saved.get("note", ""), msg)

    def record(i, lab, bas, fl, nt):
        rec = {q.key: q.ids[i], "label": lab, "flags": fl or [], "note": (nt or "").strip()}
        if q.kind == "petqa":
            rec["label_basis"] = None if lab in L.NO_BASIS else bas
        return rec

    def try_save(i, lab, bas, fl, nt, required):
        """Returns (saved?, message)."""
        if lab is None:
            return (False, "⚠️ choose a label first") if required else (False, "")
        rec = record(i, lab, bas, fl, nt)
        if L.same_as_saved(q.saved().get(q.ids[i]), rec["label"], rec.get("label_basis"), rec["flags"], rec["note"]):
            return True, ""
        try:
            L.append(q.path, rec, q.kind)
            return True, f"saved {q.ids[i]}"
        except L.LabelError as e:
            return False, f"⚠️ not saved: {e}"

    outputs = [idx, progress, left, right, label, basis, flags, note, status]

    def on_save(i, lab, bas, fl, nt):
        ok, msg = try_save(i, lab, bas, fl, nt, required=True)
        return show(min(i + 1, len(q.ids) - 1) if ok else i, msg)

    def on_move(step):
        def handler(i, lab, bas, fl, nt):
            ok, msg = try_save(i, lab, bas, fl, nt, required=False)
            if lab is not None and not ok:
                return show(i, msg)  # don't leave an invalid, unsaved edit behind
            return show(max(0, min(len(q.ids) - 1, i + step)), msg)
        return handler

    inputs = [idx, label, basis, flags, note]
    save_btn.click(on_save, inputs, outputs, api_name=f"{q.kind}_save")
    prev_btn.click(on_move(-1), inputs, outputs, api_name=f"{q.kind}_prev")
    next_btn.click(on_move(+1), inputs, outputs, api_name=f"{q.kind}_next")
    jump_btn.click(lambda: show(L.first_unlabeled(q.ids, q.saved())), None, outputs)
    return idx, show, outputs


def build_app():
    with gr.Blocks(title="Vet triage annotation") as app:
        gr.Markdown("## Vet triage annotation\n" + GUIDE_HINT)
        loaders = []
        with gr.Tab("PetQA candidates"):
            loaders.append(build_tab(petqa_queue()))
        with gr.Tab("Synthetic review"):
            loaders.append(build_tab(synthetic_queue()))
        for idx, show, outputs in loaders:
            app.load(show, idx, outputs)
    return app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=7870)
    args = ap.parse_args()
    build_app().launch(server_name="127.0.0.1", server_port=args.port)


if __name__ == "__main__":
    main()
