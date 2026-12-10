-- =============================================================================
-- Arquivo Nós — 0002 — Busca semántica e documentos
-- =============================================================================
-- Require pgvector. Usa a imaxe construída con db/Dockerfile, non a oficial.
--
-- IMPORTANTE (§19): estes vectores serven para RECUPERAR documentos, nunca
-- para calcular. Poboacións, distancias, superficies e series saen sempre de
-- consultas deterministas, non do modelo lingüístico nin da busca vectorial.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE document (
  id            uuid PRIMARY KEY,
  uri           text NOT NULL UNIQUE,
  titulo        text NOT NULL,
  tipo          text NOT NULL,                 -- 'dog','boe','noticia','arquivo','artigo'
  autor         text,
  medio         text,
  -- §9: a data do documento e a data do feito que narra non son a mesma cousa.
  published_at  timestamptz,
  occurred_at   tstzrange,
  url           text,
  -- §18: nunca o texto íntegro dun contido protexido. Só o extracto permitido.
  extracto      text,
  texto_completo_permitido boolean NOT NULL DEFAULT false,
  texto         text,
  idioma        text,
  source_id     uuid NOT NULL REFERENCES source(id),
  ingestion_id  uuid REFERENCES ingestion(id),
  licenza_id    text,
  CONSTRAINT documento_respecta_dereitos CHECK (
    texto IS NULL OR texto_completo_permitido
  )
);
CREATE INDEX document_published_idx ON document (published_at DESC);
CREATE INDEX document_tipo_idx ON document (tipo);

-- Fragmentos vectorizados para recuperación.
CREATE TABLE document_chunk (
  id           uuid PRIMARY KEY,
  document_id  uuid NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  orde         int NOT NULL,
  texto        text NOT NULL,
  embedding    vector(1024),
  UNIQUE (document_id, orde)
);
CREATE INDEX document_chunk_vec ON document_chunk
  USING hnsw (embedding vector_cosine_ops);

-- §18: xeolocalización dun documento con precisión declarada. Nunca finxir
-- un punto exacto cando só sabemos a provincia.
CREATE TABLE document_lugar (
  document_id  uuid NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  place_id     uuid NOT NULL REFERENCES place(id),
  precision    precision_lugar NOT NULL,
  PRIMARY KEY (document_id, place_id)
);

-- Agrupación de coberturas mediáticas nun mesmo acontecemento (§18).
CREATE TABLE document_evento (
  document_id  uuid NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  event_id     uuid NOT NULL REFERENCES event(id) ON DELETE CASCADE,
  papel        text NOT NULL DEFAULT 'cobertura',  -- 'fonte_orixinal','republicacion',
                                                   -- 'cobertura','opinion','correccion',
                                                   -- 'comunicado_institucional'
  PRIMARY KEY (document_id, event_id)
);
