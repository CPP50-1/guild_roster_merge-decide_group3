import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

"""
To run this test:

start Postgres with `docker compose up -d`
if needed, apply the schema with `docker compose exec -T db psql -U devuser -d guild_roster < schema.sql`
install test dependencies with `.venv/bin/python -m pip install -r requirements-dev.txt`
run only this test with `.venv/bin/python -m pytest tests/test_schema_introspection_constraints.py -v`
"""

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "introspection" / "schema_introspection_constraints.sql"


def run_query():
    conn = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(SQL_FILE.read_text(encoding="utf-8"))
            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()
    finally:
        conn.close()

    return columns, rows


def test_schema_introspection_constraints_contract():
    import unittest

    missing = [
        key
        for key in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
        if key not in os.environ
    ]
    if missing:
        raise unittest.SkipTest(
            f"Database not configured (missing env vars: {', '.join(missing)})"
        )

    try:
        columns, rows = run_query()
    except psycopg2.OperationalError as exc:
        raise unittest.SkipTest(f"Database not reachable: {exc}")
    assert columns == [
        "table_name",
        "constraint_name",
        "constraint_type",
        "column_names",
    ]

    assert len(rows) == 24

    table_names = {row[0] for row in rows}
    assert table_names == {
        "character",
        "character_items",
        "character_quests",
        "dungeon",
        "dungeon_floor",
        "dungeon_log",
        "dungeon_result",
        "item",
        "quest",
        "roster",
    }

    expected_rows = {
        ("character", "character_pkey", "PRIMARY KEY", "id"),
        ("character", "character_name_key", "UNIQUE", "name"),
        ("character", "character_roster_id_fkey", "FOREIGN KEY", "roster_id"),
        ("character_items", "character_items_pkey", "PRIMARY KEY", "character_id, item_id"),
        (
            "character_quests",
            "character_quests_pkey",
            "PRIMARY KEY",
            "character_id, quest_id",
        ),
        ("dungeon_result", "dungeon_result_roster_id_fkey", "FOREIGN KEY", "roster_id"),
        ("roster", "roster_name_key", "UNIQUE", "name"),
    }
    assert expected_rows.issubset(set(rows))