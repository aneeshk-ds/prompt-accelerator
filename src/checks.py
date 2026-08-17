"""
checks.py - deterministic, zero-cost, repeatable output checks for the
Prompt Accelerator library.

Pure standard library. No model, no network, no third-party imports. Each task
type has a check function that takes (parsed, case) and returns a dict of named
boolean checks. `parsed` is the JSON already pulled from the model output, or
None if extraction failed. `case` is the reference-set row.

Keeping these pure and dependency-free is deliberate: it lets the checks be
validated offline (see validate_checks_offline.py) with no Ollama running, which
is how we prove the eval layer discriminates before spending time on a full run.
"""

import json

SEVERITY_ALLOWED = {"blocker", "critical", "major", "minor", "trivial"}
PRIORITY_ALLOWED = {"p1", "p2", "p3", "p4"}
DOC_SECTIONS_REQUIRED = {"summary", "errors", "validation"}
DOC_SECTIONS_ONE_OF = {"usage", "details"}


def extract_json(text):
    """Pull the first JSON array out of a model response, tolerating prose.

    Scans each '[' in the text and uses raw_decode, which parses the first valid
    JSON value starting there and ignores any trailing prose. This tolerates a
    preamble before the array and commentary after it, and returns the first '['
    that begins a valid JSON list. More robust than a greedy bracket regex, which
    could latch onto a stray '[' in the model's prose.
    """
    if text is None:
        return None
    decoder = json.JSONDecoder()
    start = text.find("[")
    while start != -1:
        try:
            value, _ = decoder.raw_decode(text[start:])
            if isinstance(value, list):
                return value
        except json.JSONDecodeError:
            pass
        start = text.find("[", start + 1)
    return None


def _base_array_checks(parsed, min_count):
    """Checks every task shares: valid JSON array, nonempty, minimum count."""
    is_list = isinstance(parsed, list)
    return {
        "valid_json": parsed is not None,
        "is_nonempty_array": is_list and len(parsed) > 0,
        "min_count_met": is_list and len(parsed) >= min_count,
    }


def check_testcases(parsed, case):
    """Test-case generation: structure plus at least one negative/edge case."""
    required = case.get("expected_fields", ["id", "title", "steps", "expected_result", "type"])
    min_cases = case.get("min_cases", 3)
    checks = _base_array_checks(parsed, min_cases)
    if checks["is_nonempty_array"]:
        checks["required_keys"] = all(
            isinstance(tc, dict) and all(k in tc for k in required) for tc in parsed
        )
        types = {str(tc.get("type", "")).lower() for tc in parsed if isinstance(tc, dict)}
        checks["has_edge_case"] = bool(types & {"negative", "edge", "boundary", "error"})
    else:
        checks["required_keys"] = False
        checks["has_edge_case"] = False
    return checks


def check_doc(parsed, case):
    """Documentation draft: structure plus coverage of the governance sections."""
    required = case.get("expected_fields", ["section", "heading", "body"])
    min_sections = case.get("min_sections", 4)
    checks = _base_array_checks(parsed, min_sections)
    if checks["is_nonempty_array"]:
        checks["required_keys"] = all(
            isinstance(s, dict) and all(k in s for k in required) for s in parsed
        )
        sections = {str(s.get("section", "")).lower() for s in parsed if isinstance(s, dict)}
        checks["covers_required_sections"] = DOC_SECTIONS_REQUIRED.issubset(sections)
        checks["has_detail_section"] = bool(sections & DOC_SECTIONS_ONE_OF)
        checks["nonempty_bodies"] = all(
            isinstance(s, dict) and str(s.get("body", "")).strip() != "" for s in parsed
        )
    else:
        checks["required_keys"] = False
        checks["covers_required_sections"] = False
        checks["has_detail_section"] = False
        checks["nonempty_bodies"] = False
    return checks


def check_triage(parsed, case):
    """Defect triage: structure plus controlled severity and priority vocab."""
    required = case.get("expected_fields", [
        "id", "summary", "severity", "priority", "component",
        "repro_steps", "root_cause_hypothesis", "suggested_fix",
    ])
    min_defects = case.get("min_defects", 1)
    checks = _base_array_checks(parsed, min_defects)
    if checks["is_nonempty_array"]:
        checks["required_keys"] = all(
            isinstance(d, dict) and all(k in d for k in required) for d in parsed
        )
        severities = {str(d.get("severity", "")).lower() for d in parsed if isinstance(d, dict)}
        priorities = {str(d.get("priority", "")).lower() for d in parsed if isinstance(d, dict)}
        checks["severity_in_enum"] = len(severities) > 0 and severities.issubset(SEVERITY_ALLOWED)
        checks["priority_in_enum"] = len(priorities) > 0 and priorities.issubset(PRIORITY_ALLOWED)
    else:
        checks["required_keys"] = False
        checks["severity_in_enum"] = False
        checks["priority_in_enum"] = False
    return checks


REGISTRY = {
    "testcases": check_testcases,
    "doc": check_doc,
    "triage": check_triage,
}


def run_checks(check_name, parsed, case):
    """Dispatch to the named check function. Raises KeyError on unknown task."""
    return REGISTRY[check_name](parsed, case)
