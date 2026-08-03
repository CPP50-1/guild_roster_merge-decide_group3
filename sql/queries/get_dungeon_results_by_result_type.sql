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