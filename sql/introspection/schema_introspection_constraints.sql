SELECT
    table_name,
    constraint_name,
    constraint_type,
    string_agg(column_name, ', ' ORDER BY ordinal_position) AS column_names
FROM information_schema.table_constraints tc
JOIN information_schema.key_column_usage kcu
    USING (constraint_name, table_schema, table_name)
WHERE tc.table_schema = 'public'
  AND tc.constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE')
GROUP BY table_name, constraint_name, constraint_type
ORDER BY table_name, constraint_type, constraint_name;