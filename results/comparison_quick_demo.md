# Model comparison

Source: results_cpu_quick.csv. Rows: 6. All local, cost 0.00, full data residency.

## By model and task

| model | task | cases | det pass avg | judge avg | judge spread avg | latency avg (s) |
|---|---|---|---|---|---|---|
| llama3.1:8b | defect_triage | 2 | 1.0 | 4.0 | 0.0 | 31.68 |
| llama3.1:8b | doc_from_change | 2 | 1.0 | 4.5 | 0.0 | 66.86 |
| llama3.1:8b | req_to_testcases | 2 | 0.0 | 4.0 | 0.0 | 75.52 |

## By model

| model | cases | det pass avg | judge avg | judge spread avg | latency avg (s) |
|---|---|---|---|---|---|
| llama3.1:8b | 6 | 0.67 | 4.17 | 0.0 | 58.02 |
