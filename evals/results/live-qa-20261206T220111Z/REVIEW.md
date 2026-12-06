# Live QA round 3 (main 0e0b73f): review by the Mac

Automatic: 31 pass, 5 fail, 17 review; routing 43/43; median 5.8 s (round 2: 33/3/17, 6.67 s).
No stalls: live_qa now answers questions, so the three ask_user cases finish and are failed as needless asks.

## Failures
- law-2, law-3, biz-1: still ask before answering ("which country's GDPR?", "which autonomous community?",
  "do you have data on your academy?"). ask_user is now once per answer, but these questions are answerable as asked
  (law-3 even names Spain). The stricter description did not stop the ask; it may need a prompt rule ("answer first
  with stated assumptions, ask only if you cannot") or a training signal.
- project-2 (route core, called recall): ignored the project instruction "exactly one sentence, end with CACTUS"
  (three sentences, no CACTUS). Passed in rounds 1 and 2: flaky project-instruction following.
- proj-complex-1: `add` returns a new list instead of appending, so the check (`add(t,'a')` then `pending(t)`)
  fails. The prompt does not say whether add mutates; suggest the prompt say "modify todos in place" or the check
  use the return value. Not clearly a model error.
- project-1 now passes (read_file, "4.200 euros", 1.1 s).

## Review answers vs round 2
- Fixed: wri-1 ("Ayer fui al cine, pero no había entradas", correct), edu-1 (now says CO2; still routed to science),
  mkt-1 (no false superlative), proj-complex-2 (48 s, was 151 s).
- Still wrong: law-1 now cites Código Civil arts. 1357-1369 for arras (those are about the marital regime; arras are
  art. 1454): the citation guard does not catch wrong article numbers. med-1 improved (defines polidipsia correctly)
  but invents "Marejales excesivas" and writes "Poluria". mkt-3 still answers with its campaign-brief template.
- multi-1 still slow (114.5 s).
- Good: fin-3, fin-4, med-3, edu-2, wri-2, sec-3, core-1, tool-1, minds-1, multi-1 content.

Net (by my reading): 45 of 53 acceptable (31 pass + 14 good reviews; edu-1's content is right, only its route is
debatable), 8 not: law-2, law-3, biz-1 (needless asks), project-2, proj-complex-1 (ambiguous check), law-1, med-1, mkt-3.
Round 2 by the same reading: 44 of 53.
