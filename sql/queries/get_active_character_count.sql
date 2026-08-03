SELECT 
    COUNT(*) AS active_character_count
FROM character
WHERE status = 'Alive';