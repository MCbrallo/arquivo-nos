-- Créase a base á parte para non depender de POSTGRES_DB na imaxe PostGIS.
-- Execútase conectado a `postgres`, non a `arquivo_nos`.
SELECT 'CREATE DATABASE arquivo_nos'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'arquivo_nos')\gexec
