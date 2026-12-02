# README demo (L1)

Recorded 2026-12-02 with `web/e2e/demo.mjs` against `spike serve` on main 4b66689, real time, nothing cut or sped up.

| | question | specialist | first token | done | machine |
|---|---|---|---|---|---|
| `es/` | ¿Qué es un ETF…? (two sentences) | Spike Finance (β profile) | 3.72 s | 4.81 s | Apple M4 Max, 36 GB |
| `en/` | What is an ETF…? (two sentences) | Spike Finance (β profile) | 1.86 s | 3.15 s | Apple M4 Max, 36 GB |

Caption: "recorded in real time on an Apple M4 Max (36 GB), Qwen3.5-4B Q4_K_M via llama.cpp". The Spanish run was the
first question after the engine loaded the model (1.06 s load); the English run came right after it, so its prompt
processing may have been warm. Finance answers as an instruction profile: no finance adapter is accepted yet.
`demo.json` has the full record (model file, hardware, timings measured in the page).
