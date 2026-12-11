"""Tests for the post-migration validation suite.

The key idea: migrate cleanly, then deliberately corrupt the database in 10
known ways ("seeded faults") and confirm the validator catches every one.
"""
import json
import sqlite3

import pytest

import db
from generate_legacy_data import generate_configs
from transform import transform_record
from validation import validate


@pytest.fixture
def migrated(tmp_path):
    """50 generated legacy configs, migrated into a fresh SQLite DB."""
    source = tmp_path / "legacy"
    generate_configs(source, count=50, seed=42)
    db_path = str(tmp_path / "cloud.db")
    with db.session(db_path) as conn:
        for path in sorted(source.glob("*.json")):
            db.upsert_customer(conn, transform_record(json.loads(path.read_text())))
    return source, db_path


# (name, SQL that corrupts the DB, expected issue kind, affected customer)
SEEDED_FAULTS = [
    ("missing_record",
     "DELETE FROM customers WHERE customer_id = 'C005'",
     "missing_record", "C005"),
    ("truncated_name",
     "UPDATE customers SET name = substr(name, 1, 3) WHERE customer_id = 'C010'",
     "name_mismatch", "C010"),
    ("wrong_email",
     "UPDATE customers SET email = 'wrong@example.com' WHERE customer_id = 'C011'",
     "email_mismatch", "C011"),
    ("wrong_plan",
     "UPDATE customers SET plan_tier = 'nonexistent' WHERE customer_id = 'C012'",
     "plan_tier_mismatch", "C012"),
    ("wrong_channel_count",
     "UPDATE customers SET max_channels = max_channels + 1 WHERE customer_id = 'C013'",
     "max_channels_mismatch", "C013"),
    ("channels_wrong_type",
     "UPDATE customers SET max_channels = 'twelve' WHERE customer_id = 'C014'",
     "type_mismatch", "C014"),
    ("flipped_active_flag",
     "UPDATE customers SET is_active = 1 - is_active WHERE customer_id = 'C015'",
     "is_active_mismatch", "C015"),
    ("wrong_region",
     "UPDATE customers SET region = 'XX' WHERE customer_id = 'C016'",
     "region_mismatch", "C016"),
    ("wrong_date",
     "UPDATE customers SET created_at = '1999-01-01' WHERE customer_id = 'C017'",
     "created_at_mismatch", "C017"),
    ("orphan_record",
     "INSERT INTO customers VALUES ('C999', 'Ghost', 'g@example.com', 'gold', 1, 'IN', 1, '2020-01-01')",
     "unexpected_record", "C999"),
]


def run_sql(db_path, sql):
    conn = sqlite3.connect(db_path)
    conn.execute(sql)
    conn.commit()
    conn.close()


def detected(issues, customer_id, kind):
    return any(i.customer_id == customer_id and i.kind == kind for i in issues)


def test_clean_migration_has_no_issues(migrated):
    source, db_path = migrated
    assert validate(source, db_path) == []


@pytest.mark.parametrize(
    "name, sql, kind, customer_id",
    SEEDED_FAULTS,
    ids=[f[0] for f in SEEDED_FAULTS],
)
def test_detects_each_seeded_fault(migrated, name, sql, kind, customer_id):
    source, db_path = migrated
    run_sql(db_path, sql)
    issues = validate(source, db_path)
    assert detected(issues, customer_id, kind), f"fault '{name}' was NOT detected"


def test_all_seeded_faults_detected_together(migrated):
    """The 10/10 check: apply every fault at once and make sure none is missed."""
    source, db_path = migrated
    for _, sql, _, _ in SEEDED_FAULTS:
        run_sql(db_path, sql)

    issues = validate(source, db_path)
    missed = [name for name, _, kind, cid in SEEDED_FAULTS if not detected(issues, cid, kind)]

    assert len(SEEDED_FAULTS) == 10
    assert missed == [], f"faults missed by the validator: {missed}"


def test_schema_mismatch_detected(migrated, tmp_path):
    source, _ = migrated
    bad_db = str(tmp_path / "bad_schema.db")
    conn = sqlite3.connect(bad_db)
    conn.execute("CREATE TABLE customers (customer_id TEXT, name TEXT)")
    conn.commit()
    conn.close()

    issues = validate(source, bad_db)
    assert [i.kind for i in issues] == ["schema_mismatch"]
