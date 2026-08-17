"""
validate_checks_offline.py - proves the deterministic eval layer works with no
model and no network.

It feeds hand-crafted good and bad outputs through each task's checks and
confirms the checks pass the good ones and fail the bad ones. This is the same
discrimination the Phase 00 sandbox run showed, now covering all 3 tasks, and it
runs anywhere in seconds because it imports only checks.py (standard library).

Run:
    python src/validate_checks_offline.py

Every row should print PASS. Exit code 0 means the eval layer discriminates.
"""

import json
import sys

from checks import extract_json, run_checks

# (check_name, case, raw_model_output, expect_all_checks_pass)
FIXTURES = [
    # testcases: good (2 cases, one negative) ---------------------------------
    (
        "testcases",
        {"min_cases": 2, "expected_fields": ["id", "title", "steps", "expected_result", "type"]},
        json.dumps([
            {"id": "TC-01", "title": "valid login", "steps": ["enter creds", "submit"],
             "expected_result": "user is signed in", "type": "positive"},
            {"id": "TC-02", "title": "wrong password", "steps": ["enter bad password", "submit"],
             "expected_result": "generic error, no field revealed", "type": "negative"},
        ]),
        True,
    ),
    # testcases: bad (prose, not JSON) ---------------------------------------
    (
        "testcases",
        {"min_cases": 2},
        "Sure, here are some test cases: 1) log in 2) fail the login",
        False,
    ),
    # testcases: bad (one case, missing keys, no edge) -----------------------
    (
        "testcases",
        {"min_cases": 2},
        json.dumps([{"id": "TC-01", "title": "only positive", "type": "positive"}]),
        False,
    ),
    # doc: good (4 sections, covers summary/errors/validation + usage) --------
    (
        "doc",
        {"min_sections": 4},
        json.dumps([
            {"section": "summary", "heading": "What changed", "body": "Dark mode was added to settings."},
            {"section": "usage", "heading": "How to use it", "body": "Open settings and toggle dark mode."},
            {"section": "errors", "heading": "If it fails", "body": "The theme stays as it was and a short notice appears."},
            {"section": "validation", "heading": "How to verify", "body": "Toggle the switch and reload the page."},
        ]),
        True,
    ),
    # doc: bad (missing errors and validation, under min count) ---------------
    (
        "doc",
        {"min_sections": 4},
        json.dumps([
            {"section": "summary", "heading": "What changed", "body": "Dark mode was added."},
            {"section": "usage", "heading": "How to use it", "body": "Toggle it in settings."},
        ]),
        False,
    ),
    # triage: good (1 defect, legal severity and priority) -------------------
    (
        "triage",
        {"min_defects": 1},
        json.dumps([
            {"id": "BUG-01", "summary": "Checkout spins forever after Pay", "severity": "critical",
             "priority": "P1", "component": "payments", "repro_steps": ["open cart", "click Pay"],
             "root_cause_hypothesis": "Hypothesis: the payment callback never resolves.",
             "suggested_fix": "Add a timeout and an error state to the Pay action."},
        ]),
        True,
    ),
    # triage: bad (illegal severity and priority, missing keys) --------------
    (
        "triage",
        {"min_defects": 1},
        json.dumps([{"id": "BUG-01", "summary": "something broke",
                     "severity": "super-bad", "priority": "urgent"}]),
        False,
    ),
]


def main():
    all_ok = True
    print(f"{'task':<12}{'expect':<9}{'result':<8}checks")
    print("-" * 88)
    for check_name, case, raw, expect_all_pass in FIXTURES:
        parsed = extract_json(raw)
        checks = run_checks(check_name, parsed, case)
        got_all_pass = all(checks.values())
        ok = (got_all_pass == expect_all_pass)
        all_ok = all_ok and ok
        summary = ", ".join(f"{k}={'T' if v else 'F'}" for k, v in checks.items())
        print(f"{check_name:<12}{str(expect_all_pass):<9}{('PASS' if ok else 'FAIL'):<8}{summary}")
    print("-" * 88)
    if all_ok:
        print("All fixtures behaved as expected. The deterministic eval layer discriminates.")
        sys.exit(0)
    print("A fixture did not behave as expected. Investigate before trusting the harness.")
    sys.exit(1)


if __name__ == "__main__":
    main()
