-- =============================================================================
-- Arquivo Nós — 0001 — Núcleo do modelo de coñecemento
-- =============================================================================
-- Implementa §8 (entidades), §9 (modelo temporal) e §10 (Place Registry).
--
-- Tres invariantes que atravesan todo o esquema:
--
--   1. O NOME NUNCA É CLAVE. Todo ten `uri` estable e `id` UUID inmutable.
--   2. NINGUNHA AFIRMACIÓN SEN PROBA. Toda táboa de contido ten que poder
--      chegar a `source` a través de `claim` ou dun campo `fonte_id`.
--   3. O TEMPO TEN CINCO EIXES DISTINTOS e non se poden confundir:
--      cando ocorreu · cando se observou · cando se publicou ·
--      cando entrou en vigor · cando o incorporamos nós.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;     -- busca difusa de topónimos
CREATE EXTENSION IF NOT EXISTS unaccent;    -- 'A Coruña' ≈ 'a coruna'
-- pgvector vai en 0002 porque non vén na imaxe postgis/postgis: obriga a
-- construír a nosa (db/Dockerfile). Sepárase para que quen só queira o núcleo
-- territorial poida traballar coa imaxe oficial sen tocar nada.

-- -----------------------------------------------------------------------------
-- Vocabularios controlados
-- -----------------------------------------------------------------------------

-- §3.2: unha lenda nunca pode aparecer como un feito histórico.
-- Esta enumeración é o mecanismo que o impide a nivel de base de datos.
CREATE TYPE clase_evidencia AS ENUM (
  'dato_oficial',
  'evidencia_documental',
  'evidencia_satelital',
  'investigacion_academica',
  'testemuño',
  'tradicion_oral',
  'lenda',
  'interpretacion',
  'inferencia_automatizada',
  'informacion_disputada',
  'informacion_non_verificada'
);

CREATE TYPE nivel_confianza AS ENUM ('alta', 'media', 'baixa', 'descoñecida');

CREATE TYPE tipo_lugar AS ENUM (
  'comunidade','provincia','comarca','concello','parroquia','entidade','nucleo',
  'barrio','rio','praia','monte','ria','illa','edificio','castro','monumento','punto'
);

-- §18: precisión da xeolocalización dunha mención. Nunca finxir un punto.
CREATE TYPE precision_lugar AS ENUM (
  'punto_confirmado','concello_confirmado','comarca_probable',
  'provincia','galicia_xeral','ambiguo'
);

-- §5.11 / §31: estado real dun proxecto. Prohibido colapsar isto nun booleano.
CREATE TYPE estado_proxecto AS ENUM (
  'proposto','informacion_publica','autorizado','contratado',
  'en_execucion','completado','cancelado'
);

-- -----------------------------------------------------------------------------
-- Procedencia: a táboa da que colga toda a credibilidade do sistema
-- -----------------------------------------------------------------------------

CREATE TABLE source (
  id                  uuid PRIMARY KEY,
  uri                 text NOT NULL UNIQUE,      -- p.ex. 'gal:fonte:ideg-limites-administrativos'
  autoridade          text NOT NULL,
  nome                text NOT NULL,
  tipo                text NOT NULL,
  endpoint            text,
  licenza_id          text NOT NULL,
  licenza_url         text,
  atribucion          text,                      -- literal obrigatorio, se o hai
  comercial           boolean,
  transformacion      boolean,
  redistribucion      boolean,
  compartir_igual     boolean NOT NULL DEFAULT false,
  fiabilidade         nivel_confianza NOT NULL DEFAULT 'descoñecida',
  cobertura_espacial  text,
  cobertura_temporal  daterange,
  frecuencia          text,
  estado              text NOT NULL,
  ultima_sincronia    timestamptz,
  CONSTRAINT source_licenza_non_baleira CHECK (length(trim(licenza_id)) > 0)
);

COMMENT ON TABLE source IS
  'Rexistro mestre de fontes. Espello en base de datos de data/fontes.yaml, '
  'que segue a ser a fonte de verdade editable a man.';

-- Cada resposta bruta que entrou no sistema (capa bronze, §12).
CREATE TABLE ingestion (
  id              uuid PRIMARY KEY,
  source_id       uuid NOT NULL REFERENCES source(id),
  peticion_url    text NOT NULL,
  http_status     int,
  bytes           bigint,
  sha256          char(64) NOT NULL,
  ruta_bronze     text NOT NULL,
  ingested_at     timestamptz NOT NULL DEFAULT now(),
  observed_at     timestamptz,
  published_at    timestamptz,
  notas           text
);
CREATE INDEX ON ingestion (source_id, ingested_at DESC);
CREATE INDEX ON ingestion (sha256);

