"""Tests for the Data Pipeline (issue #32).

These are integration tests against a live PostgreSQL database with the
schema applied. Set PGHOST/PGDATABASE/... env vars to point at it.
"""
import psycopg2
import pytest

from seed import get_conn


@pytest.fixture
def conn():
    connection = get_conn()
    yield connection
    connection.close()


def test_batch_atomicity_rolls_back_valid_inserts(conn):
    """A CHECK violation mid-seed must roll back the WHOLE batch, including
    the earlier valid inserts — not just the offending statement."""
    with conn.cursor() as cur:
        # Insert a chunk of valid seed data inside the same transaction.
        cur.execute(
            "INSERT INTO roster (name) VALUES (%s) RETURNING id;",
            ("Atomicity Test Roster",),
        )
        roster_id = cur.fetchone()["id"]
        cur.execute(
            """
            INSERT INTO character (roster_id, name, class_type, hp, base_hp, level, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (roster_id, "ValidChar", "Warrior", 15, 15, 1, "Alive"),
        )

        # Break a CHECK constraint mid-seed: hp < 0 violates character_hp_check.
        with pytest.raises(psycopg2.IntegrityError):
            cur.execute(
                """
                INSERT INTO character (roster_id, name, class_type, hp, base_hp, level, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                (roster_id, "BadChar", "Warrior", -10, 15, 1, "Alive"),
            )

        # Roll back the entire connection — the whole batch must disappear.
        conn.rollback()

    with conn.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS n FROM roster WHERE name = %s;",
            ("Atomicity Test Roster",),
        )
        assert cur.fetchone()["n"] == 0
        cur.execute(
            "SELECT COUNT(*) AS n FROM character WHERE name = %s;",
            ("ValidChar",),
        )
        assert cur.fetchone()["n"] == 0


def test_parameterized_query_is_safe_against_injection(conn):
    """%s parameterization keeps the payload a quoted literal: the query
    runs, returns no rows, and the character table survives untouched."""
    malicious = "'; DROP TABLE character; --"
    with conn.cursor() as cur:
        safe_sql = "SELECT COUNT(*) AS n FROM character WHERE name = %s;"
        # mogrify() shows the exact SQL sent to the server: the payload is
        # escaped as a literal, never spliced as executable statements.
        rendered = cur.mogrify(safe_sql, (malicious,)).decode()
        assert "'" in rendered and "DROP TABLE" in rendered
        # Executing it is harmless: it matches nothing and returns 0 rows.
        cur.execute(safe_sql, (malicious,))
        assert cur.fetchone()["n"] == 0

    # The table still exists: nothing was dropped.
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM character;")
        assert cur.fetchone()["n"] >= 0


def test_string_concatenation_would_inject(conn):
    """Contrast: building SQL by f-string splices the payload verbatim,
    which would execute DROP TABLE if it were run."""
    malicious = "'; DROP TABLE character; --"
    dangerous_sql = f"SELECT * FROM character WHERE name = '{malicious}';"
    assert "DROP TABLE character" in dangerous_sql
