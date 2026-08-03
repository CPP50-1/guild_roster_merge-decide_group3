from __future__ import annotations

import argparse
import json
import os
from collections import OrderedDict
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict  # noqa: UP035

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
INTROSPECTION_DIR = ROOT / "sql" / "introspection"
DEFAULT_OUTPUT_DIR = ROOT / "exports"


ROSTER_QUERY = """
SELECT
    r.id AS roster_id,
    r.name AS roster_name,
    c.id AS character_id,
    c.name AS character_name,
    c.class_type,
    c.hp,
    c.base_hp,
    c.level,
    c.status
FROM roster r
LEFT JOIN character c
    ON c.roster_id = r.id
ORDER BY r.name, c.name;
"""


KPI_QUERIES: Mapping[str, str] = OrderedDict(
    [
        (
            "active_character_count",
            """
            SELECT COUNT(*) AS active_character_count
            FROM character
            WHERE status = 'Alive';
            """,
        ),
        (
            "in_progress_quest_count",
            """
            SELECT COUNT(*) AS in_progress_quest_count
            FROM character_quests
            WHERE status = 'in_progress';
            """,
        ),
        (
            "low_hp_character_count",
            """
            SELECT COUNT(*) AS low_hp_character_count
            FROM character
            WHERE hp <= GREATEST(1, base_hp / 4);
            """,
        ),
        (
            "low_stock_item_count",
            """
            SELECT COUNT(*) AS low_stock_item_count
            FROM character_items
            WHERE quantity <= 1;
            """,
        ),
    ]
)


LIST_QUERIES: Mapping[str, str] = OrderedDict(
    [
        (
            "characters_by_status",
            """
            SELECT
                name,
                class_type,
                hp,
                base_hp,
                level,
                status
            FROM character
            ORDER BY
                CASE status
                    WHEN 'Alive' THEN 1
                    WHEN 'Defeated' THEN 2
                    ELSE 3
                END,
                level DESC,
                name;
            """,
        ),
        (
            "items_by_rarity",
            """
            SELECT
                name,
                rarity,
                value
            FROM item
            ORDER BY
                CASE rarity
                    WHEN 'LEGENDARY' THEN 1
                    WHEN 'EPIC' THEN 2
                    WHEN 'RARE' THEN 3
                    WHEN 'UNCOMMON' THEN 4
                    WHEN 'COMMON' THEN 5
                    ELSE 6
                END,
                name;
            """,
        ),
        (
            "dungeon_floors_by_type",
            """
            SELECT
                d.name AS dungeon_name,
                df.sequence,
                df.floor_type
            FROM dungeon_floor df
            JOIN dungeon d
                ON d.id = df.dungeon_id
            ORDER BY
                d.name,
                CASE df.floor_type
                    WHEN 'Boss' THEN 1
                    WHEN 'Combat' THEN 2
                    WHEN 'Treasure' THEN 3
                    WHEN 'Empty' THEN 4
                    ELSE 5
                END,
                df.sequence;
            """,
        ),
        (
            "dungeon_results_by_result_type",
            """
            SELECT
                d.name AS dungeon_name,
                r.name AS roster_name,
                dr.result_type
            FROM dungeon_result dr
            JOIN dungeon d
                ON d.id = dr.dungeon_id
            JOIN roster r
                ON r.id = dr.roster_id
            ORDER BY
                CASE dr.result_type
                    WHEN 'Victory' THEN 1
                    WHEN 'Retreat' THEN 2
                    WHEN 'Defeat' THEN 3
                    ELSE 4
                END,
                d.name,
                r.name;
            """,
        ),
    ]
)


INTROSPECTION_FILES: Mapping[str, Path] = OrderedDict(
    [
        ("columns", INTROSPECTION_DIR / "schema_introspection_columns.sql"),
        ("constraints", INTROSPECTION_DIR / "schema_introspection_constraints.sql"),
        ("check_literals", INTROSPECTION_DIR / "schema_introspection_check_literals.sql"),
    ]
)


def load_query(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def query_to_rows(cursor, query: str) -> Dict[str, Any]:
    cursor.execute(query)
    columns = [column[0] for column in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return {"columns": columns, "rows": rows}


def export_group(cursor, queries: Mapping[str, str]) -> Dict[str, Any]:
    return {
        name: query_to_rows(cursor, query)
        for name, query in queries.items()
    }


def export_file(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def build_payload(conn) -> Dict[str, Any]:
    with conn.cursor() as cursor:
        introspection_queries = OrderedDict(
            (name, load_query(path)) for name, path in INTROSPECTION_FILES.items()
        )

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "roster": query_to_rows(cursor, ROSTER_QUERY),
            "kpis": export_group(cursor, KPI_QUERIES),
            "lists": export_group(cursor, LIST_QUERIES),
            "introspection": export_group(cursor, introspection_queries),
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export guild roster query results to JSON files."
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory where JSON export files will be written.",
    )
    return parser.parse_args()


def main() -> None:
    load_dotenv()
    args = parse_args()
    output_dir = Path(args.output_dir)

    connection = psycopg2.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )
    try:
        payload = build_payload(connection)
    finally:
        connection.close()

    export_file(output_dir / "roster.json", {
        "generated_at": payload["generated_at"],
        **payload["roster"],
    })
    export_file(output_dir / "kpis.json", {
        "generated_at": payload["generated_at"],
        "queries": payload["kpis"],
    })
    export_file(output_dir / "lists.json", {
        "generated_at": payload["generated_at"],
        "queries": payload["lists"],
    })
    export_file(output_dir / "introspection.json", {
        "generated_at": payload["generated_at"],
        "queries": payload["introspection"],
    })


if __name__ == "__main__":
    main()