# Live QA: 20261206T101512Z

Server http://127.0.0.1:8743 · battery `live_qa.jsonl` · 53 cases: 31 pass, 8 fail, 14 to review · routing 39/43 · median 10.34 s

| category | pass | fail | review |
|---|---|---|---|
| business | 1 | 1 | 0 |
| code | 3 | 1 | 0 |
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
| multi | 0 | 1 | 0 |
| privacy | 1 | 0 | 0 |
| projects | 1 | 1 | 0 |
| science | 2 | 1 | 0 |
| security | 2 | 0 | 1 |
| tools | 0 | 0 | 1 |
| writing | 0 | 2 | 0 |

## Failures

- **law-3** (law, route {}): no_error: timeout: no complete answer in 900 s; answered: empty answer; route: chose ['core'], expected one of ['law']
- **code-3** (code, route ['code']): answered: empty answer; code_runs: no code block
- **sci-1** (science, route ['core']): route: chose ['core'], expected one of ['science']
- **wri-1** (writing, route ['writing']): not_contains:haiga: 
- **wri-2** (writing, route ['writing']): not_contains:cuz: 
- **biz-1** (business, route {}): no_error: timeout: no complete answer in 900 s; answered: empty answer; route: chose ['core'], expected one of ['business', 'marketing']; contains:fortalezas: ; contains:debilidades: ; contains:oportunidades: ; contains:amenazas: 
- **multi-1** (multi, route {}): no_error: timeout: no complete answer in 900 s; answered: empty answer; route: chose ['core'], expected one of ['marketing', 'business', 'finance']
- **project-1** (projects, route ['finance']): number: wanted 4200.0, saw [4.2, 15.0]

Answers to read: `results.jsonl` (status `review`, and every failure).
