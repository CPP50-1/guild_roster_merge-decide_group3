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