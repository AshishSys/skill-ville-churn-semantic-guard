# Semantic & Data Hygiene Audit Checklist

Use this checklist alongside `scripts/audit_schema_gaps.py` before running BigQuery ML training or exposing tables to an AI agent.

## 1. Coded / Cryptic Column Detection
- Flag columns ending in `_cd`, `_flg`, `_flag`, `_ind`, `_stat`, `_cat`, `_type_id`, or `_src_id`.
- **Action:** Do NOT assume integer code order (e.g., `1` = VIP vs `3` = VIP) or flag polarity (`Y`/`N` vs `1`/`0`). Require a Business Glossary term, column description in BigQuery, or Knowledge Catalog Context Set entry.

## 2. Data Quality Traps
- **Empty strings masquerading as NULLs:** Check both SQL `NULL` and `""` on string dimensions (e.g., `age_band`, `last_campaign_id`).
- **Negative / zero amounts:** Verify whether negative amounts represent returns, adjustments, or POS ingestion glitches; filter or flag using explicit business rules (never silent clipping).
- **Extreme outliers:** Flag numeric columns whose max exceeds `10x` the 95th percentile.

## 3. ML Training Guardrails
- **Imbalance:** If the minority class is `< 30%`, set `AUTO_CLASS_WEIGHTS = TRUE` and track **ROC AUC**, **Precision/Recall**, and **F1** instead of raw Accuracy alone.
- **Leakage:** Verify post-outcome columns (e.g., cancellation timestamp, refund payout after churn) are excluded from `v_*_features`.
- **Explainability:** Always enable `ENABLE_GLOBAL_EXPLAIN = TRUE` so stakeholders can verify whether cryptic coded columns dominate model attributions.

## 4. Unstructured Policy Grounding
- List external business documents required to answer revenue/retention questions correctly (e.g., refund policy PDFs, VIP tier rules, shipping SLAs).
- Ground them in **Cloud Storage + BigQuery Object Table + Knowledge Catalog Context Sets** before letting executive-facing agents answer policy questions.
