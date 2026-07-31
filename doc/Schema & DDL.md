# Schema & DDL

This document is the final schema reference for the implemented guild roster database. It records the structural decisions, the live PostgreSQL DDL, and the rationale behind the relationships and constraints that were kept in the final schema.

## 1. Decision Log -> Column Plan

Each entity keeps a `SERIAL` surrogate primary key, and natural identifiers are
protected with `UNIQUE` constraints.

<!-- mermaid code generated from the sql bellow using https://www.drawdb.app -->

```mermaid
erDiagram
	character }o--|| roster : references
	dungeon_floor }o--|| dungeon : references
	dungeon_result }o--|| dungeon : references
	dungeon_result }o--|| roster : references
	dungeon_log }o--|| dungeon_result : references
	character_items }o--|| character : references
	character_items }o--|| item : references
	character_quests }o--|| character : references
	character_quests }o--|| quest : references

	roster {
		SERIAL id
		VARCHAR(100) name
	}

	character {
		SERIAL id
		INTEGER roster_id
		VARCHAR(50) name
		VARCHAR(20) class_type
		INTEGER hp
		INTEGER base_hp
		INTEGER level
		VARCHAR(20) status
	}

	item {
		SERIAL id
		VARCHAR(100) name
		VARCHAR(20) rarity
		INTEGER value
	}

	quest {
		SERIAL id
		VARCHAR(100) name
		INTEGER reward_gold
		INTEGER min_level
	}

	dungeon {
		SERIAL id
		VARCHAR(100) name
		INTEGER floor_count
	}

	dungeon_floor {
		SERIAL id
		INTEGER dungeon_id
		INTEGER sequence
		VARCHAR(20) floor_type
	}

	dungeon_result {
		SERIAL id
		INTEGER dungeon_id
		INTEGER roster_id
		VARCHAR(20) result_type
	}

	dungeon_log {
		SERIAL id
		INTEGER dungeon_result_id
		INTEGER sequence
		TEXT log
	}

	character_items {
		INTEGER character_id
		INTEGER item_id
		INTEGER quantity
	}

	character_quests {
		INTEGER character_id
		INTEGER quest_id
		VARCHAR(20) status
		TIMESTAMP date_assigned
	}
```

<!--
### `roster`
- `id`: SERIAL PK
- `name`: VARCHAR(100) UNIQUE (natural identifier)

### `character`
- `id`: SERIAL PK
- `roster_id`: INTEGER FK -> `roster.id`, `ON DELETE CASCADE`
- `name`: VARCHAR(50) UNIQUE
- `class_type`: VARCHAR(20) CHECK IN (`Warrior`, `Mage`, `Rogue`, `Paladin`)
- `hp`: INTEGER CHECK (`>= 0`)
- `base_hp`: INTEGER CHECK (`> 0`)
- `level`: INTEGER CHECK (`>= 1 AND <= 100`)
- `status`: VARCHAR(20) CHECK IN (`Alive`, `Defeated`)

### `item`
- `id`: SERIAL PK
- `name`: VARCHAR(100) UNIQUE
- `rarity`: VARCHAR(20) CHECK IN (`COMMON`, `UNCOMMON`, `RARE`, `EPIC`, `LEGENDARY`)
- `value`: INTEGER CHECK (`>= 0`)

### `quest`
- `id`: SERIAL PK
- `name`: VARCHAR(100) UNIQUE
- `reward_gold`: INTEGER CHECK (`>= 0`)
- `min_level`: INTEGER CHECK (`>= 1`)

### `dungeon`
- `id`: SERIAL PK
- `name`: VARCHAR(100) UNIQUE
- `floor_count`: INTEGER CHECK (`>= 1`)

### `dungeon_floor`
- `id`: SERIAL PK
- `dungeon_id`: INTEGER FK -> `dungeon.id`, `ON DELETE CASCADE`
- `sequence`: INTEGER CHECK (`>= 1`)
- `floor_type`: VARCHAR(20) CHECK IN (`Combat`, `Boss`, `Treasure`, `Empty`)

### `dungeon_result`
- `id`: SERIAL PK
- `dungeon_id`: INTEGER FK -> `dungeon.id`, `ON DELETE CASCADE`
- `roster_id`: INTEGER FK -> `roster.id`, `ON DELETE CASCADE`
- `result_type`: VARCHAR(20) CHECK IN (`Victory`, `Defeat`, `Retreat`)

