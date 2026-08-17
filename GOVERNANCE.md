# Prompt Accelerator: Governance Note

Version 1.0. Owner: Aneesh Kumar. Scope: the local prompt library and evaluation harness in this repository.

## The asset in one line

A reusable prompt library where every output is scored before it is trusted, every prompt is versioned, and every run is logged, all on local open-weight models at 0.00 cost.

## Every output is measured, and the measurement is logged

Each output passes two layers before it counts. The first is deterministic: valid JSON, required keys, minimum count, edge-case coverage, and controlled vocabulary for fields like severity and priority. These checks are pure code, so they return the same verdict every time at no cost. The second is a local model judge that rates coverage and clarity 1 to 5, run 3 times per case to expose variance.

Every result is written to a dated CSV: model, task, case, latency, deterministic pass rate, each individual check, and the judge mean and spread. The run is the record. Nothing is claimed without a row behind it.

The two layers are not redundant. On the full run of 44 cases, the local judge scored 43 of 44 outputs at 4.0 out of 5, including one test-case output that failed 3 of its 5 deterministic checks. The deterministic layer caught that failure. The judge did not. A single model judge is a weak control on its own, and the design assumes that rather than relying on it.

## Prompts are versioned, and the version history is the audit trail

Prompts are files, and files carry versions. The test-case prompt moved from v1 to v2 after the harness measured v1 at 0% valid JSON on an 8B model. v2 added a strict format contract and a worked example, and measured 100% valid JSON with 94% overall deterministic pass on the same cases. Both versions stay in the repository. The change, the reason, and the before-and-after numbers are all recoverable. That is change management for prompts.

## Nothing leaves the machine

The harness talks only to a local Ollama server. No API key, no external call, no data egress, 0.00 cost. For confidential contexts, for example tax and ERP data, this is the difference between a tool that can run on real inputs and one that cannot. Data residency is full and local by construction, not by policy.

## Where this maps to the EU AI Act

The accelerator is a developer-productivity tool, not a high-risk system in itself. Two touchpoints still matter.

Transparency under Article 50 applies from 2 August 2026 to any AI system that generates content, not only high-risk ones. The accelerator produces AI-generated artifacts (test cases, documentation drafts, triage records), so downstream use should mark or disclose their AI origin. The versioned prompts and dated run logs supply the record-keeping that transparency expects.

If the accelerator is ever embedded in a high-risk workflow, the obligations for those systems (accuracy, logging, human oversight, record-keeping) were deferred to 2 December 2027 under the May 2026 amendments. The harness already provides the measurement, logging, and human-review scaffolding those obligations call for.

## Where this maps to the NIST AI RMF

The NIST AI Risk Management Framework (1.0, January 2023) organizes work into Govern, Map, Measure, and Manage. This project is mostly a Measure implementation with the other three attached.

- Govern: versioned prompts, documented checks, dated logs, a named owner.
- Map: the reference set defines the intended use and context for each task.
- Measure: the deterministic checks and the repeated judge are the measurement function.
- Manage: the v1-to-v2 prompt fix and the model choice (qwen2.5:7b, matched quality, 38% faster) are Manage decisions taken from measured evidence.

Against the NIST Generative AI Profile (AI 600-1, July 2024), the deterministic checks directly address confabulation and information integrity, and the local-only design addresses data privacy and information security.

## What this does not do

It runs on synthetic and public data only, and has not been tested on production inputs. The local judge under-discriminates, shown by its own data, so it is treated as a weak signal, not a gate. This note maps the asset to governance frameworks. It does not certify compliance and it is not legal advice. It provides the versioning, measurement, and record-keeping scaffolding those frameworks ask for. Compliance is a decision people make on top of that scaffolding.

## Adoption and versioning in practice

Adding a prompt to the library means three files: a versioned template, a small reference set, and a deterministic check. The harness scores it alongside the rest in one run. A prompt changes by adding a new version, not by editing the old one, so the audit trail stays intact. A model is chosen by running the same evals across candidates and reading latency, pass rate, and judge spread from the results table.

## Sources

- EU AI Act Article 50 transparency, in effect 2 August 2026: https://artificialintelligenceact.eu/transparency-rules-article-50/ and https://artificialintelligenceact.eu/implementation-timeline/
- High-risk obligations deferred to 2 December 2027 (May 2026 amendments): https://www.legalnodes.com/article/eu-ai-act-2026-updates-compliance-requirements-and-business-risks
- NIST AI RMF 1.0 and Generative AI Profile (AI 600-1): https://www.nist.gov/itl/ai-risk-management-framework
