# SPIKE eval 20261130-133856

Model `Qwen3.5-4B-Q4_K_M.gguf`, llama.cpp `b11669-620d2225c`, greedy, thinking off, max_tokens 512, host `macOS-27.0-arm64-arm-64bit`.

Data revisions: `mmlu-pro` (not pinned).

| task | variant | n | accuracy | 95% CI | Δ vs base (pts) | McNemar p | unparsed | truncated |
|---|---|---|---|---|---|---|---|---|
| mmlu-pro-general | base | 800 | 0.565 | 0.530–0.599 |  |  | 99 | 166 |
| mmlu-pro-general | spike-marketing-it1400-s1 | 800 | 0.555 | 0.520–0.589 | -1.00 | 0.5425 | 75 | 144 |
| **general (pooled)** | base | 800 | 0.565 | 0.530–0.599 |  |  | 99 | 166 |
| **general (pooled)** | spike-marketing-it1400-s1 | 800 | 0.555 | 0.520–0.589 | -1.00 | 0.5425 | 75 | 144 |
