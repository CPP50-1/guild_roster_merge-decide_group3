SELECT 
    COUNT(*) AS low_stock_item_count
FROM character_items
WHERE quantity <= 1;