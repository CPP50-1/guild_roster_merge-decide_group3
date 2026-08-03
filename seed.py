import os
import random
import psycopg2
from psycopg2.extras import RealDictCursor

from guild.models import Warrior, Mage, Rogue, Paladin, LoggedMage
from guild.items import Item, Rarity
from guild.quests import daily_quests, guild_quests, event_quests
from guild.roster import Roster

SUBCLASS_MAP = {"LoggedMage": "Mage"}


def base_class_name(c):
    name = type(c).__name__
    return SUBCLASS_MAP.get(name, name)


def get_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "guild_roster"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", "postgres"),
        cursor_factory=RealDictCursor,
    )


def main():
    conn = get_conn()
    conn.autocommit = False
    cur = conn.cursor()

    try:
        # --- 3. BEGIN ---
        cur.execute("BEGIN;")

        # --- 4. Insert roster ---
        roster_name = "Guild Alpha"
        cur.execute(
            "INSERT INTO roster (name) VALUES (%s) RETURNING id;",
            (roster_name,),
        )
        roster_id = cur.fetchone()["id"]
        print(f"Roster created: id={roster_id}")

        # --- 5. Insert characters ---
        chars = [
            Warrior("Grom", level=5),
            Mage("Jaina", level=4),
            Rogue("Valeera", level=3),
            Paladin("Uther", level=6),
            LoggedMage("Khadgar", level=5),
        ]
        roster = Roster(chars)

        char_ids = {}
        for c in roster:
            cur.execute(
                """
                INSERT INTO character (roster_id, name, class_type, hp, base_hp, level, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id;
                """,
                (
                    roster_id,
                    c.name,
                    base_class_name(c),
                    c.hp,
                    c.base_hp,
                    c.level,
                    "Alive" if c.hp > 0 else "Defeated",
                ),
            )
            cid = cur.fetchone()["id"]
            char_ids[c.name] = cid
            print(f"  Character {c.name} -> id={cid}")

        # --- 6. Insert items ---
        items = [
            Item("Iron Sword", Rarity.COMMON, 50),
            Item("Health Potion", Rarity.UNCOMMON, 30),
            Item("Mana Crystal", Rarity.RARE, 120),
            Item("Dragon Scale", Rarity.EPIC, 500),
            Item("Ashbringer", Rarity.LEGENDARY, 5000),
        ]
        item_ids = {}
        for it in items:
            cur.execute(
                "INSERT INTO item (name, rarity, value) VALUES (%s, %s, %s) RETURNING id;",
                (it.name, it.rarity.name, it.value),
            )
            iid = cur.fetchone()["id"]
            item_ids[it.name] = iid
            print(f"  Item {it.name} -> id={iid}")

        # --- 7. Insert quests ---
        all_quests = list(daily_quests()) + list(guild_quests()) + list(event_quests())
        quest_ids = {}
        for q in all_quests:
            cur.execute(
                "INSERT INTO quest (name, reward_gold, min_level) VALUES (%s, %s, %s) RETURNING id;",
                (q["name"], q["reward_gold"], q["min_level"]),
            )
            qid = cur.fetchone()["id"]
            quest_ids[q["name"]] = qid
            print(f"  Quest {q['name']} -> id={qid}")

        # --- 8. character_items (N-N) ---
        # Give each character 1-2 random items
        for cname, cid in char_ids.items():
            for _ in range(random.randint(1, 2)):
                iname = random.choice(list(item_ids.keys()))
                iid = item_ids[iname]
                qty = random.randint(1, 3)
                cur.execute(
                    """
                    INSERT INTO character_items (character_id, item_id, quantity)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (character_id, item_id) DO UPDATE SET quantity = character_items.quantity + EXCLUDED.quantity;
                    """,
                    (cid, iid, qty),
                )
                print(f"  {cname} <- {iname} x{qty}")

        # --- 9. character_quests (N-N) ---
        # Assign each character 1-2 quests they qualify for
        for cname, cid in char_ids.items():
            # Find quests where char.level >= min_level
            char_obj = next(c for c in chars if c.name == cname)
            eligible = [q for q in all_quests if char_obj.level >= q["min_level"]]
            for _ in range(random.randint(1, min(2, len(eligible)))):
                q = random.choice(eligible)
                qid = quest_ids[q["name"]]
                cur.execute(
                    """
                    INSERT INTO character_quests (character_id, quest_id, status)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (character_id, quest_id) DO NOTHING;
                    """,
                    (cid, qid, "assigned"),
                )
                print(f"  {cname} -> quest {q['name']}")

        # --- 10. Random extra data ---
        # Extra characters
        classes = [Warrior, Mage, Rogue]
        for i in range(20):
            cls = random.choice(classes)
            name = f"{cls.__name__}_{i}"
            level = random.randint(1, 10)
            c = cls(name, level=level)
            cur.execute(
                """
                INSERT INTO character (roster_id, name, class_type, hp, base_hp, level, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO NOTHING
                RETURNING id;
                """,
                (
                    roster_id,
                    c.name,
                    base_class_name(c),
                    c.hp,
                    c.base_hp,
                    c.level,
                    "Alive",
                ),
            )
            if cur.rowcount:
                print(f"  Extra char {c.name} added")

        # Extra items
        for i in range(15):
            name = f"Item_{i}"
            rarity = random.choice(list(Rarity))
            value = random.randint(10, 1000)
            cur.execute(
                "INSERT INTO item (name, rarity, value) VALUES (%s, %s, %s) ON CONFLICT (name) DO NOTHING;",
                (name, rarity.name, value),
            )

        # --- 11. COMMIT ---
        conn.commit()
        print("\n✅ Seed committed successfully!")

        # --- 12. Tests ---
        print("\n--- Test 1: CHECK constraint rollback ---")
        try:
            with conn.cursor() as c2:
                c2.execute("BEGIN;")
                # hp < 0 violates CHECK (hp >= 0)
                c2.execute(
                    "INSERT INTO character (roster_id, name, class_type, hp, base_hp, level, status) VALUES (%s, %s, %s, %s, %s, %s, %s);",
                    (roster_id, "BadChar", "Warrior", -10, 15, 1, "Alive"),
                )
                c2.execute("COMMIT;")
        except psycopg2.IntegrityError as e:
            conn.rollback()
            print(f"  Rollback OK: {e.pgcode} - {e.diag.message_primary}")

        print("\n--- Test 2: SQL Injection proof ---")
        malicious = "'; DROP TABLE character; --"
        try:
            with conn.cursor() as c2:
                # 1. SAFE: %s parameterization. mogrify() shows the exact SQL
                #    that would be sent to the server — the payload stays a
                #    quoted string literal, never parsed as SQL.
                safe_sql = "SELECT COUNT(*) AS n FROM character WHERE name = %s;"
                rendered = c2.mogrify(safe_sql, (malicious,)).decode()
                print(f"  [SAFE] parameterized SQL sent to server: {rendered}")
                c2.execute(safe_sql, (malicious,))
                n = c2.fetchone()["n"]
                print(f"  [SAFE] query executed, {n} row(s) matched, nothing dropped.")

                # 2. DANGEROUS: string concatenation splices the payload
                #    verbatim into the SQL string. We only build it and print
                #    it — executing it would actually run DROP TABLE.
                dangerous_sql = f"SELECT * FROM character WHERE name = '{malicious}';"
                print(f"  [DANGER] f-string concatenated SQL: {dangerous_sql}")
                if "DROP TABLE" in dangerous_sql:
                    print(
                        "  [DANGER] payload spliced verbatim — executing this "
                        "would DROP the 'character' table. NEVER build SQL by concatenation."
                    )
        except Exception as e:
            conn.rollback()
            print(f"  Error: {e}")

    except Exception as e:
        conn.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
