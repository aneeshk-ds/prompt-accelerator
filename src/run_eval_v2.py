"""
run_eval_v2.py - multi-task evaluation harness (zero cost, local-first).

Evolution of src/run_eval.py. Differences:
  1. Runs a LIBRARY of prompt templates, not one. Each task in the config has its
     own template, its own reference set, and its own deterministic check.
  2. Deterministic checks live in checks.py (pure standard library), so they can
     be validated offline with no model (see validate_checks_offline.py).
  3. The output CSV carries a "task" column, so results across the whole library
     sit in one comparable table.
  4. Results stream to disk after every case, so a stopped or crashed run keeps
     everything done so far.
  5. Runtime controls in the config: num_gpu (0 forces CPU only, the reliable path
     when the GPU driver crashes CUDA), request_timeout, max_cases_per_task for a
     fast smoke run, and save_raw to dump each raw model response for inspection.

No API key. No billing. Talks only to a local Ollama server at localhost:11434.

Run:
    python src/run_eval_v2.py --config config_v2.yaml
    python src/run_eval_v2.py --config config_cpu_quick.yaml   # short CPU run
"""

import argparse
import json
import re
import statistics
import time
from pathlib import Path

import requests
import yaml

from checks import extract_json, run_checks

ROOT = Path(__file__).resolve().parents[1]


# -----------------------------------------------------------------------------
# config + io
# -----------------------------------------------------------------------------
def load_config(path):
    with open(path) as f:
        return yaml.safe_load(f)


def load_reference_set(path):
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_prompt(path):
    return Path(path).read_text()


# -----------------------------------------------------------------------------
# local model call (Ollama)
# -----------------------------------------------------------------------------
def call_ollama(base_url, model, prompt, timeout=180, options=None):
    """Single non-streaming completion from a local Ollama model.

    options is passed straight to Ollama, e.g. {"num_gpu": 0} to force CPU.
    """
    payload = {"model": model, "prompt": prompt, "stream": False}
    if options:
        payload["options"] = options
    t0 = time.time()
    resp = requests.post(f"{base_url}/api/generate", json=payload, timeout=timeout)
    resp.raise_for_status()
    latency = time.time() - t0
    return resp.json().get("response", ""), latency


# -----------------------------------------------------------------------------
# local judge (subjective quality, noisy so run N times)
# -----------------------------------------------------------------------------
JUDGE_PROMPT = """You are grading the OUTPUT a model produced for a TASK.
Rate ONLY on a 1 to 5 integer scale for overall coverage and clarity.
5 = thorough, clear, complete for the task. 1 = missing or unusable.
Reply with a single integer and nothing else.

TASK: {task}

INPUT:
{input}

OUTPUT:
{output}

Score (1-5):"""


def judge_once(base_url, judge_model, task, input_text, output_text, timeout=180, options=None):
    prompt = JUDGE_PROMPT.format(task=task, input=input_text, output=output_text)
    text, _ = call_ollama(base_url, judge_model, prompt, timeout=timeout, options=options)
    m = re.search(r"[1-5]", text)
    return int(m.group(0)) if m else None


def judge_scores(base_url, judge_model, task, input_text, output_text, runs, timeout=180, options=None):
    scores = []
    for _ in range(runs):
        s = judge_once(base_url, judge_model, task, input_text, output_text, timeout=timeout, options=options)
        if s is not None:
            scores.append(s)
    if not scores:
        return None, None
    mean = round(statistics.mean(scores), 2)
    spread = round(statistics.pstdev(scores), 2) if len(scores) > 1 else 0.0
    return mean, spread


def input_field(case):
    """The human-readable input for a case, used in the judge prompt."""
    for key in ("requirement", "change_description", "bug_report"):
        if key in case:
            return case[key]
    return json.dumps(case)


def safe_name(*parts):
    """Filesystem-safe name (Windows rejects ':' etc.) for raw-output dumps."""
    name = "__".join(str(p) for p in parts)
    for ch in ':/\\<>"|?*':
        name = name.replace(ch, "-")
    return name


