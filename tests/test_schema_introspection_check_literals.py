import os
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

"""
To run this test:

start Postgres with `docker compose up -d`
if needed, apply the schema with `docker compose exec -T db psql -U devuser -d guild_roster < schema.sql`
install test dependencies with `.venv/bin/python -m pip install -r requirements-dev.txt`
run only this test with `.venv/bin/python -m pytest tests/test_schema_introspection_check_literals.py -v`
"""

load_dotenv()

ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "introspection" / "schema_introspection_check_literals.sql"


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


def test_schema_introspection_check_literals_contract():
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
        "constraint_definition",
    ]

    assert len(rows) == 16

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
    }

    expected_rows = {
        (
            "character",
            "character_class_type_check",
            "CHECK (((class_type)::text = ANY ((ARRAY['Warrior'::character varying, 'Mage'::character varying, 'Rogue'::character varying, 'Paladin'::character varying])::text[])))",
        ),
        (
            "character",
            "character_status_check",
            "CHECK (((status)::text = ANY ((ARRAY['Alive'::character varying, 'Defeated'::character varying])::text[])))",
        ),
        (
            "item",
            "item_rarity_check",
            "CHECK (((rarity)::text = ANY ((ARRAY['COMMON'::character varying, 'UNCOMMON'::character varying, 'RARE'::character varying, 'EPIC'::character varying, 'LEGENDARY'::character varying])::text[])))",
        ),
        (
            "character_quests",
            "character_quests_status_check",
            "CHECK (((status)::text = ANY ((ARRAY['assigned'::character varying, 'in_progress'::character varying, 'completed'::character varying])::text[])))",
        ),
    }
    assert expected_rows.issubset(set(rows))