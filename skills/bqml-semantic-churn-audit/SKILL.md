---
name: bqml-semantic-churn-audit
description: >-
  Audits a BigQuery dataset for undocumented cryptic columns, null/outlier traps,
  and Knowledge Catalog readiness before training BigQuery ML churn models
  (BOOSTED_TREE_CLASSIFIER + Shapley explainability). Use when preparing customer
  churn datasets, verifying BQML feature hygiene, or bridging from Project 1
  (Gemini Data Science Agent) into Project 2 (Knowledge Catalog context sets).
---

# BigQuery ML Semantic & Churn Readiness Audit

Use this reusable Agent Skill to audit **any** BigQuery churn dataset before investing compute in model training, and to surface the semantic gaps that should move into **Google Cloud Knowledge Catalog**.

## Core Rules
1. **Zero secrets or hardcoded project IDs:** Load `PROJECT_ID`, `REGION`, `BQ_DATASET`, and `BQ_LOCATION` from `.env` (gitignored) or environment variables.
2. **Non-interactive IAM safety:** Always pass `--condition=None` on `gcloud projects add-iam-policy-binding`.
3. **Resource attribution:** Prefix `gcloud` calls with `CLOUDSDK_METRICS_ENVIRONMENT` and pass `--label` on supported `bq` subcommands (`query`, `load`, `mk`, `cp`, `update`).
4. **Never guess undocumented semantics:** Flag coded columns (`*_cd`, `*_flg`, `*_id`, `*_ind`, `*_stat`) and ask the owner or consult Knowledge Catalog before using them in business logic.

## Step-by-Step Workflow

### Step 1 — Local CSV / Schema Pre-Flight Audit
Run the bundled zero-dependency schema & trap auditor on exported CSVs (or a BigQuery `INFORMATION_SCHEMA.COLUMNS` JSON dump):

```bash
python3 scripts/audit_schema_gaps.py path/to/csv_dir
```

Review the generated Markdown/JSON report for:
- **Coded / cryptic columns** (`*_cd`, `*_flg`, `*_ind`, `*_stat`) lacking plain-English definitions
- **High-null / empty-string columns** (>2% missing values)
- **Negative or extreme outlier numeric values** (e.g., POS glitches or unadjusted reversals)
- **Target class imbalance** (e.g., churn rate <25% → enable `AUTO_CLASS_WEIGHTS = TRUE`)

See [`references/semantic_checklist.md`](./references/semantic_checklist.md) for severity definitions and remediation rules.

### Step 2 — Knowledge Catalog Readiness Check
Before promoting a feature view into ML training:
1. Verify **Data Profiling** and **AutoDQ** scans exist for the core fact and dimension tables (`gcloud dataplex datascans list --location="${REGION}" --project="${PROJECT_ID}"`).
2. Confirm unstructured policy documents (refund rules, SLA terms, VIP tier definitions) are indexed via a **Cloud Storage bucket + BigQuery Object Table** so agents don't hallucinate eligibility rules.
3. Map every flagged cryptic column from Step 1 to a **Business Glossary term** or **Knowledge Catalog Context Set** entry.

### Step 3 — BigQuery ML Baseline Training & Explainability
Train a `BOOSTED_TREE_CLASSIFIER` baseline with:
- `AUTO_CLASS_WEIGHTS = TRUE` when the target class is imbalanced
- `ENABLE_GLOBAL_EXPLAIN = TRUE` and `APPROX_GLOBAL_FEATURE_CONTRIB = TRUE`
- `EARLY_STOP = TRUE` and a held-out evaluation split (`DATA_SPLIT_METHOD = 'RANDOM'`, `DATA_SPLIT_EVAL_FRACTION = 0.2`)

Inspect and log:
1. `ML.EVALUATE` (ROC AUC, Accuracy, F1, Precision, Recall, Log Loss)
2. `ML.GLOBAL_EXPLAIN` (top 10–15 global churn drivers)
3. `ML.EXPLAIN_PREDICT` with `STRUCT(3 AS top_k_features)` for high-LTV at-risk customers

### Step 4 — Emit the Semantic Gap Handoff Report
Document clearly:
- Verified metrics from `ML.EVALUATE`
- Which cryptic columns materially affected predictions (`ML.GLOBAL_EXPLAIN`)
- Which external policy documents or glossary definitions are still missing (so the next step can publish them into a Knowledge Catalog Context Set)