# -----------------------------------------------------------------------------
# main
# -----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "config_v2.yaml"))
    args = ap.parse_args()

    cfg = load_config(args.config)
    base_url = cfg.get("ollama_url", "http://localhost:11434")
    runs = int(cfg.get("runs_per_case", 3))
    judge = cfg["judge"]["name"]
    timeout = int(cfg.get("request_timeout", 180))
    max_cases = cfg.get("max_cases_per_task")  # None means use every case
    save_raw = bool(cfg.get("save_raw", False))

    # Ollama runtime options. num_gpu: 0 forces CPU only, which is the reliable
    # path when the GPU driver crashes CUDA. Delete num_gpu from the config once
    # the GPU works to let Ollama use it again.
    options = {}
    if cfg.get("num_gpu") is not None:
        options["num_gpu"] = int(cfg["num_gpu"])
    options = options or None

    out_path = ROOT / cfg.get("output", "results/results_v2.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    raw_dir = out_path.parent / "raw"
    if save_raw:
        raw_dir.mkdir(parents=True, exist_ok=True)

    tasks = cfg["tasks"]

    hardware = "CPU (num_gpu=0)" if options and options.get("num_gpu") == 0 else "default (GPU if available)"
    print(f"hardware: {hardware}  timeout: {timeout}s  runs_per_case: {runs}"
          + (f"  max_cases_per_task: {max_cases}" if max_cases else "")
          + ("  save_raw: on" if save_raw else ""))

    # Fixed, stable CSV columns. The check columns are the union across all three
    # task types, so the header is written once and stays consistent even though
    # each task fills a different subset. Rows stream to disk as they complete.
    fixed_cols = ["task", "model", "case_id", "latency_s", "det_pass_rate", "judge_mean", "judge_spread"]
    check_cols = [
        "valid_json", "is_nonempty_array", "min_count_met", "required_keys",
        "has_edge_case", "covers_required_sections", "has_detail_section",
        "nonempty_bodies", "severity_in_enum", "priority_in_enum",
    ]
    fieldnames = fixed_cols + check_cols

    import csv
    written = 0
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        f.flush()

        for model_cfg in cfg["models"]:
            model = model_cfg["name"]
            print(f"\n=== model: {model} ===")
            for task in tasks:
                task_name = task["name"]
                template = load_prompt(ROOT / task["prompt"])
                dataset = load_reference_set(ROOT / task["data"])
                if max_cases:
                    dataset = dataset[:int(max_cases)]
                check_name = task["check"]
                print(f"  -- task: {task_name} ({len(dataset)} cases, check={check_name}) --")

                for case in dataset:
                    try:
                        prompt = template.format(**case)
                    except KeyError as e:
                        print(f"    case {case.get('id')}: template needs field {e} not in case. skipped.")
                        continue
                    try:
                        output_text, latency = call_ollama(base_url, model, prompt, timeout=timeout, options=options)
                    except requests.RequestException as e:
                        print(f"    case {case.get('id')}: call failed ({e}). Is Ollama running?")
                        continue

                    if save_raw:
                        fname = safe_name(task_name, model, case.get("id")) + ".txt"
                        (raw_dir / fname).write_text(output_text, encoding="utf-8")

                    parsed = extract_json(output_text)
                    checks = run_checks(check_name, parsed, case)
                    det_pass = round(sum(1 for v in checks.values() if v) / len(checks), 2)
                    # The judge is a second model call and can fail on its own. A judge
                    # failure must not kill the run: the deterministic checks above stand
                    # on their own, so we record the judge as blank and keep going.
                    try:
                        q_mean, q_spread = judge_scores(
                            base_url, judge, task_name, input_field(case), output_text, runs,
                            timeout=timeout, options=options,
                        )
                    except requests.RequestException as e:
                        print(f"    case {case.get('id')}: judge call failed ({e}). recording judge as blank.")
                        q_mean, q_spread = None, None

                    print(f"    case {case.get('id')}: det={det_pass}  judge={q_mean} (+/-{q_spread})  {latency:.1f}s")
                    row = {
                        "task": task_name,
                        "model": model,
                        "case_id": case.get("id"),
                        "latency_s": round(latency, 2),
                        "det_pass_rate": det_pass,
                        "judge_mean": q_mean,
                        "judge_spread": q_spread,
                    }
                    for k, v in checks.items():
                        row[k] = v
                    writer.writerow({k: row.get(k, "") for k in fieldnames})
                    f.flush()
                    written += 1

    if written:
        print(f"\nwrote {written} rows to {out_path}")
    else:
        print("\nno rows written. check that Ollama is running and models are pulled.")


if __name__ == "__main__":
    main()
