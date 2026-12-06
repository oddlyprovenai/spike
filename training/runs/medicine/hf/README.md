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
- medicine
datasets:
- OpenAssistant/oasst2
- openlifescienceai/medmcqa
- qiaojin/PubMedQA
---

![Spike Medicine](banner.png)

# Spike Medicine

LoRA adapter for [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) that turns it into SPIKE's medicine and health sciences specialist. Clinical reasoning, pharmacology, physiology, diagnostics and evidence-based medicine.

**Accepted by its acceptance criteria, which were written before training** (see Evaluation).

## Use

In SPIKE: save it as `~/.spike/adapters/spike-medicine.gguf`; the app loads it next to the base model, routes medicine and health sciences requests to it and shows in Settings whether the file is the accepted one (SHA-256).

With llama.cpp directly:

```bash
llama-server -m Qwen3.5-4B-Q4_K_M.gguf --lora spike-medicine-it13270-s0.5.gguf
```

## Training

- Method: LoRA, rank 16, alpha 16.0, on `down_proj`, `gate_proj`, `k_proj`, `o_proj`, `q_proj`, `up_proj`, `v_proj`; trained in bf16 with mlx-lm.
- Steps: 13270 micro-batches of 1, learning rate 0.0001, seed 0.
- Examples: 13270 train, 270 validation; 9478 domain chats, general replay 30% of the mix (target 30%).
- Removed before training: 11375 by format or quality filters, 1 duplicates, 17 that shared a 13-gram with an eval set.

| dataset | license | used as |
|---|---|---|
| [openlifescienceai/medmcqa](https://huggingface.co/datasets/openlifescienceai/medmcqa) | apache-2.0 | training |
| [qiaojin/PubMedQA](https://huggingface.co/datasets/qiaojin/PubMedQA) | mit | training |
| [OpenAssistant/oasst2](https://huggingface.co/datasets/OpenAssistant/oasst2) | apache-2.0 | training |
| [openlifescienceai/medmcqa](https://huggingface.co/datasets/openlifescienceai/medmcqa) | apache-2.0 | evaluation and decontamination only |
| [qiaojin/PubMedQA](https://huggingface.co/datasets/qiaojin/PubMedQA) | mit | evaluation and decontamination only |
| [TIGER-Lab/MMLU-Pro](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) | mit | evaluation and decontamination only |

Distillation teachers (a model whose answers the adapter was trained on):

| teacher | license | used as |
|---|---|---|
| [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | apache-2.0 | wrote training answers |

## Evaluation

Variant `spike-medicine-it13270-s0.5` against the same base model with the same prompts (run `final`). Accuracy is exact-answer scoring; the 95% interval is Wilson's, the paired test is McNemar's.

**These figures are from the 2026-12-06 re-score.** An answer-extraction fix (`training/spike_train/metrics.py`) had been found to under-score the base model, so the saved predictions of run `final` were read again without re-running any model (`evals/run_eval.py --rescore`; 869 answers read differently, 511 changed correctness, all in the base model's answers). The verdict is unchanged. These figures supersede the earlier +35.07 pts on medicine and -0.62 pts on general knowledge (and the intermediate +34.56 of 2026-11-23). A hand check of 30 sampled changed answers found all 30 faithful.

Model `Qwen3.5-4B-Q4_K_M.gguf`, llama.cpp `b11669-620d2225c`, greedy, thinking off, max_tokens 2048, host `macOS-27.0-arm64-arm-64bit`.

| task | variant | n | accuracy | 95% CI | Δ vs base (pts) | McNemar p | unparsed | truncated |
|---|---|---|---|---|---|---|---|---|
| medmcqa-val | base | 1000 | 0.528 | 0.497–0.559 |  |  | 4 | 24 |
| medmcqa-val | spike-medicine-it13270-s0.5 | 1000 | 0.643 | 0.613–0.672 | +11.50 | 0 | 26 | 34 |
| mmlu-pro-general | base | 800 | 0.644 | 0.610–0.676 |  |  | 5 | 37 |
| mmlu-pro-general | spike-medicine-it13270-s0.5 | 800 | 0.631 | 0.597–0.664 | -1.25 | 0.4534 | 1 | 26 |
| mmlu-pro-health | base | 818 | 0.576 | 0.542–0.609 |  |  | 4 | 27 |
| mmlu-pro-health | spike-medicine-it13270-s0.5 | 818 | 0.621 | 0.587–0.654 | +4.52 | 0.01621 | 16 | 31 |
| pubmedqa-labeled | base | 500 | 0.422 | 0.380–0.466 |  |  | 0 | 1 |
| pubmedqa-labeled | spike-medicine-it13270-s0.5 | 500 | 0.804 | 0.767–0.836 | +38.20 | 0 | 1 | 1 |
| **general (pooled)** | base | 800 | 0.644 | 0.610–0.676 |  |  | 5 | 37 |
| **general (pooled)** | spike-medicine-it13270-s0.5 | 800 | 0.631 | 0.597–0.664 | -1.25 | 0.4534 | 1 | 26 |
| **medicine (pooled)** | base | 2318 | 0.522 | 0.502–0.542 |  |  | 8 | 52 |
| **medicine (pooled)** | spike-medicine-it13270-s0.5 | 2318 | 0.670 | 0.651–0.689 | +14.80 | 0 | 43 | 66 |

**spike-medicine-it13270-s0.5: ACCEPTED** (verdict recorded at acceptance on 2026-11-05; it still holds on the re-scored figures)
- medicine: +14.80 pts (need ≥ 3.0), p = 0 (need ≤ 0.05)
- general: -1.25 pts (max drop 1.5)

Answer format: the base model gave no readable answer on 8 of 2,318 medicine questions, spike-medicine-it13270-s0.5 on 43. Unreadable answers count as wrong. Accuracy among readable answers only: base 0.524, spike-medicine-it13270-s0.5 0.683.

## Limitations

- Measured on exact-answer benchmarks only; these do not measure the quality or safety of open-ended answers.
- A 4B model makes mistakes with confidence. Check important facts against primary sources.
- Spike Medicine gives general information, not professional advice, and it is not a medical device.

## License

The adapter is released under `apache-2.0`, like the base model. Each dataset and teacher keeps its own license (tables above). Part of the SPIKE project.
