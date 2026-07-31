from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
EXPORTER = ROOT / "scripts" / "export_pipeline.py"


load_dotenv()


def test_export_pipeline_writes_all_category_files(tmp_path):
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

    subprocess.run(
        [
            sys.executable,
            str(EXPORTER),
            "--output-dir",
            str(tmp_path),
        ],
        check=True,
        cwd=ROOT,
        env=os.environ.copy(),
    )

    expected_files = {
        "roster.json",
        "kpis.json",
        "lists.json",
        "introspection.json",
    }
    assert {path.name for path in tmp_path.iterdir()} == expected_files

    roster = json.loads((tmp_path / "roster.json").read_text(encoding="utf-8"))
    kpis = json.loads((tmp_path / "kpis.json").read_text(encoding="utf-8"))
    lists = json.loads((tmp_path / "lists.json").read_text(encoding="utf-8"))
    introspection = json.loads((tmp_path / "introspection.json").read_text(encoding="utf-8"))

    assert "generated_at" in roster
    assert "columns" in roster
    assert "rows" in roster

    assert "generated_at" in kpis
    assert set(kpis["queries"]) == {
        "active_character_count",
        "in_progress_quest_count",
        "low_hp_character_count",
        "low_stock_item_count",
    }

    assert "generated_at" in lists
    assert set(lists["queries"]) == {
        "characters_by_status",
        "items_by_rarity",
        "dungeon_floors_by_type",
        "dungeon_results_by_result_type",
    }

    assert "generated_at" in introspection
    assert set(introspection["queries"]) == {
        "columns",
        "constraints",
        "check_literals",
    }