### `dungeon_log`
- `id`: SERIAL PK
- `dungeon_result_id`: INTEGER FK -> `dungeon_result.id`, `ON DELETE CASCADE`
- `sequence`: INTEGER CHECK (`>= 1`)
- `log`: TEXT NOT NULL

### `character_items` (junction table)
- `character_id`: INTEGER FK -> `character.id`, `ON DELETE CASCADE`
- `item_id`: INTEGER FK -> `item.id`, `ON DELETE CASCADE`
- `quantity`: INTEGER CHECK (`>= 1`)

### `character_quests` (junction table)
- `character_id`: INTEGER FK -> `character.id`, `ON DELETE CASCADE`
- `quest_id`: INTEGER FK -> `quest.id`, `ON DELETE CASCADE`
- `status`: VARCHAR(20) CHECK IN (`assigned`, `in_progress`, `completed`)
- `date_assigned`: TIMESTAMP
-->

### Cascade choice

`ON DELETE CASCADE` was kept intentionally for all foreign keys. In this domain,
an inventory row, quest assignment, dungeon floor, or result has no meaningful
existence once its parent record is removed, so cascading cleanup prevents
orphaned references and keeps the junction tables consistent.

## 2. DDL (`schema.sql`)

PostgreSQL does not create indexes on foreign keys automatically, so explicit
`CREATE INDEX` commands were kept for the FK columns that are used heavily in
joins and filtering. Constraint names follow the repository naming convention.

```sql
-- ============================================================================
-- 1. ENTITY TABLES
-- ============================================================================

CREATE TABLE roster (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    CONSTRAINT roster_name_key UNIQUE (name)
);

CREATE TABLE character (
    id SERIAL PRIMARY KEY,
    roster_id INTEGER NOT NULL,
    name VARCHAR(50) NOT NULL,
    class_type VARCHAR(20) NOT NULL,
    hp INTEGER NOT NULL,
    base_hp INTEGER NOT NULL,
    level INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL,
    CONSTRAINT character_roster_id_fkey FOREIGN KEY (roster_id) REFERENCES roster(id) ON DELETE CASCADE,
    CONSTRAINT character_name_key UNIQUE (name),
    CONSTRAINT character_class_type_check CHECK (class_type IN ('Warrior', 'Mage', 'Rogue', 'Paladin')),
    CONSTRAINT character_hp_check CHECK (hp >= 0),
    CONSTRAINT character_base_hp_check CHECK (base_hp > 0),
    CONSTRAINT character_level_check CHECK (level >= 1 AND level <= 100),
    CONSTRAINT character_status_check CHECK (status IN ('Alive', 'Defeated'))
);
CREATE INDEX idx_character_roster_id ON character(roster_id);

CREATE TABLE item (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    rarity VARCHAR(20) NOT NULL,
    value INTEGER NOT NULL,
    CONSTRAINT item_name_key UNIQUE (name),
    CONSTRAINT item_rarity_check CHECK (rarity IN ('COMMON', 'UNCOMMON', 'RARE', 'EPIC', 'LEGENDARY')),
    CONSTRAINT item_value_check CHECK (value >= 0)
);

CREATE TABLE quest (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    reward_gold INTEGER NOT NULL,
    min_level INTEGER NOT NULL,
    CONSTRAINT quest_name_key UNIQUE (name),
    CONSTRAINT quest_reward_gold_check CHECK (reward_gold >= 0),
    CONSTRAINT quest_min_level_check CHECK (min_level >= 1)
);

-- ============================================================================
-- 2. DUNGEON & ANALYTICS TABLES
-- ============================================================================

CREATE TABLE dungeon (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    floor_count INTEGER NOT NULL,
    CONSTRAINT dungeon_name_key UNIQUE (name),
    CONSTRAINT dungeon_floor_count_check CHECK (floor_count >= 1)
);

CREATE TABLE dungeon_floor (
    id SERIAL PRIMARY KEY,
    dungeon_id INTEGER NOT NULL,
    sequence INTEGER NOT NULL,
    floor_type VARCHAR(20) NOT NULL,
    CONSTRAINT dungeon_floor_dungeon_id_fkey FOREIGN KEY (dungeon_id) REFERENCES dungeon(id) ON DELETE CASCADE,
    CONSTRAINT dungeon_floor_sequence_check CHECK (sequence >= 1),
    CONSTRAINT dungeon_floor_type_check CHECK (floor_type IN ('Combat', 'Boss', 'Treasure', 'Empty'))
);
CREATE INDEX idx_dungeon_floor_dungeon_id ON dungeon_floor(dungeon_id);

CREATE TABLE dungeon_result (
    id SERIAL PRIMARY KEY,
    dungeon_id INTEGER NOT NULL,
    roster_id INTEGER NOT NULL,
    result_type VARCHAR(20) NOT NULL,
    CONSTRAINT dungeon_result_dungeon_id_fkey FOREIGN KEY (dungeon_id) REFERENCES dungeon(id) ON DELETE CASCADE,
    CONSTRAINT dungeon_result_roster_id_fkey FOREIGN KEY (roster_id) REFERENCES roster(id) ON DELETE CASCADE,
    CONSTRAINT dungeon_result_type_check CHECK (result_type IN ('Victory', 'Defeat', 'Retreat'))
);
CREATE INDEX idx_dungeon_result_dungeon_id ON dungeon_result(dungeon_id);
CREATE INDEX idx_dungeon_result_roster_id ON dungeon_result(roster_id);

CREATE TABLE dungeon_log (
    id SERIAL PRIMARY KEY,
    dungeon_result_id INTEGER NOT NULL,
    sequence INTEGER NOT NULL,
    log TEXT NOT NULL,
    CONSTRAINT dungeon_log_dungeon_result_id_fkey FOREIGN KEY (dungeon_result_id) REFERENCES dungeon_result(id) ON DELETE CASCADE,
    CONSTRAINT dungeon_log_sequence_check CHECK (sequence >= 1)
);
CREATE INDEX idx_dungeon_log_dungeon_result_id ON dungeon_log(dungeon_result_id);

-- ============================================================================
-- 3. JUNCTION / PIVOT TABLES (N-N RELATIONS)
-- ============================================================================

CREATE TABLE character_items (
    character_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    PRIMARY KEY (character_id, item_id),
    CONSTRAINT character_items_character_id_fkey FOREIGN KEY (character_id) REFERENCES character(id) ON DELETE CASCADE,
    CONSTRAINT character_items_item_id_fkey FOREIGN KEY (item_id) REFERENCES item(id) ON DELETE CASCADE,
    CONSTRAINT character_items_quantity_check CHECK (quantity >= 1)
);
-- (character_id is already indexed via PRIMARY KEY (character_id, item_id))
CREATE INDEX idx_character_items_item_id ON character_items(item_id);

CREATE TABLE character_quests (
    character_id INTEGER NOT NULL,
    quest_id INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'assigned',
    date_assigned TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (character_id, quest_id),
    CONSTRAINT character_quests_character_id_fkey FOREIGN KEY (character_id) REFERENCES character(id) ON DELETE CASCADE,
    CONSTRAINT character_quests_quest_id_fkey FOREIGN KEY (quest_id) REFERENCES quest(id) ON DELETE CASCADE,
    CONSTRAINT character_quests_status_check CHECK (status IN ('assigned', 'in_progress', 'completed'))
);
CREATE INDEX idx_character_quests_character_id ON character_quests(character_id);
CREATE INDEX idx_character_quests_quest_id ON character_quests(quest_id);
```

