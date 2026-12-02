# SPIKE eval 20261125-211106

Model `Qwen3.5-4B-Q4_K_M.gguf`, llama.cpp `b11669-620d2225c`, greedy, thinking off, max_tokens 512, host `macOS-27.0-arm64-arm-64bit`.

Data revisions: `mmlu-pro` (not pinned).

| task | variant | n | accuracy | 95% CI | Δ vs base (pts) | McNemar p | unparsed | truncated |
|---|---|---|---|---|---|---|---|---|
| mmlu-pro-general-select | base | 400 | 0.527 | 0.478–0.576 |  |  | 41 | 96 |
| mmlu-pro-general-select | spike-marketing-it1400-s1 | 400 | 0.552 | 0.503–0.601 | +2.50 | 0.2954 | 40 | 75 |
| mmlu-pro-general-select | spike-marketing-it2991-s0.5 | 400 | 0.520 | 0.471–0.569 | -0.75 | 0.7914 | 42 | 97 |
| mmlu-pro-general-select | spike-marketing-it400-s1 | 400 | 0.510 | 0.461–0.559 | -1.75 | 0.427 | 52 | 93 |
| mmlu-pro-general-select | spike-marketing-it800-s1 | 400 | 0.562 | 0.513–0.610 | +3.50 | 0.1196 | 37 | 77 |
| **general-select (pooled)** | base | 400 | 0.527 | 0.478–0.576 |  |  | 41 | 96 |
| **general-select (pooled)** | spike-marketing-it1400-s1 | 400 | 0.552 | 0.503–0.601 | +2.50 | 0.2954 | 40 | 75 |
| **general-select (pooled)** | spike-marketing-it2991-s0.5 | 400 | 0.520 | 0.471–0.569 | -0.75 | 0.7914 | 42 | 97 |
| **general-select (pooled)** | spike-marketing-it400-s1 | 400 | 0.510 | 0.461–0.559 | -1.75 | 0.427 | 52 | 93 |
| **general-select (pooled)** | spike-marketing-it800-s1 | 400 | 0.562 | 0.513–0.610 | +3.50 | 0.1196 | 37 | 77 |
