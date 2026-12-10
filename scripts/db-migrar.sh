#!/usr/bin/env bash
# Levanta a base e aplica todas as migracións en orde.
#
# OLLO co arranque: a imaxe PostGIS executa initdb cun servidor TEMPORAL,
# corre os seus scripts de inicialización e despois PÁRAO para arrancar o
# definitivo. Se te fías de `pg_isready`, conectas ao temporal e a túa sesión
# morre a metade cun "terminating connection due to administrator command".
# Por iso agardamos primeiro pola liña de log que marca o fin da inicialización.
set -euo pipefail
export MSYS_NO_PATHCONV=1          # Git Bash non debe tocar as rutas /migrations

CONTEDOR=arquivo-nos-db
BASE=arquivo_nos

cd "$(dirname "$0")/.."
docker compose up -d

echo "Agardando a que a base remate de inicializarse..."
for _ in $(seq 1 90); do
  logs=$(docker logs "$CONTEDOR" 2>&1 || true)
  # Nun contedor xa inicializado non aparece a liña de init, pero tampouco hai
  # servidor temporal: abonda con que acepte conexións de xeito estable.
  if grep -q "PostgreSQL init process complete" <<<"$logs" \
     || ! grep -q "PostgreSQL Database directory appears to contain a database" <<<"$logs"; then
    if docker exec "$CONTEDOR" pg_isready -U postgres >/dev/null 2>&1; then
      sleep 2
      docker exec "$CONTEDOR" pg_isready -U postgres >/dev/null 2>&1 && break
    fi
  elif docker exec "$CONTEDOR" pg_isready -U postgres >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

for f in db/migrations/*.sql; do
  nome=$(basename "$f")
  if [[ "$nome" == 0000_* ]]; then
    docker exec "$CONTEDOR" psql -U postgres -q -v ON_ERROR_STOP=1 -f "/migrations/$nome"
  else
    docker exec "$CONTEDOR" psql -U postgres -d "$BASE" -q -v ON_ERROR_STOP=1 -f "/migrations/$nome"
  fi
  echo "  aplicada  $nome"
done

echo
docker exec "$CONTEDOR" psql -U postgres -d "$BASE" -At -c \
  "select count(*) || ' táboas · ' || (select string_agg(extname,', ' order by extname) from pg_extension)
   from information_schema.tables
   where table_schema='public' and table_type='BASE TABLE' and table_name <> 'spatial_ref_sys'"
