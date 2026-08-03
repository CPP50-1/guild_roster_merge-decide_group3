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