SELECT 
    COUNT(*) AS low_hp_character_count
FROM character
WHERE hp <= GREATEST(1, base_hp / 4);