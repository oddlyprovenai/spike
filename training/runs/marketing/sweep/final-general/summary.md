# SPIKE eval 20261130-133856

Model `Qwen3.5-4B-Q4_K_M.gguf`, llama.cpp `b11669-620d2225c`, greedy, thinking off, max_tokens 512, host `macOS-27.0-arm64-arm-64bit`.

Data revisions: `mmlu-pro` (not pinned).

| task | variant | n | accuracy | 95% CI | Δ vs base (pts) | McNemar p | unparsed | truncated |
|---|---|---|---|---|---|---|---|---|
| mmlu-pro-general | base | 800 | 0.560 | 0.525–0.594 |  |  | 103 | 166 |
| mmlu-pro-general | spike-marketing-it1400-s1 | 800 | 0.554 | 0.519–0.588 | -0.62 | 0.7327 | 76 | 144 |
| **general (pooled)** | base | 800 | 0.560 | 0.525–0.594 |  |  | 103 | 166 |
| **general (pooled)** | spike-marketing-it1400-s1 | 800 | 0.554 | 0.519–0.588 | -0.62 | 0.7327 | 76 | 144 |
