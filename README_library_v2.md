# Prompt Library v2, staged expansion

This folder is Phase 01 continued. The prompt library grows from 1 template to 3, and the harness grows from 1 task to a task registry that scores all 3 in one run. Everything here is additive. No file in `prompts/`, `data/`, `src/`, or `config.yaml` at the project root was changed.

Why this sits in `outputs/` and not in the source tree yet: your rules treat source files as read-only and require confirmation before any change to an existing file. So the expansion stages here until you approve moving it in. The last section lists the exact wire-in steps.

## What was added

Three tasks, each a governed unit: 1 versioned prompt, 1 synthetic reference set, 1 deterministic check function.

| Task | Prompt | Reference set | Input to output |
|---|---|---|---|
| req_to_testcases | prompts/req_to_testcases_v1.txt | data/reference_testcases.jsonl (10 cases) | a requirement to JSON test cases |
| doc_from_change | prompts/doc_from_change_v1.txt | data/reference_docs.jsonl (6 cases) | a change description to a structured documentation draft |
| defect_triage | prompts/defect_triage_v1.txt | data/reference_triage.jsonl (6 cases) | a raw bug report to a structured triage record |

The first task is a copy of your existing v1 template and reference set, unchanged, so this folder runs as 1 self-contained unit. Total reference cases: 22.

## How each task is measured

Deterministic checks, free and repeatable, in `src/checks.py`:

- req_to_testcases: valid JSON array, nonempty, minimum count, required keys, at least 1 negative or edge case.
- doc_from_change: valid JSON array, nonempty, minimum count, required keys, covers the summary, errors, and validation sections, has a usage or details section, no empty bodies.
- defect_triage: valid JSON array, nonempty, minimum count, required keys, severity within the allowed set, priority within the allowed set.

Local judge, free, run 3 times per case for variance: a local model rates coverage and clarity 1 to 5. The judge prompt is now task-aware, so the same judge grades all 3 tasks.

## Proven without a model run

`src/validate_checks_offline.py` feeds hand-crafted good and bad outputs through every check with no Ollama running. It confirms the checks pass good outputs and fail bad ones. This is the same discrimination the Phase 00 sandbox run showed, now covering all 3 tasks, and it runs anywhere in seconds because it imports only `checks.py` (standard library).

Result on 2026-07-28: 7 of 7 fixtures behaved as expected. Every good output passed all checks, every bad output failed at least 1. Exit code 0. The harness also compiled clean, and all 22 reference cases rendered through their templates with no missing field and no stray brace.

This is a logic proof, not a model-quality result. It shows the scoring layer is correct. It does not tell you how well llama3.1:8b or qwen2.5:7b write. That needs the run below on your machine.

## How this maps to req 356460

The Deloitte AI Prompt Engineer posting names reusable prompt libraries, templates, delivery accelerators, and AI-enabled documentation, testing, and defect analysis. The 3 tasks cover testing (test-case generation), documentation (documentation draft), and defect analysis (triage), each versioned and measured. Domain-neutral by default. The thin tax-ERP framing goes on top later, per PROJECT.md.

## Run it on your Windows machine, cost 0.00

From inside this folder:

```
cd outputs\library_v2
python src\validate_checks_offline.py
python src\run_eval_v2.py --config config_v2.yaml
```

Line 1 needs Python only. It reprints the offline proof above on your machine.
Line 2 needs Ollama running with `llama3.1:8b` and `qwen2.5:7b` pulled, exactly like `config.yaml` at the root. Results land in `outputs\library_v2\results\results_v2.csv`, with a `task` column so all 3 tasks sit in 1 table.

Expected run size: 22 cases times 2 models is 44 generations, plus 3 judge calls each, so about 176 local calls. On a 16 GB machine with 8B models this can take a while. To smoke test first, cut each reference set to 1 or 2 lines, confirm the CSV looks right, then run the full set.

## Wire-in steps, only on your OK, because these touch source files

When you want this to become the real project structure, the changes are:

1. Copy the 2 new prompts into `prompts\` at the root.
2. Copy the 2 new reference sets into `data\` at the root.
3. Copy `src\checks.py` into `src\` at the root.
4. Add `src\run_eval_v2.py` into `src\`, or replace `run_eval.py` after you compare the two.
5. Add the `tasks:` block to `config.yaml`, or keep `config_v2.yaml` as a second config.

None of these delete anything. Step 4 is the only one that could replace an existing file, and only if you choose it. I will not run any of these without your explicit confirmation.
