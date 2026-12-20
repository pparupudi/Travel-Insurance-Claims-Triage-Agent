"""Load the travel-insurance claims data (data/*.json) into SQLite.

One table per file, with primary keys and foreign keys to the parent table.
List fields go into child tables, one row per item: exclusions -> policy_exclusions,
documents -> claim_documents. Dates stay ISO text (YYYY-MM-DD). All inserts are
parameterised. Each run rebuilds claims.db, so row counts are the same every time.

Rebuild the database:  uv run python database.py
"""

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "claims.db"

SCHEMA = """
CREATE TABLE customers (
    customer_id    TEXT PRIMARY KEY,
    name           TEXT NOT NULL,
    email          TEXT,
    phone          TEXT,
    country        TEXT,
    date_of_birth  TEXT,
    customer_since TEXT,
    policy_id      TEXT
);

CREATE TABLE policies (
    policy_id     TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers(customer_id),
    plan          TEXT,
    purchase_date TEXT NOT NULL,
    start_date    TEXT NOT NULL,
    end_date      TEXT NOT NULL,
    trip_cost_usd REAL,
    status        TEXT NOT NULL
);

CREATE TABLE policy_exclusions (
    policy_id TEXT NOT NULL REFERENCES policies(policy_id),
    exclusion TEXT NOT NULL,
    PRIMARY KEY (policy_id, exclusion)
);

CREATE TABLE claim_history (
    history_id     TEXT PRIMARY KEY,
    customer_id    TEXT NOT NULL REFERENCES customers(customer_id),
    claim_type     TEXT NOT NULL,
    transport_mode TEXT NOT NULL,
    incident_date  TEXT NOT NULL,
    amount_usd     REAL NOT NULL,
    decision       TEXT NOT NULL
);

CREATE TABLE claims (
    claim_id       TEXT PRIMARY KEY,
    customer_id    TEXT NOT NULL REFERENCES customers(customer_id),
    policy_id      TEXT NOT NULL REFERENCES policies(policy_id),
    transport_mode TEXT NOT NULL,
    incident_date  TEXT NOT NULL,
    filed_date     TEXT NOT NULL,
    amount_usd     REAL NOT NULL,
    description    TEXT NOT NULL
);

CREATE TABLE claim_documents (
    claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    document TEXT NOT NULL,
    PRIMARY KEY (claim_id, document)
);
"""


@contextmanager
def connect(db_path: Path = DB_PATH):
    """Open the database with rows readable by column name; commit on success."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _load(name: str) -> list[dict]:
    with open(DATA_DIR / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def build_database(db_path: Path = DB_PATH) -> None:
    """Create claims.db from scratch from data/*.json (deletes any previous copy)."""
    db_path.unlink(missing_ok=True)
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)

        conn.executemany(
            "INSERT INTO customers VALUES (:customer_id, :name, :email, :phone, :country,"
            " :date_of_birth, :customer_since, :policy_id)",
            _load("customers"),
        )
        policies = _load("policies")
        conn.executemany(
            "INSERT INTO policies VALUES (:policy_id, :customer_id, :plan, :purchase_date,"
            " :start_date, :end_date, :trip_cost_usd, :status)",
            policies,
        )
        conn.executemany(
            "INSERT INTO policy_exclusions VALUES (?, ?)",
            [(p["policy_id"], e) for p in policies for e in p["exclusions"]],
        )
        conn.executemany(
            "INSERT INTO claim_history VALUES (:history_id, :customer_id, :claim_type,"
            " :transport_mode, :incident_date, :amount_usd, :decision)",
            _load("claim_history"),
        )
        claims = _load("test_claims")
        conn.executemany(
            "INSERT INTO claims VALUES (:claim_id, :customer_id, :policy_id, :transport_mode,"
            " :incident_date, :filed_date, :amount_usd, :description)",
            claims,
        )
        conn.executemany(
            "INSERT INTO claim_documents VALUES (?, ?)",
            [(c["claim_id"], doc) for c in claims for doc in c["documents"]],
        )


if __name__ == "__main__":
    build_database()
    with connect() as conn:
        for table in ["customers", "policies", "policy_exclusions", "claim_history", "claims",
                      "claim_documents"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table:<18} {count:>4} rows")
    print(f"Built {DB_PATH}")
