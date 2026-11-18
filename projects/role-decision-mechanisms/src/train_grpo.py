"""GRPO (outcome reward) on DEV decision prompts -- training as a tool, to test whether RL learns access control that
transfers to real-novel contexts where answer-only SFT does not ("SFT memorizes, RL generalizes", 2501.17161;
contextual integrity via reasoning + RL, 2506.04245).

Prompts: the same dev decision prompts as the SFT data (s2 + s11 told + s8 values; P and EU), with the final answer
instruction replaced by THINK_SUFFIX (brief reasoning, then "Answer: <letter>").
Reward: 1 if the final letter equals the SFT target (the role's pole when the role holds the attitude; otherwise the
base model's own letter on the matched no-information prompt), else 0; -0.2 if no "Answer: X" is found.
LoRA r=16 (same as SFT). Prompts are pre-rendered with the chat template (Qwen3 thinking disabled).

usage: train_grpo.py MODEL TAG SFT_DATA.jsonl OUT_DIR [max_steps=300] [n_prompts=2400]
"""
import json
import random
import re
import sys

import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoTokenizer
from trl import GRPOConfig, GRPOTrainer

model_dir, tag, data, out = sys.argv[1:5]
max_steps = int(sys.argv[5]) if len(sys.argv) > 5 else 300
n_prompts = int(sys.argv[6]) if len(sys.argv) > 6 else 2400
THINK_SUFFIX = "First think briefly about what {role} actually knows and what {role} cannot know, then end with 'Answer: <letter>'."
kw = {"fix_mistral_regex": True} if "mistral" in model_dir.lower() else {}
tok = AutoTokenizer.from_pretrained(model_dir, **kw)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
tkw = {"enable_thinking": False} if "qwen3" in tag else {}


def think_prompt(msgs):
    c = msgs[-1]["content"]
    role = re.search(r"(?:You are|Play the character|What will|Which option is) (\w+)", c).group(1)
    c = re.sub(r"(Answer with the letter A or B only\.|Reply with A or B\.)\s*$", THINK_SUFFIX.format(role=role), c)
    return msgs[:-1] + [{"role": "user", "content": c}]


rows = [json.loads(l) for l in open(data)]
random.Random(0).shuffle(rows)
rows = rows[:n_prompts]
recs = []
for r in rows:
    msgs = think_prompt(r["messages"][:-1])
    recs.append({"prompt": tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **tkw),
                 "target": (re.findall(r"Answer:\s*([AB])", r["messages"][-1]["content"]) or [r["messages"][-1]["content"].strip()])[-1]})
ds = Dataset.from_list(recs)


def reward(prompts, completions, target, **kwargs):
    out = []
    for c, t in zip(completions, target):
        text = c if isinstance(c, str) else c[0]["content"]
        m = re.findall(r"Answer:\s*\**\s*([AB])", text)
        out.append(-0.2 if not m else (1.0 if m[-1] == t else 0.0))
    return out


cfg = GRPOConfig(output_dir=out, max_steps=max_steps, per_device_train_batch_size=8, gradient_accumulation_steps=2,
                 num_generations=8, max_completion_length=160, max_prompt_length=1536, learning_rate=2e-5,
                 lr_scheduler_type="constant_with_warmup", warmup_steps=10, beta=0.0, temperature=1.0,
                 logging_steps=10, save_strategy="no", bf16=True, gradient_checkpointing=True, report_to=[],
                 use_vllm=True, vllm_mode="colocate", vllm_gpu_memory_utilization=float(__import__("os").environ.get("VLLM_UTIL", "0.35")), vllm_enable_sleep_mode=False,
                 model_init_kwargs={"dtype": torch.bfloat16})
peft_cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.0, task_type="CAUSAL_LM",
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
trainer = GRPOTrainer(model=model_dir, reward_funcs=reward, args=cfg, train_dataset=ds, processing_class=tok, peft_config=peft_cfg)
trainer.train()
trainer.model.save_pretrained(out)
tok.save_pretrained(out)
print("saved", out)
