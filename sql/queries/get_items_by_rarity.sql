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