-- -----------------------------------------------------------------------------
-- Place Registry (§10)
-- -----------------------------------------------------------------------------

CREATE TABLE place (
  id            uuid PRIMARY KEY,
  uri           text NOT NULL UNIQUE,            -- gal:concello:ine:15078
  tipo          tipo_lugar NOT NULL,
  nome_oficial  text NOT NULL,
  -- Xerarquía: un lugar pode colgar doutro. Non se asume que sexa unha árbore
  -- perfecta: unha praia pode pertencer a dous concellos (ver place_pertenza).
  pai_id        uuid REFERENCES place(id),
  -- §9: as xeometrías teñen validez temporal. Un concello fusionado en 2016
  -- non deixa de ter existido antes.
  valid_from    date,
  valid_to      date,
  superseded_by uuid REFERENCES place(id),       -- Cerdedo → Cerdedo-Cotobade
  centroide     geography(Point, 4326),
  xeometria     geometry(MultiPolygon, 4326),
  source_id     uuid REFERENCES source(id),
  ingestion_id  uuid REFERENCES ingestion(id),
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT place_vixencia_coherente CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from)
);
CREATE INDEX place_xeometria_gix ON place USING gist (xeometria);
CREATE INDEX place_centroide_gix ON place USING gist (centroide);
CREATE INDEX place_pai_idx ON place (pai_id);
CREATE INDEX place_tipo_idx ON place (tipo);

-- Códigos oficiais externos. Un lugar pode ter varios (INE, INSPIRE, NUTS,
-- Wikidata...). Sepáranse para non convertelos nunca en clave primaria.
CREATE TABLE place_codigo (
  place_id    uuid NOT NULL REFERENCES place(id) ON DELETE CASCADE,
  esquema     text NOT NULL,                     -- 'ine' | 'inspire' | 'nuts3' | 'wikidata'
  valor       text NOT NULL,
  PRIMARY KEY (place_id, esquema)
);
CREATE INDEX place_codigo_busca ON place_codigo (esquema, valor);

-- §3.6 e §10: toponimia. Nunca traducir un topónimo oficial; si rexistrar
-- todas as formas documentadas e etiquetar cal é cal.
CREATE TYPE clase_toponimo AS ENUM (
  'oficial','historico','popular','castelanizado','microtoponimo',
  'alternativo','gentilicio','pronuncia'
);

CREATE TABLE toponimo (
  id           uuid PRIMARY KEY,
  place_id     uuid NOT NULL REFERENCES place(id) ON DELETE CASCADE,
  forma        text NOT NULL,
  clase        clase_toponimo NOT NULL,
  idioma       text,                             -- 'gl' | 'es' | 'en'
  desde        date,
  ata          date,
  fonte_id     uuid REFERENCES source(id),
  informante   text,                             -- só se é publicable (§22)
  recollido_o  date,
  confianza    nivel_confianza NOT NULL DEFAULT 'descoñecida'
);
CREATE INDEX toponimo_place_idx ON toponimo (place_id);

-- unaccent() é STABLE, non IMMUTABLE (depende do dicionario cargado), así que
-- Postgres non a admite nun índice. Envolvémola fixando o dicionario: así o
-- índice é determinista e 'A Coruña' pode atoparse escribindo 'a coruna'.
--
-- O dicionario e a función VAN CUALIFICADOS con public a propósito: ao inlinear
-- a función dentro dunha expresión de índice, o planificador non usa o
-- search_path da sesión e un nome sen cualificar falla con
-- 'text search dictionary "unaccent" does not exist'.
CREATE OR REPLACE FUNCTION gal_normaliza(text) RETURNS text AS $$
  SELECT lower(public.unaccent('public.unaccent'::regdictionary, $1));
$$ LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT;

CREATE INDEX toponimo_forma_trgm ON toponimo USING gin (gal_normaliza(forma) gin_trgm_ops);

-- Só pode haber unha forma oficial vixente por lugar e idioma.
CREATE UNIQUE INDEX toponimo_un_oficial_vixente
  ON toponimo (place_id, coalesce(idioma, 'gl'))
  WHERE clase = 'oficial' AND ata IS NULL;

