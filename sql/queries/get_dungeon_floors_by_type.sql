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