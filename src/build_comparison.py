"""
build_comparison.py - turn a results CSV from run_eval_v2.py into a model
comparison. Pure standard library. No model, no network.

Groups rows by model and task, and reports mean deterministic pass rate, mean
judge score, mean judge spread, mean latency, and case count. Then a per-model
roll-up. Writes a Markdown summary next to the results file and prints it.

Run:
    python src/build_comparison.py --results results/results_v2.csv
"""

import argparse
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 2) if xs else None


def load_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def aggregate(rows, group_cols):
    groups = {}
    for r in rows:
        key = tuple(r.get(c, "") for c in group_cols)
        groups.setdefault(key, []).append(r)
    out = []
    for key, rs in groups.items():
        rec = {c: v for c, v in zip(group_cols, key)}
        rec["cases"] = len(rs)
        rec["det_pass_avg"] = mean([fnum(r.get("det_pass_rate")) for r in rs])
        rec["judge_avg"] = mean([fnum(r.get("judge_mean")) for r in rs])
        rec["judge_spread_avg"] = mean([fnum(r.get("judge_spread")) for r in rs])
        rec["latency_avg_s"] = mean([fnum(r.get("latency_s")) for r in rs])
        out.append(rec)
    return out


def md_table(rows, cols, headers):
    lines = ["| " + " | ".join(headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=str(ROOT / "results/results_v2.csv"))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    rows = load_rows(args.results)
    if not rows:
        print(f"no rows in {args.results}")
        return

    by_model_task = sorted(aggregate(rows, ("model", "task")), key=lambda r: (r["model"], r["task"]))
    by_model = sorted(aggregate(rows, ("model",)), key=lambda r: r["model"])

    per_mt = md_table(
        by_model_task,
        ["model", "task", "cases", "det_pass_avg", "judge_avg", "judge_spread_avg", "latency_avg_s"],
        ["model", "task", "cases", "det pass avg", "judge avg", "judge spread avg", "latency avg (s)"],
    )
    per_m = md_table(
        by_model,
        ["model", "cases", "det_pass_avg", "judge_avg", "judge_spread_avg", "latency_avg_s"],
        ["model", "cases", "det pass avg", "judge avg", "judge spread avg", "latency avg (s)"],
    )

    doc = [
        "# Model comparison",
        "",
        f"Source: {Path(args.results).name}. Rows: {len(rows)}. All local, cost 0.00, full data residency.",
        "",
        "## By model and task",
        "",
        per_mt,
        "",
        "## By model",
        "",
        per_m,
        "",
    ]
    text = "\n".join(doc)
    print(text)

    out = args.out or str(Path(args.results).with_name("comparison.md"))
    Path(out).write_text(text, encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