-- Pertenzas que non son unha árbore limpa (unha ría toca varios concellos).
CREATE TABLE place_pertenza (
  parte_id    uuid NOT NULL REFERENCES place(id) ON DELETE CASCADE,
  todo_id     uuid NOT NULL REFERENCES place(id) ON DELETE CASCADE,
  desde       date,
  ata         date,
  PRIMARY KEY (parte_id, todo_id),
  CONSTRAINT place_pertenza_non_reflexiva CHECK (parte_id <> todo_id)
);

-- -----------------------------------------------------------------------------
-- Afirmacións: o corazón do principio "fonte antes que afirmación" (§3.1)
-- -----------------------------------------------------------------------------

CREATE TABLE claim (
  id            uuid PRIMARY KEY,
  suxeito_uri   text NOT NULL,                   -- URI de calquera entidade
  predicado     text NOT NULL,
  obxecto_texto text,
  obxecto_uri   text,
  obxecto_num   numeric,
  obxecto_unidade text,
  -- §9: os cinco eixes temporais, separados a propósito.
  occurred_at   tstzrange,
  observed_at   timestamptz,
  published_at  timestamptz,
  valid_range   daterange,
  ingested_at   timestamptz NOT NULL DEFAULT now(),
  superseded_at timestamptz,
  superseded_by uuid REFERENCES claim(id),
  clase         clase_evidencia NOT NULL,
  confianza     nivel_confianza NOT NULL DEFAULT 'descoñecida',
  revisada_por_humano boolean NOT NULL DEFAULT false,
  notas         text,
  -- Unha afirmación SEMPRE ten polo menos unha proba. Non hai excepción.
  CONSTRAINT claim_ten_obxecto CHECK (
    obxecto_texto IS NOT NULL OR obxecto_uri IS NOT NULL OR obxecto_num IS NOT NULL
  )
);
CREATE INDEX claim_suxeito_idx ON claim (suxeito_uri);
CREATE INDEX claim_predicado_idx ON claim (predicado);
CREATE INDEX claim_vixentes_idx ON claim (suxeito_uri) WHERE superseded_at IS NULL;

CREATE TABLE claim_evidencia (
  id            uuid PRIMARY KEY,
  claim_id      uuid NOT NULL REFERENCES claim(id) ON DELETE CASCADE,
  source_id     uuid NOT NULL REFERENCES source(id),
  ingestion_id  uuid REFERENCES ingestion(id),
  cita          text,                            -- extracto permitido, non o texto íntegro (§18)
  url           text,
  paxina        text
);
-- A mesma proba non se rexistra dúas veces para a mesma afirmación.
CREATE UNIQUE INDEX claim_evidencia_unica
  ON claim_evidencia (claim_id, source_id, coalesce(url, ''));
CREATE INDEX claim_evidencia_claim_idx ON claim_evidencia (claim_id);

-- §3.2 e §19: contradicións explícitas. Non se resolven en silencio.
CREATE TABLE claim_contradicion (
  claim_a   uuid NOT NULL REFERENCES claim(id) ON DELETE CASCADE,
  claim_b   uuid NOT NULL REFERENCES claim(id) ON DELETE CASCADE,
  motivo    text NOT NULL,
  detectada_o timestamptz NOT NULL DEFAULT now(),
  resolta   boolean NOT NULL DEFAULT false,
  PRIMARY KEY (claim_a, claim_b),
  CONSTRAINT contradicion_entre_distintas CHECK (claim_a <> claim_b)
);

-- Regra dura: unha afirmación de dato oficial ou de evidencia documental non
-- pode existir sen unha evidencia enlazada. Faise cun trigger porque unha
-- restrición de táboa non pode mirar a outra táboa.
CREATE OR REPLACE FUNCTION esixir_evidencia() RETURNS trigger AS $$
BEGIN
  IF NEW.clase IN ('dato_oficial','evidencia_documental','evidencia_satelital',
                   'investigacion_academica')
     AND NOT EXISTS (SELECT 1 FROM claim_evidencia WHERE claim_id = NEW.id) THEN
    RAISE EXCEPTION
      'A afirmación % declárase % pero non ten evidencia enlazada (§3.1).',
      NEW.id, NEW.clase;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER claim_esixe_evidencia
  AFTER INSERT OR UPDATE ON claim
  DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW EXECUTE FUNCTION esixir_evidencia();

-- -----------------------------------------------------------------------------
-- Entidades de contido (§8). Todas colgan de place e proban con claim.
-- -----------------------------------------------------------------------------

