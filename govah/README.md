# Govah

IE-focused system for the Govah two-step proposal (**offline / non-cloud-LLM by default**):

1. **Step 1** — evidence about a CS professor/course from student reviews (Ostadio + Telegram), aligned to the official faculty roster
2. **Step 2** — career alignment via learned + structured skills from JobVision ads

**Core IE is supervised ML**, not keyword if/else:

- Reviews: sentence-level **TF-IDF (word+char) + LinearSVC** multi-label aspect + polarity classifiers (weak silver labels + gold)
- Jobs: **CRF BIO** skill span tagger trained with distant supervision from `skills[]` aligned into job text
- Heuristics remain only as silver-label generators / fallback if model files are missing
- Optional cloud LLM path exists behind `build --llm` + API key but is unused by default

> Package version: `0.2.0`. Handoff docs live in the repo root `docs/` folder; start with `../docs/HANDOFF.md`.

## Layout

```
govah/                 # this directory (Python project root)
  govah/               # package: data, ie, ml, online, api, cli
  artifacts/           # models/ + precomputed/ + metrics.json
  eval/                # gold_samples.json, skill_gold_samples.json, datasets/, run_eval.py, baseline_v0.2.0.json
  tests/               # pytest suite (36 tests)
  requirements.txt     # runtime + test dependencies (loose lower bounds)
  requirements.lock    # tested pinned versions (snapshot from the handoff environment)
../govah_data/         # scraped raw data + collection scripts
../docs/               # handoff documentation, architecture, data, eval, roadmap
```

## Setup

```bash
# from repo root (no make required)
bash scripts/setup.sh
source .venv/bin/activate
```

Or manually:

```bash
cd govah
python -m pip install -r requirements.txt
```

## Train IE models (CPU-friendly, deterministic)

```bash
python -m govah.cli.main train
# or: python -m govah.ml.train_all
```

Writes:

- `artifacts/models/review_ie.joblib`
- `artifacts/models/skill_crf.joblib`
- `artifacts/models/train_metrics.json`
- `eval/datasets/*` train/val/test/silver splits + `review_split_manifest.json`

## Build (uses trained models by default)

```bash
python -m govah.cli.main build
# force heuristics only:
python -m govah.cli.main build --no-ml
# cap jobs for a quick smoke run:
python -m govah.cli.main build --job-limit 10
```

## CLI

```bash
python -m govah.cli.main step1 "قوامی"
python -m govah.cli.main step2 "بک"
python -m govah.cli.main conflicts "ناوی"
python -m govah.cli.main rank backend
python -m govah.cli.main coverage
python -m govah.cli.main serve
```

## Tests & eval

```bash
python -m pytest -q
python eval/run_eval.py
```

Model-path tests skip only if artifacts are missing. After one local `train`, artifacts work offline.

Eval reports `ml_pure`, `hybrid` and `heuristic` separately on the held-out test split (`eval/datasets/review_test.jsonl`) and writes `eval/eval_report.json` + `artifacts/metrics.json`. See `../docs/EVAL.md` for definitions and baseline numbers, and `../docs/HANDOFF.md` for status, known issues and next priorities.

## Why not only heuristics?

Regex cue lists are weak IE: they fire on keywords without learning decision boundaries, miss paraphrase, and over-produce neutral claims. The ML path learns from silver + gold sentence units and is evaluated with F1/accuracy on held-out gold. Note that on the current tiny test set the heuristic still beats `ml_pure` on aspect micro-F1 (0.7568 vs 0.7013) while trailing on polarity macro-F1 (0.4468 vs 0.5852); growing the gold set is the top priority (see `../docs/ROADMAP.md`).
