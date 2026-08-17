# Model comparison

Source: results_v2.csv. Rows: 44. All local, cost 0.00, full data residency.

## By model and task

| model | task | cases | det pass avg | judge avg | judge spread avg | latency avg (s) |
|---|---|---|---|---|---|---|
| llama3.1:8b | defect_triage | 6 | 1.0 | 4.0 | 0.0 | 24.92 |
| llama3.1:8b | doc_from_change | 6 | 1.0 | 4.0 | 0.0 | 65.68 |
| llama3.1:8b | req_to_testcases_v2 | 10 | 0.94 | 3.97 | 0.05 | 79.24 |
| qwen2.5:7b | defect_triage | 6 | 1.0 | 4.0 | 0.0 | 24.93 |
| qwen2.5:7b | doc_from_change | 6 | 1.0 | 4.0 | 0.0 | 37.72 |
| qwen2.5:7b | req_to_testcases_v2 | 10 | 0.94 | 4.0 | 0.0 | 45.48 |

## By model

| model | cases | det pass avg | judge avg | judge spread avg | latency avg (s) |
|---|---|---|---|---|---|
| llama3.1:8b | 22 | 0.97 | 3.98 | 0.02 | 60.73 |
| qwen2.5:7b | 22 | 0.97 | 4.0 | 0.0 | 37.76 |
