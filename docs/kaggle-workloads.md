# Kaggle workload examples

Kaggle is an on-demand job service. The portable candidate does not launch
jobs yet. These examples describe proposed private templates and review
contracts. Existing private lab CPU and GPU runs are historical evidence,
not portable adapter acceptance.

| Template | Input | Acceptance |
|---|---|---|
| Synthetic benchmark | Fixed public-safe prompts, pinned model versions and generation settings | Per-prompt scores, load time, decode tokens/s and accelerator metadata |
| Batch inference | Generated records and a pinned model | Output count, deterministic record IDs and output digest |
| Data preparation | Synthetic CSV fixture | Row counts, schema and output checksum |

Before launch, review the private template revision, accelerator, maximum
runtime, available quota and cost policy. Store the returned job ID and
approved template revision. Poll that ID only, retrieve outputs and logs
after completion, verify the result, and return to standby. Never resubmit
on refresh. Do not send secrets or production data. A future adapter must
reject unsupported quota or accelerator requests and require explicit launch
approval. Record failure and unknown states separately.