# I Built a Prompt Library on Free Local Models. The AI Judge Graded Broken Output 4 out of 5.

*Two 8B models, 44 test cases, 0.00 in cost. The cheap deterministic checks out-measured the expensive AI judge.*

I gave a free, local AI model a software requirement and asked it for test cases. It returned 0% valid JSON.

Then I asked a second free, local AI to grade that same output on a 1 to 5 scale. It gave it a 4.

Same text. One layer called it a failure. The other called it good. That gap is why I built this.

## The question was simple: which prompt, which model, and how would I know

Everyone is writing prompts. Almost no one is scoring them. A prompt that works in a demo and a prompt that holds up across 22 cases are not the same thing, and the only way to tell them apart is to measure.

So I did what made sense to me. I built the measurement.

The setup is a small prompt library with an evaluation harness around it. Three tasks: turn a requirement into test cases, turn a change description into a documentation draft, turn a bug report into a triage record. Two local models, llama3.1:8b and qwen2.5:7b, running through Ollama on a 16 GB Windows laptop. No API key. No billing. 0.00 in cost, by construction.

Every output gets scored two ways. First, deterministic checks: is it valid JSON, does it have the required keys, enough cases, an edge case, the right vocabulary. Pure code, same answer every time. Second, a local model judge rates coverage and clarity 1 to 5, run 3 times per case so I can see how much it wobbles.

Then I ran it. 44 cases. Here is what the data showed.

## The prompt was the problem, and the harness proved it

The first version of the test-case prompt failed every case. 0% valid JSON.

I did not guess why. I saved the raw output and read it. The model had ignored the instruction and written Markdown: bold headings, bullet points, "Here are four test cases..." Not a single square bracket. The content was fine. The format was wrong. The check was right to fail it.

So I rewrote the prompt. Version 2 forbade Markdown, required the reply to start with a bracket and end with one, and gave the model a worked example to copy.

Same model. Same requirement. Only the prompt changed.

**v1: 0% valid JSON. v2: 100% valid JSON, and 94% across the full set of checks.**

That is the case for prompt engineering as a measured discipline. Not "this prompt feels better." A number, before and after, on the same inputs.

## The AI judge barely knew the difference

Here is the part that should make anyone pause before wiring an LLM judge into a pipeline.

Across all 44 cases, the local judge gave 43 of them a 4 out of 5. One got a 3.67. That was the entire range.

It gave a 4 to clean, complete outputs. It also gave a 4 to a test-case output that failed 3 of its 5 deterministic checks. The judge could not separate them. The cheap code could.

The scoreboard said 4. The data said 0.

An AI grading AI feels rigorous. It reads like a number, so it looks like measurement. But a grader that returns a 4 for almost everything tells you nothing useful. The deterministic layer, the boring one, did the actual discriminating.

## The two models tied on quality, so speed decided

Both models scored 0.97 on the deterministic checks across 22 cases each. Both averaged about 4.0 from the judge. On quality, nothing separated them.

The separator was speed. qwen2.5:7b averaged 37.8 seconds per case. llama3.1:8b averaged 60.7. Same quality, 38% faster.

That is a model decision made from evidence. For a local, zero-cost deployment, qwen is the pick, and I can point at the row that proves it.

## What I actually learned

Three things, in order.

A prompt you cannot score is a guess. The moment you can score it, prompt engineering stops being taste and starts being iteration. 0 to 100, measured.

An AI judge is a weak control. Useful as color, risky as a gate. If it is the only thing between a model and production, you are trusting a grader that gives almost everything a 4.

And a model comparison is one table away, if you built the harness to produce it. Latency, pass rate, judge spread, all local, all free.

None of this needed a budget. It needed a reference set, a handful of deterministic checks, and the discipline to read the raw output instead of trusting the score.

The scoreboard will tell you an output is a 4. The data will tell you whether that is true.

---

Built and documented as a portfolio project on local open-weight models at 0.00 in cost. Code, prompts, reference set, harness, and full results: https://github.com/aneeshk-ds/prompt-accelerator . Dashboards and past case studies: https://aneeshk-ds.github.io
