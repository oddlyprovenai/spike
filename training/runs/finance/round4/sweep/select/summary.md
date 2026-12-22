# SPIKE eval 20261221-073134

Model `Qwen3.5-4B-Q4_K_M.gguf`, llama.cpp `b11669-620d2225c`, greedy, thinking off, max_tokens 2048, host `macOS-27.0-arm64-arm-64bit`.

Data revisions: `finqa-test` @ `0f16e2867bef`, `tatqa-test` @ `870accc41953`, `mmlu-pro` (not pinned).

| task | variant | n | accuracy | 95% CI | Δ vs base (pts) | McNemar p | unparsed | truncated |
|---|---|---|---|---|---|---|---|---|
| finqa-test-select | base | 300 | 0.690 | 0.635–0.740 |  |  | 29 | 22 |
| finqa-test-select | spike-finance-it18510-s0.5 | 300 | 0.723 | 0.670–0.771 | +3.33 | 0.09874 | 25 | 24 |
| finqa-test-select | spike-finance-it2400-s1 | 300 | 0.723 | 0.670–0.771 | +3.33 | 0.1325 | 30 | 22 |
| finqa-test-select | spike-finance-it4600-s1 | 300 | 0.717 | 0.663–0.765 | +2.67 | 0.2005 | 21 | 16 |
| finqa-test-select | spike-finance-it9200-s1 | 300 | 0.713 | 0.660–0.762 | +2.33 | 0.2649 | 22 | 20 |
| mmlu-pro-general-select | base | 400 | 0.645 | 0.597–0.690 |  |  | 0 | 16 |
| mmlu-pro-general-select | spike-finance-it18510-s0.5 | 400 | 0.640 | 0.592–0.685 | -0.50 | 0.883 | 1 | 16 |
| mmlu-pro-general-select | spike-finance-it2400-s1 | 400 | 0.630 | 0.582–0.676 | -1.50 | 0.4799 | 0 | 19 |
| mmlu-pro-general-select | spike-finance-it4600-s1 | 400 | 0.615 | 0.566–0.661 | -3.00 | 0.1263 | 2 | 20 |
| mmlu-pro-general-select | spike-finance-it9200-s1 | 400 | 0.623 | 0.574–0.669 | -2.25 | 0.2806 | 2 | 16 |
| tatqa-test-select | base | 300 | 0.703 | 0.649–0.752 |  |  | 0 | 3 |
| tatqa-test-select | spike-finance-it18510-s0.5 | 300 | 0.703 | 0.649–0.752 | +0.00 | 1 | 0 | 4 |
| tatqa-test-select | spike-finance-it2400-s1 | 300 | 0.700 | 0.646–0.749 | -0.33 | 1 | 0 | 2 |
| tatqa-test-select | spike-finance-it4600-s1 | 300 | 0.727 | 0.674–0.774 | +2.33 | 0.1892 | 0 | 5 |
| tatqa-test-select | spike-finance-it9200-s1 | 300 | 0.687 | 0.632–0.737 | -1.67 | 0.3833 | 1 | 6 |
| **finance-select (pooled)** | base | 600 | 0.697 | 0.659–0.732 |  |  | 29 | 25 |
| **finance-select (pooled)** | spike-finance-it18510-s0.5 | 600 | 0.713 | 0.676–0.748 | +1.67 | 0.2026 | 25 | 28 |
| **finance-select (pooled)** | spike-finance-it2400-s1 | 600 | 0.712 | 0.674–0.747 | +1.50 | 0.3135 | 30 | 24 |
| **finance-select (pooled)** | spike-finance-it4600-s1 | 600 | 0.722 | 0.684–0.756 | +2.50 | 0.04887 | 21 | 21 |
| **finance-select (pooled)** | spike-finance-it9200-s1 | 600 | 0.700 | 0.662–0.735 | +0.33 | 0.8877 | 23 | 26 |
| **general-select (pooled)** | base | 400 | 0.645 | 0.597–0.690 |  |  | 0 | 16 |
| **general-select (pooled)** | spike-finance-it18510-s0.5 | 400 | 0.640 | 0.592–0.685 | -0.50 | 0.883 | 1 | 16 |
| **general-select (pooled)** | spike-finance-it2400-s1 | 400 | 0.630 | 0.582–0.676 | -1.50 | 0.4799 | 0 | 19 |
| **general-select (pooled)** | spike-finance-it4600-s1 | 400 | 0.615 | 0.566–0.661 | -3.00 | 0.1263 | 2 | 20 |
| **general-select (pooled)** | spike-finance-it9200-s1 | 400 | 0.623 | 0.574–0.669 | -2.25 | 0.2806 | 2 | 16 |
