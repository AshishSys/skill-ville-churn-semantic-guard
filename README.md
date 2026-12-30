# Skill Ville Season 17 — `bqml-semantic-churn-audit`

> **Built on top of Code Vipassana Season 17 (Skill Ville):**
> - [Project 1: Agents for Data Scientists on Gemini](https://github.com/AbiramiSukumaran/project-01-data-science-agent)
> - [Project 2: Knowledge Catalog & Semantic Enrichment](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics)

A **reusable, GCP-project-agnostic Agent Skill** and zero-dependency pre-flight auditor that catches **cryptic coded columns**, **data quality traps**, and **class imbalance** *before* you train a BigQuery ML churn model—and hands off the exact gaps that belong in **Google Cloud Knowledge Catalog**.

## Repository Layout
```text
skill-ville-churn-semantic-guard/
├── README.md
├── BLOG_POST.md                                      # Technical write-up with verified metrics
├── skills/
│   └── bqml-semantic-churn-audit/
│       ├── SKILL.md                                  # Reusable Agent Skill definition
│       ├── references/
│       │   └── semantic_checklist.md                 # Remediation rules & Knowledge Catalog handoff
│       └── scripts/
│           └── audit_schema_gaps.py                  # Zero-dependency CSV pre-flight auditor
└── tests/
    └── test_skill.py                                 # Automated skill, CLI & zero-secret tests
```

## Quickstart

### 1. Run the Pre-Flight Auditor Locally (No Cloud Spend)
```bash
python3 skills/bqml-semantic-churn-audit/scripts/audit_schema_gaps.py path/to/csv_dir
```
Pass `--format json` for machine-readable output.

### 2. Install as an Agent Skill
Copy `skills/bqml-semantic-churn-audit/` into your project's `.agents/skills/` folder (or install via your agent IDE's skill loader), then prompt:
> *"Run the `bqml-semantic-churn-audit` skill on my churn dataset before training BQML."*

### 3. Run Tests
```bash
python3 tests/test_skill.py
```

## Verified Results on AuraRetail (Season 17 Project 1 + Project 2)
- Caught **12 actionable findings** across 4 tables (80,407 rows scanned) including `cust_tier_cd`, `chnl_src_id`, `rev_adj_flg`, 78 negative order glitches, `age_band` (3.9% missing), `csat_score` (6.2% missing), and `19.3%` churn imbalance.
- Trained `BOOSTED_TREE_CLASSIFIER` (`churn_boosted_tree_v1`) in BigQuery ML with `AUTO_CLASS_WEIGHTS = TRUE` and `ENABLE_GLOBAL_EXPLAIN = TRUE`:
  - **ROC AUC:** `0.8840` | **Accuracy:** `0.8460` | **F1:** `0.6638` | **Recall:** `0.7562` | **Precision:** `0.5914` | **Log Loss:** `0.4197`
- Paired with Project 2 Knowledge Catalog setup (3-identity IAM, policy PDF Object Table, Data Profiling + AutoDQ scans, and Business Glossary).

## Read the Blog Post
See **[`BLOG_POST.md`](./BLOG_POST.md)** for the full walkthrough and lessons learned.

## Security Note
This repository contains **zero credentials, project IDs, emails, or PII**. All cloud identifiers belong in a gitignored `.env`.
