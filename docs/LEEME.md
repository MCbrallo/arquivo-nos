<p align="center"><img src="../.github/header-wide-light.svg" alt="Arquivo Nós, an atlas of everything Galicia knows about itself" width="100%"></p>

**[arquivonos.com](https://arquivonos.com)** · in Galician

![Arquivo Nós](../.github/mapa.jpg)

**In English.** Galicia has documented itself obsessively for centuries: parish registers, place names down to single fields, heritage catalogues, the old Gazeta, maps from 1025 to the 1845 chart by Fontán, weather records since 1931, every fire and every fish market. But it is all scattered across dozens of archives and portals. Arquivo Nós puts it on one full screen map. Point at any place, from a council to a parish, and it gathers what is known about it, with every statement opening its source and every gap said out loud. It covers 313 councils, 3,785 parishes and more than half a million place names. The rest of this page is in Galician, like the atlas.

---

# Arquivo Nós

## Sinala calquera lugar de Galicia. Descubre todo o que sabemos del.

Un mapa a pantalla completa e, detrás, o que Galicia rexistrou de si mesma:
territorio, historia, patrimonio, lendas, xente, lume, mar e memoria
documental. Non é un cadro de mandos. É un lugar ao que se lle pregunta.

Toda afirmación abre a súa fonte, e o que non se sabe dise que non se sabe.

---

## Que hai dentro

| Capa | Cantidade |
| --- | --- |
| Lugares | 313 concellos · 3.785 parroquias · 36.190 entidades de poboación |
| Toponimia | 538.222 microtopónimos da Real Academia Galega |
| Patrimonio | 80.010 elementos catalogados (64.397 no mapa, 15.613 só en reconto) |
| Galicia agochada | 1.323 pombais, petos de ánimas, foxos de lobo e máis, en 13 coleccións |
| Camiños e BIC | 8 Camiños de Santiago · 664 Bens de Interese Cultural · 87 museos |
| Árbores senlleiras | 205 árbores e formacións protexidas unha a unha (Decreto 67/2007), en 96 concellos |
| Natureza | 2.837.304 observacións de GBIF agregadas por concello, con nome galego cando existe |
| Clima | 6 estacións, 361 anos completos, 133.350 días medidos; A Coruña desde 1931 |
| Investigación | 493 traballos con DOI que nomean un concello, en 142 deles |
| Espazos protexidos | 86 ZEC e ZEPA da Rede Natura 2000, que tocan 229 concellos |
| Xente | 14.306 persoas nacidas en Galicia, con data e lugar |
| Lendas | 42 seres do bestiario galego, sempre etiquetados como lenda |
| Mar | 65 lonxas situadas · 23 anos de primeira venda (2003-2025) |
| Lume | 4.376 incendios oficiais (SIRFOG) e 1.136 perímetros de satélite (EFFIS) |
| Memoria documental | 19.942 mencións comprobables na Gazeta desde 1661 (en 22 concellos o nome é palabra corrente e a cifra non se publica) · 281.800 rexistros do fondo dixital |
| Poboación | series de 1842 a 2025, cos nomes históricos de cada concello |
| Mapas antigos | 463 mapas en 18 coleccións, do Cotton (1025) a Fontán (1845) |
| Tempo | 21 épocas navegables no propio mapa, desde a Carta de Fontán de 1845 |

Todas estas cifras xéranse contando o dato, non escríbense a man:
`python scripts/cifras.py`. Se un conector cambia o seu resultado, a portada
enteírase.

E para cada un dos 313 concellos hai un índice de **que sabemos e que non**:
`cobertura.json` di, para cada unha das 17 fontes, se hai dato, se se buscou e
non hai, ou se aínda non se colleitou alí. Son tres cousas distintas e antes
dúas delas víanse igual —en branco—, o que é mentir por omisión.

---

## As seis lentes

O mapa non amosa todo á vez. Cada lente é unha pregunta distinta ao mesmo
territorio:

- **TERRA** — límites, núcleos, toponimia, patrimonio, camiños, lonxas.
- **LUME** — incendios oficiais e perímetros vistos desde o satélite, xuntos
  e distinguidos: son dúas clases de evidencia diferentes.
- **XENTE** — poboación e o seu cambio, de 1842 a hoxe.
- **MEMORIA** — densidade documental: onde deixou rastro escrito cada lugar.
- **CULTURA** — museos, patrimonio inmaterial, Galicia agochada.
- **LENDAS** — o bestiario, marcado como lenda en todas as pantallas.

---

## Arrancar

```bash
# 1. Base de datos (PostGIS + pgvector) e esquema
bash scripts/db-migrar.sh

# 2. Ferramentas de ingesta
cd packages/ingest && pip install -e ".[dev]" && cd ../..
```

**As claves.** Unha soa fonte pide credencial, Europeana. Vai nunha liña
`EUROPEANA_KEY=...` do ficheiro `.env` da raíz, que está en `.gitignore`
desde o primeiro día. Ningunha clave se versiona, se imprime nin se garda
nun manifesto; `packages/ingest/arquivo_nos_ingest/segredos.py` é o único
sitio que as busca, e se falta unha o erro di como conseguila.

```bash
# 3. Ver o estado real de todas as fontes antes de tocar nada
arquivo-nos fontes verificar

# 4. Interface
cd apps/web && npm install && npm run dev     # http://localhost:3010
```

Recalcular derivados sen volver descargar nada:

```bash
python scripts/lonxas-xeo.py         # sitúa as lonxas no mapa
python scripts/memoria-densidade.py  # coroplético de densidade documental
python scripts/adelgazar.py          # redondeo, xeneralización e partición
python scripts/cifras.py             # cifras da portada
```

As portas de calidade. Saen con código 1 se algo rompe, así que non poden
degradarse en silencio. Todas corren dentro de `scripts/construir.py`, que
é a maneira de executalas na orde correcta:

```bash
python scripts/construir.py       # a cadea enteira: derivados e portas
```

Por separado, se se quere mirar unha:

```bash
python scripts/atribucions.py       # nada se amosa sen dicir de quen é
python scripts/orfos.py             # todo o servido ten quen o xere e quen o lea
python scripts/idempotencia.py      # os derivados non cambian ao recalcularse
python scripts/asignacions.py       # os códigos existen e os recontos non desentoan
python scripts/veracidade.py        # as sete maneiras de mentir cun dato
python scripts/contraste.py         # pregúntalle á fonte se o que publicamos é o seu
python scripts/puntos-no-sitio.py   # cada punto cae no concello que di ser o seu
python scripts/figuras-auditoria.py # cada figura di o mesmo que a súa fonte
python scripts/frases-auditoria.py  # ningunha frase di o que unha frase non pode dicir
cd apps/web
node scripts/todas-lentes.mjs       # as seis categorías debuxan e non rompen
node scripts/idioma.mjs             # nin raias nin plurais sen decidir
node scripts/cores.mjs              # que as cores se distingan, tamén sen un cono
node scripts/a11y.mjs               # WCAG 2.2 AA, tamén no móbil de 390 px
node scripts/rendemento.mjs         # peso da primeira carga e carga preguiceira
node scripts/figuras-test.mjs       # as figuras da tarxeta
node scripts/detalle-test.mjs       # cada cifra ábrese e leva á súa fonte
node scripts/parroquias-test.mjs    # a ficha parroquial e o seu linde no mapa
node scripts/fala-test.mjs          # o mapa dialectal do ALPI
node scripts/novas-capas-test.mjs   # eólicos, viñedo e sendas
```

Todas as probas de navegador falan co porto do proxecto, o 3010. Levanta o
servidor antes (`npm run start` desde `apps/web`) ou pásalles outro con
`BASE=http://localhost:5173 node scripts/a11y.mjs`.

Hoxe: **0 incumprimentos AA** nas seis categorías e no móbil de 390 px,
**647.040 puntos** comprobados contra a xeometría real dos 313 concellos,
**7.258 frases** revisadas unha a unha e **36 pezas da pantalla** con fonte
verificada.

---

## Como está organizado

```text
data/fontes.yaml            Fonte de verdade sobre procedencia e licenzas
data/bronze/                Respostas orixinais, inmutables, con SHA-256 e manifesto
packages/ingest/            Rexistro, identificadores, verificador e os conectores
apps/web/components/Atlas.tsx   O atlas: mapa, categorías, tarxeta e paneis
apps/web/components/figuras.tsx As gráficas, en SVG e sen librería
apps/web/lib/frases.js      As frases calculadas, á parte para poder auditalas
apps/web/public/datos/      O que o navegador pode pedir (57 MB)
data/silver/                Entrada da cadea que ningunha páxina abre: a
                            toponimia, o DOG enteiro e o patrimonio en bruto
                            (158 MB, ver scripts/rutas.py)
scripts/                    Derivados reproducibles e as portas de calidade
docs/DECISIONS.md           Rexistro append-only de decisións (117 ADR)
docs/O-QUE-HAI.md           Inventario: que datos hai, cantos e como se ensinan
```

**Para engadir unha capa de puntos ao mapa abonda escribir unha entrada** en
`CAPAS`, dentro de `lib/atlas.ts`: a cor, o nome e a nota. O resto (a
pastilla, a lenda, o cartel do cursor e a capa do mapa) móntase soa.

`lib/catalogo.ts` e `lib/mapa-capas.ts` xa non existen: eran da interface
`/classico`, retirada o 1 de agosto de 2026 (ADR-0085).

Ningún ficheiro de `public/datos/` se carga enteiro: o índice de entidades,
a toponimia, o patrimonio e as persoas están fragmentados por concello e
pídense só cando fan falla.

---

## Catro regras que non se negocian

**1. Fonte antes que afirmación.** Un `claim` das clases `dato_oficial`,
`evidencia_documental`, `evidencia_satelital` ou `investigacion_academica` non
pode existir sen evidencia enlazada. Non é unha convención: é un *trigger*.

**2. Unha lenda nunca é un feito.** `myth_or_legend` ten unha restrición que
impide rexistrar unha lenda como dato oficial, e na interface leva sempre a
súa etiqueta de clase de evidencia visible.

**3. Non se ingire o que non se pode usar.** `fonte_utilizable()` lanza unha
excepción se a licenza dunha fonte non foi verificada, aínda que a fonte
responda perfectamente. Hai 36 fontes rexistradas e 24 con licenza verificada:
só esas 24 poden entrar.

**4. O que non se sabe, dise.** Onde a xeolocalización é aproximada, dise
aproximada. Onde un reconto pode incluír homónimos, chámaselle "mencións" e
non "sucesos". Dúas lonxas quedan sen punto no mapa porque non se puido
demostrar onde están, e iso é preferible a inventarllelo.

As catro están comprobadas con probas reais, non descritas.

---

## O que se protexe

15.613 elementos do catálogo de patrimonio —xacementos arqueolóxicos sen
protección física— cóntanse pero non se sitúan no mapa. Publicar a súa
coordenada facilita o expolio. A excepción son os Bens de Interese Cultural,
cuxa localización xa é oficialmente pública no DOG (ADR-0014).

---

## Que se pode raspar e que non

O criterio son **dúas portas distintas**: o `robots.txt` di se
podes LER de forma automática, e a licenza di se podes PUBLICAR o que leas.
Un sitio pode deixarte entrar e non deixarte redistribuír.

**Galiciana non permite o raspado automático no seu `robots.txt`**, así que non se
raspa — e aínda así o seu fondo está aquí, porque expón os seus metadatos por
OAI-PMH a través de Hispana. Cando un sitio veta o raspado adoita haber un
canal oficial que non o veta, e buscalo é mellor que buscar unha excusa.

---

## Atribucións obrigatorias

Datos do IDEG e do Catálogo do Patrimonio (Xunta de Galicia), **CC BY-SA 4.0**:

> Fonte dos datos: Xunta de Galicia

Cartografía e ortofoto do Instituto Geográfico Nacional, coa fórmula literal:

> CC BY 4.0 scne.es

Imaxe de satélite do NASA Global Imagery Browse Services (GIBS), NASA ESDIS.
Datos do IGE, coa fórmula literal:

> Este produto emprega a API de datos do Instituto Galego de Estatística (IGE),
> pero non está certificado ou aprobado polo IGE

Calquera obra derivada dos datos CC BY-SA 4.0 debe distribuírse baixo esa
mesma licenza.

---

## O que aínda non está

As pendencias que dependen dun permiso alleo —o arquivo oral do
Museo do Pobo Galego, o inventario cidadán de patrimoniogalego.net, os fondos
de Nomes e Voces— están identificadas cos seus contactos, non simuladas cun
dataset inventado.

---

Licenza: aínda sen escoller, así que todos os dereitos están reservados. Cada dato conserva a licenza da súa fonte.

Feito por [Michael Cebral](https://mcebral.com) en Lugo.
