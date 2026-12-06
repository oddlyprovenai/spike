# M14 follow-up: the two misreads of M16's hand check, fixed and re-scored (Mac, 2026-12-06)

Extractor change (`training/spike_train/metrics.py`, tests in `tests/test_training.py`):
- **#8** (medmcqa b3aa72de, base): `extract_option_text` took "we must examine … each option:" plus the next bullet
  ("**Rifampicin (A):** …") as a stated answer. A cue whose text continues on a list item is now skipped.
- **#23** (mmlu-pro-health 6636, base): the answer opens with `**B**` and a `**Justification:**` heading, then calls
  other statements true ("(Option C is correct)"). When an answer opens with a lone letter and a Justification /
  Explanation / Rationale / Reasoning heading, that letter is read, unless a later explicit pick ("the correct choice
  is A", "we select option B", "option A is the answer") or a "Therefore …" / "Conclusion: …" line naming exactly one
  option ("**E**", "(Option A)") revises it. An explicit "Answer: X" still wins over everything, as before.
Both answers now parse as B (gold B).

## Effect: copies re-scored with `evals/run_eval.py --rescore` (no model run; the accepted runs are untouched)

| run | suite (pooled) | variant | before (M14 main) | after | Δ vs base before → after | verdict |
|---|---|---|---|---|---|---|
| medicine `sweep/final` | medicine | base | 0.324 | **0.522** | | |
| | medicine | spike-medicine-it13270-s0.5 | 0.670 | 0.670 | +34.56 → **+14.80** (p≈0) | still accepted |
| | general | base | 0.637 | 0.644 | | |
| | general | spike-medicine-it13270-s0.5 | 0.631 | 0.631 | −0.62 → **−1.25** (limit −1.5) | still accepted |
| marketing `sweep/final-general` | general | base | 0.560 | 0.565 | | |
| | general | spike-marketing-it1400-s1 | 0.554 | 0.555 | −0.62 → **−1.00** | still accepted |
| finance round 3 `sweep/select` | general-select | it13375-s0.5 | 0.583 | 0.593 | −6.00 → −5.00 | still rejected |
| | finance-select | it13375-s0.5 | 0.772 | 0.772 | +6.83 | |
| finance round 2 `sweep-default/select` | (12 rows changed, all adapter rows that were unparsed) | | | | | still rejected |

Rows whose parsed letter changed: medicine 844 of 6,236 (all base: 628 were unparsed, 216 read another letter);
finance round 3: 7; finance round 2 default: 12; marketing general: 5.

**What this means:** the base model very often answers medicine questions as `**X**` + `**Justification:**`, and the
old reader missed or misread those. So the base was under-scored: the medicine adapter's real gain on this suite is
about **+15 points**, not +35. The adapter is unchanged (0.670); its gate still passes. The general-knowledge cost of
both accepted adapters is slightly larger than reported (−1.25 medicine, −1.00 marketing), still inside −1.5.

## Hand check (30 answers sampled from the changed medicine rows, seed 7, plus all 16 that flipped to wrong)
- 30/30 sampled: the new letter is the one the answer opens with or concludes on (8 wrong→right with a new letter,
  6 wrong→another wrong letter, 8 unparsed→right, 8 unparsed→wrong).
- The 16 that went right→wrong: in 13 the answer opens with the new letter and never revises it (the old letter came
  from a per-option mention: luck). 3 are truncated at max_tokens mid-deliberation (17ac8fd0, mmlu 6253, 6666) and
  name no final pick; the opening letter is the only stated answer. Two others found here (mmlu 6506 "Conclusion: …
  is **E**", 6673 "Therefore … (Option A) would be") were fixed by the Therefore/Conclusion rule before this run.
