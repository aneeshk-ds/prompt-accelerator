"""
Prompt Accelerator - live demo (Hugging Face Space).

A light, public version of the local project. It runs a SMALL instruct model on
Hugging Face's free CPU tier, then scores the output with the same deterministic
checks used in the full project. The full project runs llama3.1:8b and qwen2.5:7b
locally; those need real compute and cannot run free behind a public link.

Type or pick a requirement, and watch the model produce structured output and the
checks score it live.
"""

import time

import gradio as gr
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

import demo_core as core

# A small instruct model so it fits the free CPU tier. Swap for a larger one if
# you upgrade the Space hardware.
MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"

print(f"loading {MODEL_ID} ...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.float32)
model.eval()
print("model loaded.")


def generate(prompt, max_new_tokens=460):
    messages = [{"role": "user", "content": prompt}]
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(text, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
        )
    return tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)


def run(task_label, user_input):
    if not user_input or not user_input.strip():
        return "", "Enter a requirement, change description, or bug report first."
    kind = core.TASKS[task_label]
    prompt = core.build_prompt(kind, user_input.strip())
    t0 = time.time()
    try:
        output = generate(prompt)
    except Exception as e:  # keep the demo alive on any model error
        return "", f"The model call failed: {e}"
    latency = time.time() - t0
    parsed = core.extract_json(output)
    checks = core.check(kind, parsed)
    pretty = core.json.dumps(parsed, indent=2) if parsed is not None else output
    return pretty, core.score_markdown(checks, latency)


def load_example(task_label):
    return core.EXAMPLES[core.TASKS[task_label]]


INTRO = """# Prompt Accelerator, live demo

Type a plain-English software requirement, or pick the example, and a small AI model turns it into structured output. Then automatic checks score it, the same checks used in the full project.

This is the light, public version. The full project runs 8B models on a local machine at 0.00 cost and produces stronger results. Code and full results: https://github.com/aneeshk-ds/prompt-accelerator

Honest notes: this runs on a free CPU, so the first run loads the model and can take a minute, and each run is slow. It uses a small model, so expect weaker output than the 8B numbers in the repo. The point is to show the loop live: prompt in, structured output, measured.
"""

labels = list(core.TASKS.keys())

with gr.Blocks(title="Prompt Accelerator Demo") as demo:
    gr.Markdown(INTRO)
    task = gr.Dropdown(labels, value=labels[0], label="Task")
    inp = gr.Textbox(lines=4, label="Input", value=core.EXAMPLES["testcases"])
    with gr.Row():
        run_btn = gr.Button("Run and score", variant="primary")
        ex_btn = gr.Button("Load example for this task")
    with gr.Row():
        out = gr.Code(label="Model output (parsed JSON if valid)")
        score = gr.Markdown()
    run_btn.click(run, inputs=[task, inp], outputs=[out, score])
    ex_btn.click(load_example, inputs=[task], outputs=[inp])
    gr.Markdown("Built by Aneesh Kumar. Portfolio: https://aneeshk-ds.github.io")

if __name__ == "__main__":
    demo.launch()
