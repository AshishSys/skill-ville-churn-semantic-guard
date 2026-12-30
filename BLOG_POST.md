# Bridging the 5:00 PM Semantic Gap: Turning BigQuery ML Churn Models into a Reusable Agent Skill

*Built for **Code Vipassana Season 17 — Skill Ville (Agentic Data Science on Google Cloud)** on top of [Project 1](https://github.com/AbiramiSukumaran/project-01-data-science-agent) and [Project 2](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics).*

---

## Why Models Succeed While Agents Still Guess

During Project 1 (**AuraRetail** — 5,000 customers, 29,300 orders, 2,493 support tickets, and 43,614 web events), BigQuery ML makes it remarkably fast to go from raw CSVs to an explainable churn model. After enabling the required APIs, loading `auraretail_ds`, creating `v_customer_churn_features` and `v_daily_region_revenue`, and running `BOOSTED_TREE_CLASSIFIER` (`churn_boosted_tree_v1`) with `AUTO_CLASS_WEIGHTS = TRUE` and `ENABLE_GLOBAL_EXPLAIN = TRUE`, my live BigQuery Studio evaluation reported:

| Metric (`threshold = 0.5000`) | Value |
|---|---|
| **ROC AUC** | `0.8840` |
| **Accuracy** | `0.8460` |
| **F1 score** | `0.6638` |
| **Recall** | `0.7562` |
| **Precision** | `0.5914` |
| **Log loss** | `0.4197` |

Yet a schema with strong predictive signal (`ROC AUC 0.8840`) still leaves AI agents blind to **business meaning**. If a stakeholder asks *"Which Enterprise VIPs qualify for an exception under our refund policy?"*, the model cannot tell you whether `cust_tier_cd = 1` or `cust_tier_cd = 3` is Enterprise VIP, why `rev_adj_flg = 'Y'` exists, or what is written inside an external PDF policy. That gap is exactly what Project 2 solves with **Google Cloud Knowledge Catalog** (Data Profiling, AutoDQ, BigQuery Object Tables over policy PDFs, and Business Glossaries).

---

## What I Built: `bqml-semantic-churn-audit`

To make that Project 1 → Project 2 handoff repeatable on *any* churn dataset, I created a standalone, zero-dependency Agent Skill: **[`skills/bqml-semantic-churn-audit/SKILL.md`](skills/bqml-semantic-churn-audit/SKILL.md)** with an executable auditor at **[`scripts/audit_schema_gaps.py`](skills/bqml-semantic-churn-audit/scripts/audit_schema_gaps.py)**.

Running it locally before touching cloud compute:

```bash
python3 skills/bqml-semantic-churn-audit/scripts/audit_schema_gaps.py path/to/data/generated
```

### Real Audit Output on AuraRetail (80,407 rows across 4 tables)

Without any hardcoded table names or domain assumptions, the script automatically flagged **12 actionable findings**:

- **`customers` (5,000 rows, 11 columns)**
  - `HIGH` — `CRYPTIC_COLUMN`: `cust_tier_cd` (sample values `['1', '2', '3']`)
  - `HIGH` — `CRYPTIC_COLUMN`: `chnl_src_id` (sample values `['10', '20', '30', '40']`)
  - `MEDIUM` — `MISSING_VALUES`: `age_band` (`194/5,000`, `3.9%` missing/empty strings)
  - `MEDIUM` — `MISSING_VALUES`: `last_campaign_id` (`2,132/5,000`, `42.6%` missing/empty strings)
  - `INFO` — `CLASS_IMBALANCE`: `churned` (`965/5,000`, `19.3%` positive rate → enable `AUTO_CLASS_WEIGHTS = TRUE`)
- **`orders` (29,300 rows, 11 columns)**
  - `HIGH` — `NEGATIVE_VALUES`: `gross_amount_usd` & `net_amount_usd` (`78` negative rows, min `-990.84`)
  - `MEDIUM` — `EXTREME_OUTLIER`: `gross_amount_usd` (max `12,829.09` > 10× p95 `611.69`), `discount_usd` (max `966.26` > 10× p95 `49.92`), `net_amount_usd` (max `12,829.09` > 10× p95 `574.00`)
  - `HIGH` — `CRYPTIC_COLUMN`: `rev_adj_flg` (sample values `['N', 'Y']`)
- **`support_tickets` (2,493 rows, 7 columns)**
  - `MEDIUM` — `MISSING_VALUES`: `csat_score` (`154/2,493`, `6.2%` missing/empty strings)
- **`web_events` (43,614 rows, 6 columns)**
  - Clean — no semantic or hygiene traps detected.

Every `HIGH` `CRYPTIC_COLUMN` finding maps straight into **Knowledge Catalog Business Glossary terms / Context Sets**, and every `NEGATIVE_VALUES` or `MISSING_VALUES` finding maps straight into **AutoDQ rules** and explicit SQL view guards.

---

## Two Real Repo Fixes Caught Along the Way

Running `tests/validate_project.py` across the Season 17 repositories also surfaced two real issues worth contributing back upstream:

1. **Missing `--condition=None` in Project 1 IAM setup:** `infra/01_enable_apis_and_iam.sh` called `gcloud projects add-iam-policy-binding` without `--condition=None`, even though Project 1's own `troubleshooting.md` noted it was already fixed and Projects 2–5 explicitly enforce `--condition=None` in their test suites.
2. **Broken `docs/BLOG_POST.md` check in `validate_project.py` & `README.md`:** A fresh clone failed validation because `docs/BLOG_POST.md` is not tracked in the repo while the article is published on Medium. Pointing `README.md` to the live Medium URL and updating `validate_project.py` makes the repo pass cleanly out of the box.

---

## Reproducing Safely on Your Own Project

1. Keep project IDs, regions, and emails in a gitignored `.env`—never commit secrets or real identifiers.
2. Pass `--condition=None` on every non-interactive `gcloud projects add-iam-policy-binding` call.
3. Run `bqml-semantic-churn-audit` locally first (`0` cloud spend) before enabling BigQuery ML or Knowledge Catalog scans.
4. Pair `AUTO_CLASS_WEIGHTS = TRUE` and `ENABLE_GLOBAL_EXPLAIN = TRUE` with Knowledge Catalog Data Profiles, AutoDQ, and unstructured policy Object Tables so both your **models** and your **agents** agree on business definitions.

---

*Happy building in Skill Ville! Fork or install `skills/bqml-semantic-churn-audit` to audit your own churn pipelines before training.*
