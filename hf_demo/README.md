---
title: Prompt Accelerator Demo
colorFrom: gray
colorTo: green
sdk: gradio
app_file: app.py
pinned: false
---

# Prompt Accelerator, live demo

A light, public version of a local, zero-cost prompt library and evaluation harness. It runs a small instruct model on the free CPU tier and scores the output with deterministic checks. The full project runs llama3.1:8b and qwen2.5:7b locally.

- Pick a task: test cases, documentation, or defect triage.
- Enter a plain-English requirement, or load the example.
- The model returns structured JSON, and the checks score it live.

Full code and results: https://github.com/aneeshk-ds/prompt-accelerator

Note: this runs on a free CPU, so the first run loads the model (about a minute) and each run is slow. It uses a small model, so results are weaker than the 8B numbers in the repo. The point is to show the loop live: prompt in, structured output, measured.
