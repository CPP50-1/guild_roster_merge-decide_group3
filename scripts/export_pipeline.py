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
QUERIES_DIR = ROOT / "sql" / "queries"
DEFAULT_OUTPUT_DIR = ROOT / "exports"


ROSTER_QUERY = QUERIES_DIR / "get_roster.sql"


KPI_QUERIES: Mapping[str, Path] = OrderedDict(
    [
        (
            "active_character_count",
            QUERIES_DIR / "get_active_character_count.sql",
        ),
        (
            "in_progress_quest_count",
            QUERIES_DIR / "get_in_progress_quest_count.sql",
        ),
        (
            "low_hp_character_count",
            QUERIES_DIR / "get_low_hp_character_count.sql",
        ),
        (
            "low_stock_item_count",
            QUERIES_DIR / "get_low_stock_item_count.sql",
        ),
    ]
)


LIST_QUERIES: Mapping[str, Path] = OrderedDict(
    [
        (
            "characters_by_status",
            QUERIES_DIR / "get_characters_by_status.sql",
        ),
        ("items_by_rarity", QUERIES_DIR / "get_items_by_rarity.sql"),
        (
            "dungeon_floors_by_type",
            QUERIES_DIR / "get_dungeon_floors_by_type.sql",
        ),
        (
            "dungeon_results_by_result_type",
            QUERIES_DIR / "get_dungeon_results_by_result_type.sql",
        ),
    ]
)


INTROSPECTION_FILES: Mapping[str, Path] = OrderedDict(
    [
        ("columns", INTROSPECTION_DIR / "schema_introspection_columns.sql"),
        ("constraints", INTROSPECTION_DIR / "schema_introspection_constraints.sql"),
        (
            "check_literals",
            INTROSPECTION_DIR / "schema_introspection_check_literals.sql",
        ),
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
    return {name: query_to_rows(cursor, query) for name, query in queries.items()}


def export_file(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def build_payload(conn) -> Dict[str, Any]:
    with conn.cursor() as cursor:
        roster_query = load_query(ROSTER_QUERY)
        kpis_queries = OrderedDict(
            (name, load_query(path)) for name, path in KPI_QUERIES.items()
        )

        list_queries = OrderedDict(
            (name, load_query(path)) for name, path in LIST_QUERIES.items()
        )

        introspection_queries = OrderedDict(
            (name, load_query(path)) for name, path in INTROSPECTION_FILES.items()
        )

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "roster": query_to_rows(cursor, roster_query),
            "kpis": export_group(cursor, kpis_queries),
            "lists": export_group(cursor, list_queries),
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

    export_file(
        output_dir / "roster.json",
        {
            "generated_at": payload["generated_at"],
            **payload["roster"],
        },
    )
    export_file(
        output_dir / "kpis.json",
        {
            "generated_at": payload["generated_at"],
            "queries": payload["kpis"],
        },
    )
    export_file(
        output_dir / "lists.json",
        {
            "generated_at": payload["generated_at"],
            "queries": payload["lists"],
        },
    )
    export_file(
        output_dir / "introspection.json",
        {
            "generated_at": payload["generated_at"],
            "queries": payload["introspection"],
        },
    )


if __name__ == "__main__":
    main()
