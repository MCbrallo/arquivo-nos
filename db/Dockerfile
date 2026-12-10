# PostGIS + pgvector na mesma instancia.
#
# A imaxe oficial postgis/postgis non trae pgvector, e a oficial pgvector/pgvector
# non trae PostGIS. Arquivo Nós precisa as dúas: xeometría para o territorio e
# vectores para a busca semántica de "Pregúntalle a Galicia" (§13, §19).
FROM postgis/postgis:17-3.5

RUN apt-get update \
 && apt-get install -y --no-install-recommends postgresql-17-pgvector \
 && rm -rf /var/lib/apt/lists/*
