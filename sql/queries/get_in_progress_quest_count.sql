SELECT 
    COUNT(*) AS in_progress_quest_count
FROM character_quests
WHERE status = 'in_progress';