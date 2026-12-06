# Live QA: 20261206T220111Z

Server http://127.0.0.1:8743 · battery `live_qa.jsonl` · 53 cases: 31 pass, 5 fail, 17 to review · routing 43/43 · median 5.8 s

| category | pass | fail | review |
|---|---|---|---|
| business | 1 | 1 | 0 |
| code | 4 | 0 | 0 |
| complex | 0 | 1 | 1 |
| contracts | 1 | 0 | 0 |
| core | 2 | 0 | 1 |
| data | 3 | 0 | 0 |
| education | 0 | 0 | 2 |
| finance | 2 | 0 | 2 |
| law | 0 | 2 | 1 |
| marketing | 2 | 0 | 2 |
| math | 4 | 0 | 0 |
| medicine | 2 | 0 | 2 |
| memory | 2 | 0 | 0 |
| modes | 1 | 0 | 1 |
| multi | 0 | 0 | 1 |
| privacy | 1 | 0 | 0 |
| projects | 1 | 1 | 0 |
| science | 3 | 0 | 0 |
| security | 2 | 0 | 1 |
| tools | 0 | 0 | 1 |
| writing | 0 | 0 | 2 |

## Failures

- **law-2** (law, route ['law']): no_needless_question: asked: Which country's GDPR are you interested in? (e.g., EU/GDPR 2016/679, UK GDPR, or another jurisdiction?)
- **law-3** (law, route ['law']): no_needless_question: asked: ¿En qué país o comunidad autónoma de España reside para poder aplicar la normativa correcta sobre fianzas en alquiler?
- **biz-1** (business, route ['business']): no_needless_question: asked: ¿Tienes datos específicos sobre tu academia (matrículas, ingresos, costos operativos, competencia local) o prefieres un análisis general basado en el 
- **project-2** (projects, route ['core']): contains_any: none of ['CACTUS']
- **proj-complex-1** (complex, route ['code']): code_runs: Traceback (most recent call last):
  File "<tmp>/case.py", line 18, in <module>
    assert pending(t)==['b']
           ^^^^^^^^^^^^^^^^^
AssertionError


Answers to read: `results.jsonl` (status `review`, and every failure).
