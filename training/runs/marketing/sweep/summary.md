# Checkpoint sweep: marketing

Recipe `training/configs/marketing.yaml`, trained at commit `6fe0e307052a15afa4cb8a8ba7c64e024fef2c59` for 2991 iterations. Chosen on `marketing-pairwise-select, general-select` (the recipe's rule with the suites renamed), measured against the base model in one run (`training/runs/marketing/sweep/select`).

Pairwise selection: 48 teacher-written tasks of the run's valid split (`training/runs/marketing/sweep/select-prompts.jsonl`), judged by `mlx-community/Qwen3.6-35B-A3B-4bit` in both orders.

| candidate | asked | iteration | scale | marketing-pairwise-select win rate (sign test p) | general-select Δ pts | passes |
|---|---|---|---|---|---|---|
| spike-marketing-it400-s1 | 0.125 | 400 | 1 | 0.740 (3.4e-05) | -1.75 | no |
| spike-marketing-it800-s1 | 0.25 | 800 | 1 | 0.729 (5.9e-05) | +3.50 | yes |
| spike-marketing-it1400-s1 | 0.5 | 1400 | 1 | 0.750 (8e-06) | +2.50 | yes |
| spike-marketing-it2991-s0.5 | 1@0.5 | 2991 | 0.5 | 0.510 (1) | -0.75 | no |

Chosen: `spike-marketing-it1400-s1`
- spike-marketing-it400-s1: marketing-pairwise-select: win rate 0.740 (need ≥ 0.6), sign test p = 3.4e-05 (need ≤ 0.05); general-select: -1.75 pts (max drop 1.5)
- spike-marketing-it800-s1: marketing-pairwise-select: win rate 0.729 (need ≥ 0.6), sign test p = 5.9e-05 (need ≤ 0.05); general-select: +3.50 pts (max drop 1.5)
- spike-marketing-it1400-s1: marketing-pairwise-select: win rate 0.750 (need ≥ 0.6), sign test p = 8e-06 (need ≤ 0.05); general-select: +2.50 pts (max drop 1.5)
- spike-marketing-it2991-s0.5: marketing-pairwise-select: win rate 0.510 (need ≥ 0.6), sign test p = 1 (need ≤ 0.05); general-select: -0.75 pts (max drop 1.5)

**Final, on the acceptance suites (marketing-pairwise, general): ACCEPTED** (`training/runs/marketing/sweep/final`)
- marketing-pairwise: win rate 0.729 (need ≥ 0.6), sign test p = 0.003418 (need ≤ 0.05)
- general: -0.62 pts (max drop 1.5)
