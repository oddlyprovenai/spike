# Checkpoint sweep: finance

Recipe `training/configs/finance.yaml`, trained at commit `a5f845a934b153b645e6fda0afa28ae246c05fdc` for 18510 iterations. Chosen on `finance-select, general-select` (the recipe's rule with the suites renamed), measured against the base model in one run (`training/runs/finance/sweep/select`).

| candidate | asked | iteration | scale | finance-select Δ pts (p) | general-select Δ pts | passes |
|---|---|---|---|---|---|---|
| spike-finance-it2400-s1 | 0.125 | 2400 | 1 | +1.50 (0.3135) | -1.50 | no |
| spike-finance-it4600-s1 | 0.25 | 4600 | 1 | +2.50 (0.04887) | -3.00 | no |
| spike-finance-it9200-s1 | 0.5 | 9200 | 1 | +0.33 (0.8877) | -2.25 | no |
| spike-finance-it18510-s0.5 | 1@0.5 | 18510 | 0.5 | +1.67 (0.2026) | -0.50 | no |

Chosen: none, no candidate passed.
- spike-finance-it2400-s1: finance-select: +1.50 pts (need ≥ 3.0), p = 0.3135 (need ≤ 0.05); general-select: -1.50 pts (max drop 1.5)
- spike-finance-it4600-s1: finance-select: +2.50 pts (need ≥ 3.0), p = 0.04887 (need ≤ 0.05); general-select: -3.00 pts (max drop 1.5)
- spike-finance-it9200-s1: finance-select: +0.33 pts (need ≥ 3.0), p = 0.8877 (need ≤ 0.05); general-select: -2.25 pts (max drop 1.5)
- spike-finance-it18510-s0.5: finance-select: +1.67 pts (need ≥ 3.0), p = 0.2026 (need ≤ 0.05); general-select: -0.50 pts (max drop 1.5)
