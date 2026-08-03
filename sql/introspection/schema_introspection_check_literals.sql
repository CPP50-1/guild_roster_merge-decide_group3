SELECT
    cls.relname AS table_name,
    con.conname AS constraint_name,
    pg_get_constraintdef(con.oid) AS constraint_definition
FROM pg_constraint con
JOIN pg_class cls
    ON cls.oid = con.conrelid
JOIN pg_namespace nsp
    ON nsp.oid = cls.relnamespace
WHERE nsp.nspname = 'public'
  AND con.contype = 'c'
ORDER BY cls.relname, con.conname;