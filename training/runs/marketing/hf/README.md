---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
language:
- en
- es
pipeline_tag: text-generation
tags:
- spike
- lora
- gguf
- marketing
datasets:
- OpenAssistant/oasst2
---

![Spike Marketing](banner.png)

# Spike Marketing

LoRA adapter for [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) that turns it into SPIKE's marketing, growth and communication specialist. Strategy, positioning, copywriting, SEO, campaigns, analytics and brand.

**Accepted by its acceptance criteria, which were written before training** (see Evaluation).

## Use

In SPIKE: save it as `~/.spike/adapters/spike-marketing.gguf`; the app loads it next to the base model, routes marketing, growth and communication requests to it and shows in Settings whether the file is the accepted one (SHA-256).

With llama.cpp directly:

```bash
llama-server -m Qwen3.5-4B-Q4_K_M.gguf --lora spike-marketing-it1400-s1.gguf
```

## Training

- Method: LoRA, rank 16, alpha 32.0, on `down_proj`, `gate_proj`, `k_proj`, `o_proj`, `q_proj`, `up_proj`, `v_proj`; trained in bf16 with mlx-lm.
- Steps: 2991 micro-batches of 1, learning rate 0.0001, seed 0.
- Examples: 2991 train, 92 validation; 2004 domain chats, general replay 35% of the mix (target 35%).
- Removed before training: 6 by format or quality filters, 0 duplicates, 0 that shared a 13-gram with an eval set.

| dataset | license | used as |
|---|---|---|
| [OpenAssistant/oasst2](https://huggingface.co/datasets/OpenAssistant/oasst2) | apache-2.0 | training |
| [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) | mit | evaluation and decontamination only |

Distillation teachers (a model whose answers the adapter was trained on):

| teacher | license | used as |
|---|---|---|
| [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) | apache-2.0 | wrote training answers |
| [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | apache-2.0 | wrote training answers |

## Evaluation

Judged pairwise: variant `spike-marketing-it1400-s1` against the same base model with the same prompts (run `final`), both answering at temperature 0.0. The judge is `mlx-community/Qwen3.6-35B-A3B-4bit`; each prompt is judged twice with the answers in swapped positions, and a side wins only when both orders agree, otherwise the prompt is a tie.

> **Caveat:** judge is also the distillation teacher; possible self-preference bias. A judge that also wrote the training answers can favour answers in its own style (self-preference bias), so read these numbers as a screen, not proof of quality; human review is advised.

| measure | result |
|---|---|
| prompts | 24 |
| adapter wins / base wins / ties | 12 / 1 / 11 |
| win rate (a tie counts half) | 72.9% |
| 95% interval of the share of decided prompts the adapter won (Wilson) | 66.7% to 98.6% |
| sign test, wins against losses (exact, two-sided) | p = 0.003418 |
| general suite `general`, adapter minus base | -1.00 pts over 800 paired items (McNemar p = 0.5425); run `final-general`, re-scored 2026-12-06 |

Acceptance (criteria written before training): **accepted**
- marketing-pairwise: win rate 0.729 (need ≥ 0.6), sign test p = 0.003418 (need ≤ 0.05)
- general: -1.00 pts (max drop 1.5)

The general-suite figure comes from the 2026-12-06 re-score after an answer-extractor fix that had under-scored the base model (the saved predictions were read again, no model was re-run); the verdict is unchanged and the figure supersedes the earlier -0.62 pts. The pairwise result above does not depend on the extractor and is unchanged.

## Limitations

- Judged by a model on open-ended prompts, not by people (see the caveat above); the general-suite check is exact-answer only.
- A 4B model makes mistakes with confidence. Check important facts against primary sources.

## License

The adapter is released under `apache-2.0`, like the base model. Each dataset and teacher keeps its own license (tables above). Part of the SPIKE project.
