# Live QA: 20261206T153846Z

Server http://127.0.0.1:8743 · battery `live_qa.jsonl` · 53 cases: 33 pass, 3 fail, 17 to review · routing 43/43 · median 6.67 s

| category | pass | fail | review |
|---|---|---|---|
| business | 1 | 1 | 0 |
| code | 4 | 0 | 0 |
| complex | 1 | 0 | 1 |
| contracts | 1 | 0 | 0 |
| core | 2 | 0 | 1 |
| data | 3 | 0 | 0 |
| education | 0 | 0 | 2 |
| finance | 2 | 0 | 2 |
| law | 1 | 1 | 1 |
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

- **law-3** (law, route ['law']): no_error: timeout: no output for 900 s (last event: question); answered: empty answer
- **biz-1** (business, route ['business']): no_error: timeout: no output for 900 s (last event: question); answered: empty answer; contains:fortalezas: ; contains:debilidades: ; contains:oportunidades: ; contains:amenazas: 
- **project-1** (projects, route ['finance']): no_error: timeout: no output for 900 s (last event: question); answered: empty answer; number: wanted 4200.0, saw []

Answers to read: `results.jsonl` (status `review`, and every failure).
