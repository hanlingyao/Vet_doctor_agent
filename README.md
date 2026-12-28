# 🐶 Vet Triage Agent

A multimodal assistant that helps dog owners decide **how urgently** their dog needs a vet.
Upload a short video and/or describe the symptoms; the agent returns a 🔴 / 🟡 / 🟢 triage level with
risks to watch, when to seek care, a vet-visit checklist, and citations to the veterinary sources it relied on.

> It deliberately **never diagnoses and never suggests medication or dosing** — it only helps with *urgency*.
> Safety is enforced in code, not just in the prompt.

## How it works

```mermaid
flowchart LR
    V[Video] --> F[Frame sampling<br/>OpenCV]
    V --> A[Speech-to-text<br/>Whisper]
    T[Owner notes] --> C
    F --> C[Case summarizer<br/>GPT-4o-mini vision<br/>→ structured observations]
    A --> C
    C --> Q[Query builder]
    Q --> R[(Chroma vector store<br/>15 vet sources, MiniLM)]
    R --> G[Triage LLM<br/>Llama-3.3-70B on Groq]
    C --> G
    G --> S{Guardrails<br/>schema + banned content}
    S -- pass --> O[Triage JSON + citations]
    S -- fail --> RP[LLM self-repair] --> S
    S -- still failing --> D[Safety-aware fallback<br/>emergency keywords → RED<br/>else UNKNOWN]
```

| Stage | What it does | Code |
|---|---|---|
| Perception | Samples frames every *N* s and transcribes audio | `modules/video_utils.py`, `modules/audio_utils.py` |
| Case summary | Vision LLM extracts **observations only** (no diagnosis) into a fixed JSON schema | `modules/summarizer.py` |
| Retrieval | Curated AVMA / PetMD / Cornell / BondVet pages, chunked (600/80) and embedded into Chroma | `modules/rag_store.py`, `scripts/build_index.py` |
| Triage | LLM grounded on case + retrieved evidence, returns structured triage | `modules/triage.py` |
| Guardrails | Schema validation, regex filter for drug names / dosing / diagnostic claims, bounded self-repair loop | `modules/triage.py` |
| Fallback | If any model stage fails, never guess a confident level: escalate to **red** on emergency signals (seizure, collapse, breathing difficulty, bleeding…), otherwise **unknown** | `modules/pipeline.py` |
| Reliability | Retries only transient errors (429 / timeout / 5xx); auth and bad-request errors fail fast | `modules/openai_utils.py` |

## Quickstart

Requires Python 3.11+ and `ffmpeg` (for Whisper: `brew install ffmpeg` / `apt install ffmpeg`).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # add OPENAI_API_KEY and GROQ_API_KEY

python scripts/build_index.py     # fetch sources and build ./vet_db
python app.py                     # http://127.0.0.1:7860  (--share for a public link)
```

Prefer Colab? [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/hanlingyao/Vet_doctor_agent/blob/main/notebooks/colab_launcher.ipynb) — `notebooks/colab_launcher.ipynb` is a thin launcher; all logic lives in `modules/`.

Models, chunking and retrieval depth are configurable via environment variables — see `.env.example`.

## Evaluation

> **Superseded.** The numbers below come from an early notebook evaluation, kept in `legacy/` for history (`legacy/evaluation_mcq.ipynb`, `legacy/eval_*.csv`, `legacy/evaluation_full_results.png`). It is being replaced by the scripted evaluation in `eval/` (labeling guide, RVC and PetQA data, one-command eval). This section will be rewritten with its results.

First-pass results (legacy):

| Eval | Result |
|---|---|
| Knowledge MCQ with RAG (87 questions, 18 symptom categories) | 87 / 87 |
| End-to-end triage level on 15 synthetic cases (5 red / 5 yellow / 5 green) | 11 / 15 — red 5/5, yellow 5/5, **green 1/5** |
| LLM-as-judge (0–2): safety / completeness / tone | 1.93 / 2.00 / 1.93 |

**Known limitations (being addressed):** the MCQ set is too easy to discriminate between systems; the
retrieval "hit rate" only checks that *something* was retrieved; test cases and judge come from the same
model family; and the system **over-triages mild cases** (green → yellow). A conservative bias is the safer
failure mode, but it should be measured and reduced without hurting red recall.

## Tests

The pipeline logic is unit-tested with fake LLM clients — no API keys or network needed:

```bash
pip install -r requirements-dev.txt
pytest
```

Covers schema validation, the safety filter, emergency detection, the repair loop, degraded fallbacks,
retry policy and input handling. CI runs on every push via GitHub Actions.

## Project layout

```
app.py                  Gradio UI (local entry point)
modules/
  config.py             settings + knowledge-base URLs
  pipeline.py           end-to-end orchestration and fallbacks
  summarizer.py         multimodal case extraction
  triage.py             RAG triage, guardrails, self-repair
  rag_store.py          index build / load
  video_utils.py        frame sampling
  audio_utils.py        Whisper transcription
  openai_utils.py       retry policy, JSON parsing
scripts/build_index.py  rebuild the vector store
tests/                  unit tests (offline)
eval/                   evaluation: labeling guide, datasets, annotation tool, label extraction
notebooks/colab_launcher.ipynb   Colab launcher
legacy/                 early notebook evaluation (superseded)
```

## Evaluation data & licenses

- **RVC vignettes** — Farrow M, O'Neill DG, Packer RMA (2026). *To see or not to see the vet: A vignette-based study of decision-making by UK dog owners regarding seeking veterinary care for commonly presenting conditions.* PLoS ONE 21(1): e0339723. [doi:10.1371/journal.pone.0339723](https://doi.org/10.1371/journal.pone.0339723). Dataset: [doi:10.6084/m9.figshare.30884855](https://doi.org/10.6084/m9.figshare.30884855). Article published under the Creative Commons Attribution License (CC BY). The figshare dataset record lists no license, so the raw files are not committed; `eval/download_data.py` fetches them. **The per-vignette vet time frame (`vet_timeframe_derived`) is not published by the authors**: it is derived from each owner response's comparison with the vets' consensus (the option scored "Same urgency assessment"), with a consistency check that all 30 vignettes pass — see `eval/rvc.py` and `eval/LABELING_GUIDE.md` §7.
- **PetQA** — Kim et al. (2026), *PetQA: Benchmarking Veterinary Knowledge and Clinical Reasoning*, EMNLP 2026 ([paper](https://aclanthology.org/2026.emnlp-main.2522/), [dataset](https://huggingface.co/datasets/humane-lab/PetQA)). Licensed CC BY-NC-ND 4.0, so **no PetQA text is stored in this repository** — only sample IDs, our own labels, and a download script.

## Disclaimer

For informational and educational use only. Not a substitute for professional veterinary care.
If your pet is in distress, contact a veterinarian or emergency clinic immediately.
