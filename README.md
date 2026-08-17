# Prompt Accelerator

A reusable prompt library with an evaluation harness that scores every output, running entirely on local open-weight models. Zero cost by construction: no API key, no billing, no external calls.

Built as a portfolio project covering reusable prompt libraries, templates, and AI-enabled documentation, testing, and defect analysis.

## What it does

Three prompt tasks, each versioned and measured:

- req_to_testcases: a software requirement becomes structured JSON test cases.
- doc_from_change: a change description becomes a structured documentation draft.
- defect_triage: a bug report becomes a structured triage record.

Every output is scored two ways:

1. Deterministic checks (pure code, free, repeatable): valid JSON, required keys, minimum count, edge-case coverage, controlled vocabulary.
2. Local model judge (free): rates coverage and clarity 1 to 5, run 3 times per case to expose variance.

Results are written to a dated CSV, one row per case, with every individual check and the judge mean and spread.

## Findings from the full run (44 cases, 2 models, 0.00 cost)

- Prompt engineering, measured. The test-case prompt went from 0% valid JSON (v1) to 100% valid JSON and 94% overall deterministic pass (v2). Same model, only the prompt changed.
- The local judge under-discriminates. It scored 43 of 44 outputs at 4.0 out of 5, including one output that failed 3 of its 5 deterministic checks. The deterministic layer caught it; the judge did not.
- Model choice by evidence. llama3.1:8b and qwen2.5:7b tied on quality (0.97 deterministic pass, about 4.0 judge). qwen2.5:7b was 38% faster (37.8s vs 60.7s per case), so it wins for a local deployment.

See `results/comparison.md` for the table and `GOVERNANCE.md` for the governance note.

## Setup (all free)

Windows, 16 GB RAM. Install Ollama from https://ollama.com, then:

```
ollama pull llama3.1:8b
ollama pull qwen2.5:7b
pip install -r requirements.txt
```

## Run

```
python src/validate_checks_offline.py                 # proves the scoring works, no model needed
python src/run_eval_v2.py --config config_v2.yaml     # full run across both models
python src/build_comparison.py --results results/results_v2.csv   # build the comparison table
```

`config_v2.yaml` sets `num_gpu: 0` to run on CPU, because CUDA was unavailable on the build machine. Remove that line to use a working GPU.

## Layout

```
prompts/                        versioned prompt templates (v1 and v2)
data/                           synthetic reference sets, one per task
src/                            checks.py, run_eval_v2.py, validate_checks_offline.py, build_comparison.py
results/                        results_v2.csv, comparison.md
config_v2.yaml                  the library: models, judge, tasks, run settings
GOVERNANCE.md                   adoption, versioning, EU AI Act and NIST touchpoints
medium_prompt_accelerator.md    the write-up
```

## Cost and data residency

0.00, fully local. The harness talks only to a local Ollama server. No data leaves the machine.

## Owner

Aneesh Kumar. Portfolio: https://aneeshk-ds.github.io
