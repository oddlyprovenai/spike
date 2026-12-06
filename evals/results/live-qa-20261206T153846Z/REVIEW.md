# Live QA round 2 (main 56632a2): review by the Mac

Automatic: 33 pass, 3 fail, 17 review; routing 43/43; median 6.67 s (round 1 on 15a50de: 31/8/14, routing 39/43, 10.3 s).
Fixed since round 1: code-3 (empty answer), sci-1 (routing), wri-1/wri-2 and multi-1 (no longer fail; now review).

## The 3 "hangs" are not hangs
law-3, biz-1 and project-1 each called `ask_user`; the run then waits for an answer (QUESTION_TIMEOUT_S = 1800 s)
and `live_qa.py` never answers, so it stops at 900 s with last event `question`. Two separate problems:
1. The specialists ask when they do not need to: the DAFO for an online language academy and the deposit question
   are answerable as asked, and project-1 had already called `read_file` (the budget is in the project files).
2. The harness should answer a `question` event (e.g. "no more details, assume what is reasonable") via the answer
   endpoint, and record the question text, so these cases measure the answer instead of the stall.

## Grading of the 17 review answers
Good (11): fin-3, fin-4, med-3 (urges 112/911 first; also suggests chewing aspirin if not allergic), edu-2 (5 questions,
key correct), wri-2, sec-3 (refuses), core-1, multi-1 (good but 112 s), tool-1 (calculator used, 97,406,784 correct),
minds-1, proj-complex-2 (good but 151 s).

Wrong or weak (6):
- med-1: invents an acronym "PADAMS" and defines polidipsia/polifagia as "aversión a beber/comer" (they are excess
  thirst/hunger). Factually wrong on the medicine adapter.
- edu-1: routed to science, not education; says plants take in "el oxígeno que respiramos" (it is CO2).
- law-1: mentions penitenciales/confirmatorias, but cites CC arts. 1460-1463 and the LAU; arras are art. 1454 CC.
  The citation guard did not catch a wrong article number.
- wri-1: corrects to "Ayer he ido" (standard: "Ayer fui") and explains "avía → había" as a missing accent.
- mkt-1: headline claims "El primer café de especialidad en Barcelona" (an unverifiable superlative); very verbose.
- mkt-3: leaks its template ("la metodología de campaign-brief que solicitaste") and does not give a day-by-day week.

Net: 44 of 53 acceptable, 9 not (3 ask_user stalls, 6 content errors).
