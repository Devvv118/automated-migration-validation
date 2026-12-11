"""Post-migration validation: compare legacy source files against the cloud DB.

Usage:
    python validation.py --source legacy_configs --db cloud.db
"""
import argparse
import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

from db import COLUMNS
from transform import transform_record

FIELDS = [c for c in COLUMNS if c != "customer_id"]


@dataclass
class Issue:
    customer_id: str
    kind: str
    detail: str


def load_expected(source_dir):
    """Build the records we expect to find in the DB from the legacy files."""
    expected = {}
    for path in sorted(Path(source_dir).glob("*.json")):
        record = transform_record(json.loads(path.read_text()))
        record["is_active"] = int(record["is_active"])  # DB stores booleans as 0/1
        expected[record["customer_id"]] = record
    return expected


def validate(source_dir, db_path):
    """Return a list of Issue objects. An empty list means the migration is clean."""
    expected = load_expected(source_dir)
    issues = []

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        # 1. Schema check
        found_cols = [r["name"] for r in conn.execute("PRAGMA table_info(customers)")]
        if sorted(found_cols) != sorted(COLUMNS):
            return [Issue("-", "schema_mismatch", f"expected columns {COLUMNS}, found {found_cols}")]

        # 2. Load what is actually in the DB
        rows = conn.execute(
            "SELECT *, typeof(max_channels) AS max_channels_type FROM customers"
        ).fetchall()
        actual = {row["customer_id"]: row for row in rows}
    finally:
        conn.close()

    # 3. Missing records, type problems, value mismatches
    for customer_id, exp in expected.items():
        row = actual.get(customer_id)
        if row is None:
            issues.append(Issue(customer_id, "missing_record", "not found in database"))
            continue

        if row["max_channels_type"] != "integer":
            issues.append(
                Issue(customer_id, "type_mismatch",
                      f"max_channels stored as {row['max_channels_type']}, expected integer")
            )

        for field in FIELDS:
            if row[field] != exp[field]:
                issues.append(
                    Issue(customer_id, f"{field}_mismatch",
                          f"expected {exp[field]!r}, found {row[field]!r}")
                )

    # 4. Records in the DB that should not be there
    for customer_id in actual:
        if customer_id not in expected:
            issues.append(Issue(customer_id, "unexpected_record", "in database but not in source"))

    return issues


def main():
    parser = argparse.ArgumentParser(description="Validate a migration against its source files.")
    parser.add_argument("--source", default="legacy_configs")
    parser.add_argument("--db", default="cloud.db")
    args = parser.parse_args()

    issues = validate(args.source, args.db)
    if not issues:
        print("VALIDATION PASSED: no issues found")
        return 0

    print(f"VALIDATION FAILED: {len(issues)} issue(s)")
    for issue in issues:
        print(f"  [{issue.kind}] {issue.customer_id}: {issue.detail}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