CREATE TABLE person (
  id            uuid PRIMARY KEY,
  uri           text NOT NULL UNIQUE,
  nome          text NOT NULL,
  alias         text[],
  nacemento     daterange,
  falecemento   daterange,
  profesions    text[],
  -- §17 e §25: as persoas vivas teñen un réxime distinto.
  viva          boolean,
  sensibilidade text NOT NULL DEFAULT 'normal',  -- 'normal' | 'restrinxida'
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE event (
  id            uuid PRIMARY KEY,
  uri           text NOT NULL UNIQUE,
  titulo        text NOT NULL,
  tipo          text NOT NULL,
  descricion    text,
  occurred_at   tstzrange,
  extension     geometry(Geometry, 4326),
  clase         clase_evidencia NOT NULL,
  confianza     nivel_confianza NOT NULL DEFAULT 'descoñecida'
);
CREATE INDEX event_extension_gix ON event USING gist (extension);
CREATE INDEX event_tempo_idx ON event USING gist (occurred_at);

CREATE TABLE myth_or_legend (
  id              uuid PRIMARY KEY,
  uri             text NOT NULL UNIQUE,
  nome            text NOT NULL,
  clasificacion   text NOT NULL,                 -- 'lenda' | 'mito' | 'ser_mitoloxico'
  relato          text,
  motivos         text[],
  recompilador    text,
  recollido_o     date,
  informante      text,                          -- só se é publicable (§22)
  -- §5.6: canto de certa é a LOCALIZACIÓN, non o relato. Un relato non se
  -- verifica; a súa adscrición a un lugar si.
  certeza_localizacion nivel_confianza NOT NULL DEFAULT 'descoñecida',
  -- Blindaxe: unha lenda non pode entrar aquí disfrazada de feito.
  clase           clase_evidencia NOT NULL DEFAULT 'lenda',
  CONSTRAINT lenda_nunca_e_dato_oficial CHECK (
    clase IN ('lenda','tradicion_oral','testemuño','interpretacion','informacion_non_verificada')
  )
);

CREATE TABLE statistical_observation (
  id            uuid PRIMARY KEY,
  indicador     text NOT NULL,
  place_id      uuid NOT NULL REFERENCES place(id),
  valor         numeric,
  unidade       text,
  data          date NOT NULL,
  universo      text,
  metodoloxia   text,
  source_id     uuid NOT NULL REFERENCES source(id),
  ingestion_id  uuid REFERENCES ingestion(id),
  revision      text,
  calidade      nivel_confianza NOT NULL DEFAULT 'descoñecida'
);
-- Unha revisión posterior dun indicador NON pisa a anterior: convive con ela
-- e distínguese pola etiqueta de revisión (§9, §12).
CREATE UNIQUE INDEX stat_observacion_unica
  ON statistical_observation (indicador, place_id, data, coalesce(revision, ''));
CREATE INDEX stat_place_data_idx ON statistical_observation (place_id, indicador, data);

-- Relacións xenéricas para as CONSTELACIÓNS (§6.8).
CREATE TABLE relationship (
  id          uuid PRIMARY KEY,
  orixe_uri   text NOT NULL,
  tipo        text NOT NULL,
  destino_uri text NOT NULL,
  cando       daterange,
  place_id    uuid REFERENCES place(id),
  claim_id    uuid REFERENCES claim(id),         -- a proba da relación
  confianza   nivel_confianza NOT NULL DEFAULT 'descoñecida'
);
CREATE INDEX rel_orixe_idx ON relationship (orixe_uri);
CREATE INDEX rel_destino_idx ON relationship (destino_uri);

-- -----------------------------------------------------------------------------
-- Cobertura: §31 esixe medir o que NON sabemos, non só o que sabemos.
-- -----------------------------------------------------------------------------

CREATE TABLE cobertura (
  place_id      uuid NOT NULL REFERENCES place(id) ON DELETE CASCADE,
  lente         text NOT NULL,                   -- 'agora','terra','xente','memoria',...
  desde         date,
  ata           date,
  n_afirmacions int NOT NULL DEFAULT 0,
  n_con_fonte   int NOT NULL DEFAULT 0,
  actualizado   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (place_id, lente)
);

COMMENT ON TABLE cobertura IS
  'Permite responder con honestidade "aínda non atopamos información sobre '
  'este período" (§6.4) e medir cobertura real en vez de presumir de datasets.';
