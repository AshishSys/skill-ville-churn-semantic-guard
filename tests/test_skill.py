#!/usr/bin/env python3
"""Validation suite for skill-ville-churn-semantic-guard (zero external deps)."""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_MD = ROOT / "skills" / "bqml-semantic-churn-audit" / "SKILL.md"
AUDITOR = ROOT / "skills" / "bqml-semantic-churn-audit" / "scripts" / "audit_schema_gaps.py"

FORBIDDEN_PATTERNS = [
    (r"gdp-event-[a-z0-9]+", "Personal GCP project ID leaked"),
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key pattern detected"),
    (r"-----BEGIN (RSA |EC )?PRIVATE KEY-----", "Private key block detected"),
    (r"gh[pousr]_[A-Za-z0-9]{20,}", "GitHub token pattern detected"),
    (r"ya29\.[0-9A-Za-z\-_]+", "OAuth access token detected"),
    (r"[A-Za-z0-9._%+-]+@gmail\.com", "Personal Gmail address leaked"),
]


def test_skill_frontmatter() -> None:
    text = SKILL_MD.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "SKILL.md must begin with YAML frontmatter"
    assert "name: bqml-semantic-churn-audit" in text
    assert "description:" in text
    print("[PASS] SKILL.md frontmatter verified")


def test_auditor_cli() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        sample = Path(tmpdir) / "customers.csv"
        with sample.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "cust_tier_cd", "age_band", "amount", "churned"])
            for i in range(100):
                age = "" if i < 5 else "25-34"
                amt = -20 if i == 0 else (5000 if i == 1 else 10)
                w.writerow([f"C{i}", (i % 3) + 1, age, amt, 1 if i < 20 else 0])

        res = subprocess.run(
            [sys.executable, str(AUDITOR), str(sample), "--format", "json"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(res.stdout)
        types = {f["type"] for f in data[0]["findings"]}
        expected = {"CRYPTIC_COLUMN", "MISSING_VALUES", "NEGATIVE_VALUES", "EXTREME_OUTLIER", "CLASS_IMBALANCE"}
        assert expected.issubset(types), f"Missing finding types: {expected - types}"
    print("[PASS] audit_schema_gaps.py detected all 5 finding categories")


def test_zero_secrets() -> None:
    scanned = 0
    for path in ROOT.rglob("*"):
        if path.is_dir() or ".git" in path.parts or path.name == "test_skill.py":
            continue
        if path.suffix.lower() not in {".md", ".py", ".sh", ".json", ".txt", ""}:
            continue
        content = path.read_text(encoding="utf-8", errors="ignore")
        scanned += 1
        for pat, msg in FORBIDDEN_PATTERNS:
            assert not re.search(pat, content), f"SECURITY FAIL in {path.relative_to(ROOT)}: {msg}"
    print(f"[PASS] Zero-secret & zero-PII scan passed across {scanned} files")


def main() -> None:
    test_skill_frontmatter()
    test_auditor_cli()
    test_zero_secrets()
    print("\nALL SKILL TESTS PASSED!")


if __name__ == "__main__":
    main()