## 3. Decision Log

1. **The schema was normalized rather than flattened.**
   Entity, analytics, and junction data stay in separate tables so joins remain explicit and the export pipeline can introspect the real relationships.

2. **Foreign-key indexes were kept where they help joins and filters.**
   Indexes were retained on FK columns that are used frequently in joins or lookups, including `character.roster_id`, `dungeon_floor.dungeon_id`, `dungeon_result.dungeon_id`, `dungeon_result.roster_id`, `dungeon_log.dungeon_result_id`, `character_items.item_id`, `character_quests.character_id`, and `character_quests.quest_id`.

3. **Redundant indexes on PK-leading columns were removed from the final plan.**
   Composite primary keys already index their leading column, so the extra `character_items(character_id)` index from the early draft was not kept in the final schema.

4. **Constraint-driven form values remain part of the schema.**
   The allowed values for categorical form fields are encoded in `CHECK` constraints so the introspection queries can export them directly for the frontend.

5. **Defaults were preserved for workflow metadata.**
   `character_quests.status` still defaults to `'assigned'` and `character_quests.date_assigned` still defaults to `CURRENT_TIMESTAMP` to keep new quest assignments valid and timestamped.

6. **The exporter reads the live schema instead of duplicating it.**
   The database introspection queries and export pipeline were added so downstream JSON output can stay synchronized with `schema.sql`.

## 4. Notes for Future Changes

- Update [schema.sql](../schema.sql) first when the database changes, then refresh the introspection and export outputs.
- Keep this document aligned with the live DDL so it remains a useful single source of truth for the team.
