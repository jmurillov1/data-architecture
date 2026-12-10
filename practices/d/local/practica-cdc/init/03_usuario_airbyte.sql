CREATE USER airbyte WITH PASSWORD 'airbyte';
GRANT CONNECT ON DATABASE comercial_andina TO airbyte;
GRANT USAGE  ON SCHEMA public TO airbyte;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO airbyte;
-- tablas que se creen en el futuro también serán legibles
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO airbyte;
