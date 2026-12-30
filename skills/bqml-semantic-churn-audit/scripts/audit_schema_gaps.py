#!/usr/bin/env python3
"""Zero-dependency pre-flight semantic & data hygiene auditor for churn datasets.

Scans a directory of CSV files (or a single CSV file) and reports:
  1. Cryptic/coded columns (*_cd, *_flg, *_ind, *_stat, *_src_id) needing Knowledge Catalog terms
  2. Missing / empty-string percentages per column
  3. Negative numeric values and extreme outliers (> 10x p95)
  4. Binary target class balance (e.g., churned)
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

CRYPTIC_RE = re.compile(r"(_cd|_flg|_flag|_ind|_stat|_src_id)$", re.IGNORECASE)
MISSING_TOKENS = {"", "null", "none", "na", "n/a", "nan"}
TARGET_CANDIDATES = {"churned", "is_churned", "churn_flag", "label", "target"}


def try_float(value: str) -> float | None:
    try:
        return float(value)
    except ValueError:
        return None


def audit_csv(csv_path: Path, max_rows: int = 100_000) -> dict[str, Any]:
    with csv_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        total = 0
        missing_counts = {c: 0 for c in fieldnames}
        numeric_values: dict[str, list[float]] = {c: [] for c in fieldnames}
        distinct_samples: dict[str, set[str]] = {c: set() for c in fieldnames}
        non_numeric = set()

        for row in reader:
            total += 1
            for col in fieldnames:
                raw = (row.get(col) or "").strip()
                if raw.lower() in MISSING_TOKENS:
                    missing_counts[col] += 1
                    continue
                if len(distinct_samples[col]) < 12:
                    distinct_samples[col].add(raw)
                if col not in non_numeric:
                    num = try_float(raw)
                    if num is None:
                        non_numeric.add(col)
                        numeric_values[col].clear()
                    else:
                        numeric_values[col].append(num)
            if total >= max_rows:
                break

    findings: list[dict[str, Any]] = []
    target_balance: dict[str, Any] | None = None

    for col in fieldnames:
        miss_pct = (missing_counts[col] / total * 100.0) if total else 0.0
        is_cryptic = bool(CRYPTIC_RE.search(col))
        if is_cryptic:
            findings.append({
                "severity": "HIGH",
                "type": "CRYPTIC_COLUMN",
                "column": col,
                "detail": f"Coded column lacks self-describing semantics; sample values={sorted(distinct_samples[col])[:6]}",
                "recommendation": "Map to a Knowledge Catalog Business Glossary term / Context Set entry.",
            })
        if miss_pct >= 2.0:
            findings.append({
                "severity": "MEDIUM",
                "type": "MISSING_VALUES",
                "column": col,
                "detail": f"{missing_counts[col]:,}/{total:,} ({miss_pct:.1f}%) missing or empty strings",
                "recommendation": "Handle explicitly in feature view & add AutoDQ completeness rule.",
            })
        vals = numeric_values.get(col) or []
        if vals and col not in non_numeric:
            neg_count = sum(1 for v in vals if v < 0)
            if neg_count > 0:
                findings.append({
                    "severity": "HIGH",
                    "type": "NEGATIVE_VALUES",
                    "column": col,
                    "detail": f"{neg_count:,} negative values detected (min={min(vals):.2f})",
                    "recommendation": "Verify if returns, reversals, or ingestion glitches; filter explicitly in SQL.",
                })
            svals = sorted(vals)
            p95 = svals[int(0.95 * (len(svals) - 1))]
            max_v = svals[-1]
            if p95 > 0 and max_v > 10.0 * p95:
                findings.append({
                    "severity": "MEDIUM",
                    "type": "EXTREME_OUTLIER",
                    "column": col,
                    "detail": f"max={max_v:.2f} exceeds 10x p95 ({p95:.2f})",
                    "recommendation": "Inspect top rows for data-entry glitches or wholesale bulk orders.",
                })
            if col.lower() in TARGET_CANDIDATES and set(vals).issubset({0.0, 1.0}):
                pos = sum(1 for v in vals if v == 1.0)
                rate = pos / len(vals)
                target_balance = {
                    "column": col,
                    "positive_count": pos,
                    "total_labeled": len(vals),
                    "positive_rate": round(rate, 4),
                    "imbalanced": rate < 0.30 or rate > 0.70,
                }
                if target_balance["imbalanced"]:
                    findings.append({
                        "severity": "INFO",
                        "type": "CLASS_IMBALANCE",
                        "column": col,
                        "detail": f"Positive rate={rate:.1%} ({pos:,}/{len(vals):,})",
                        "recommendation": "Set AUTO_CLASS_WEIGHTS = TRUE and evaluate ROC AUC / F1 / PR-AUC.",
                    })

    return {
        "table": csv_path.stem,
        "rows_scanned": total,
        "columns": len(fieldnames),
        "target_balance": target_balance,
        "findings": findings,
    }


def render_markdown(reports: list[dict[str, Any]]) -> str:
    lines = ["# Semantic & Data Hygiene Audit Report", ""]
    total_findings = sum(len(r["findings"]) for r in reports)
    lines.append(f"Scanned **{len(reports)}** table(s); found **{total_findings}** actionable finding(s).")
    lines.append("")
    for r in reports:
        lines.append(f"## `{r['table']}` ({r['rows_scanned']:,} rows, {r['columns']} columns)")
        if not r["findings"]:
            lines.append("- No semantic or hygiene traps detected.")
        else:
            lines.append("| Severity | Type | Column | Detail | Next Action |")
            lines.append("|---|---|---|---|---|")
            for f in r["findings"]:
                lines.append(
                    f"| {f['severity']} | `{f['type']}` | `{f['column']}` | {f['detail']} | {f['recommendation']} |"
                )
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit CSV datasets for semantic gaps and ML hygiene traps.")
    parser.add_argument("path", type=Path, help="CSV file or directory containing CSV files")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--max-rows", type=int, default=100_000)
    args = parser.parse_args()

    if not args.path.exists():
        print(f"Error: path not found: {args.path}", file=sys.stderr)
        return 1

    csv_files = [args.path] if args.path.is_file() else sorted(args.path.glob("*.csv"))
    if not csv_files:
        print(f"Error: no CSV files found under {args.path}", file=sys.stderr)
        return 1

    reports = [audit_csv(p, max_rows=args.max_rows) for p in csv_files]
    if args.format == "json":
        print(json.dumps(reports, indent=2))
    else:
        print(render_markdown(reports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
