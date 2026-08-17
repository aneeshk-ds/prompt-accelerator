"""
demo_core.py - pure logic for the Prompt Accelerator demo.

Prompts plus deterministic checks. No model, no Gradio, standard library only,
so it can be tested offline before the Space is ever deployed. app.py imports
from here and adds the model and the web UI.
"""

import json

# ---------------------------------------------------------------------------
# prompts (the same versioned templates as the repo, with a firm format rule
# to help a small model return JSON)
# ---------------------------------------------------------------------------
TESTCASES_PROMPT = """You are a QA engineer. Turn the software requirement into test cases, and return them as a single JSON array.

Output rules, follow every one:
  - Output the JSON array and nothing else. No text before it, no text after it.
  - Do not use Markdown, headings, bold, or bullet points. Do not wrap the output in code fences.
  - The first character of your reply must be [ and the last character must be ].
  - Produce at least {min_cases} test cases, and include at least one case whose "type" is "negative" or "edge".

Each array element must be an object with exactly these keys:
  - "id": string, for example "TC-01"
  - "title": short description of what is tested
  - "steps": array of strings, the actions to perform
  - "expected_result": string, what should happen
  - "type": one of "positive", "negative", "edge", "boundary"

Example of the exact format required. This is for a different requirement, so copy the shape, not the content:
[{{"id": "TC-01", "title": "Valid submission", "steps": ["Open the form", "Enter valid data", "Submit"], "expected_result": "The form is accepted", "type": "positive"}}, {{"id": "TC-02", "title": "Missing required field", "steps": ["Open the form", "Leave a required field blank", "Submit"], "expected_result": "An error is shown and nothing is saved", "type": "negative"}}]

REQUIREMENT:
{requirement}

JSON array:
"""

DOC_PROMPT = """You are a technical writer. Turn the change description below into a structured documentation draft, returned as a single JSON array.

Output rules:
  - Output the JSON array and nothing else. No prose, no markdown, no code fences.
  - The first character of your reply must be [ and the last character must be ].

Each element is one section with:
  - "section": one of "summary", "details", "usage", "impact", "errors", "validation"
  - "heading": a short human-readable title
  - "body": 1 to 4 plain sentences

Rules:
  - Produce at least {min_sections} sections.
  - Always include a "summary" section, a "usage" or "details" section, an "errors" section, and a "validation" section.

CHANGE DESCRIPTION:
{change_description}

JSON array:
"""

TRIAGE_PROMPT = """You are a triage engineer. Turn the bug report below into a structured triage record, returned as a single JSON array.

Output rules:
  - Output the JSON array and nothing else. No prose, no markdown, no code fences.
  - The first character of your reply must be [ and the last character must be ].

Each element is one defect with:
  - "id": string, for example "BUG-01"
  - "summary": one sentence
  - "severity": one of "blocker", "critical", "major", "minor", "trivial"
  - "priority": one of "P1", "P2", "P3", "P4"
  - "component": the part of the system most likely responsible
  - "repro_steps": array of strings
  - "root_cause_hypothesis": one sentence, stated as a hypothesis
  - "suggested_fix": one sentence

Rules:
  - Produce at least {min_defects} defect record(s).

BUG REPORT:
{bug_report}

JSON array:
"""

# label shown in the UI -> internal kind
TASKS = {
    "Test cases (requirement to JSON test cases)": "testcases",
    "Documentation (change description to doc sections)": "doc",
    "Defect triage (bug report to triage record)": "triage",
}

EXAMPLES = {
    "testcases": "A login form accepts an email and a password. Valid credentials sign the user in. Invalid credentials show an error without revealing which field was wrong.",
    "doc": "A new dark mode toggle is added to the settings page. It remembers the user's choice on the same device and defaults to the system theme on first visit.",
    "triage": "Users report the checkout page spins forever after clicking Pay. It started this morning. The card is not charged. Happens on Chrome and Safari.",
}

SEVERITY_ALLOWED = {"blocker", "critical", "major", "minor", "trivial"}
PRIORITY_ALLOWED = {"p1", "p2", "p3", "p4"}
DOC_REQUIRED = {"summary", "errors", "validation"}
DOC_ONE_OF = {"usage", "details"}


def build_prompt(kind, user_input):
    if kind == "testcases":
        return TESTCASES_PROMPT.format(requirement=user_input, min_cases=4)
    if kind == "doc":
        return DOC_PROMPT.format(change_description=user_input, min_sections=4)
    if kind == "triage":
        return TRIAGE_PROMPT.format(bug_report=user_input, min_defects=1)
    raise ValueError(f"unknown kind: {kind}")


def extract_json(text):
    """First '[' that begins a valid JSON array, ignoring prose around it."""
    if not text:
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


def check(kind, parsed):
    """Return an ordered dict-like list of (check_name, passed) for the kind."""
    is_list = isinstance(parsed, list) and len(parsed) > 0
    checks = [("valid JSON array", is_list)]

    if kind == "testcases":
        req = ["id", "title", "steps", "expected_result", "type"]
        if is_list:
            checks.append(("at least 4 cases", len(parsed) >= 4))
            checks.append(("all required keys", all(isinstance(t, dict) and all(k in t for k in req) for t in parsed)))
            types = {str(t.get("type", "")).lower() for t in parsed if isinstance(t, dict)}
            checks.append(("has a negative or edge case", bool(types & {"negative", "edge", "boundary", "error"})))
        else:
            checks += [("at least 4 cases", False), ("all required keys", False), ("has a negative or edge case", False)]

    elif kind == "doc":
        req = ["section", "heading", "body"]
        if is_list:
            checks.append(("at least 4 sections", len(parsed) >= 4))
            checks.append(("all required keys", all(isinstance(s, dict) and all(k in s for k in req) for s in parsed)))
            sections = {str(s.get("section", "")).lower() for s in parsed if isinstance(s, dict)}
            checks.append(("covers summary, errors, validation", DOC_REQUIRED.issubset(sections)))
            checks.append(("has a usage or details section", bool(sections & DOC_ONE_OF)))
        else:
            checks += [("at least 4 sections", False), ("all required keys", False),
                       ("covers summary, errors, validation", False), ("has a usage or details section", False)]

    elif kind == "triage":
        req = ["id", "summary", "severity", "priority", "component", "repro_steps", "root_cause_hypothesis", "suggested_fix"]
        if is_list:
            checks.append(("all required keys", all(isinstance(d, dict) and all(k in d for k in req) for d in parsed)))
            sev = {str(d.get("severity", "")).lower() for d in parsed if isinstance(d, dict)}
            pri = {str(d.get("priority", "")).lower() for d in parsed if isinstance(d, dict)}
            checks.append(("severity uses allowed values", len(sev) > 0 and sev.issubset(SEVERITY_ALLOWED)))
            checks.append(("priority uses allowed values", len(pri) > 0 and pri.issubset(PRIORITY_ALLOWED)))
        else:
            checks += [("all required keys", False), ("severity uses allowed values", False), ("priority uses allowed values", False)]

    return checks


def score_markdown(checks, latency_s):
    passed = sum(1 for _, ok in checks if ok)
    total = len(checks)
    lines = [f"**Deterministic score: {passed} of {total} checks passed.**  Model took {latency_s:.0f}s on free CPU.", ""]
    for name, ok in checks:
        lines.append(f"- {'PASS' if ok else 'FAIL'} : {name}")
    return "\n".join(lines)
