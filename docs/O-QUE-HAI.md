# O que hai, e como se ensina

Inventario do 3 de agosto de 2026. Todas as cifras están contadas do dato
servido no momento de escribir isto, non copiadas de ningún sitio. Para
volver contalas: `python scripts/cifras.py`.

---

# 1. A forma: catro maneiras de ver, non trinta seccións

O atlas non ten unha sección por fonte. Ten **catro formas de amosar** e
**seis categorías**, e cada dato entra pola forma que lle vai.

| Forma | Que é | Onde se usa |
|---|---|---|
| **Punto** | unha cousa nun sitio | patrimonio, museos, árbores, lonxas, eólicos, lendas, persoas |
| **Mancha** | unha superficie tinguida por un valor | despoboación, viñedo |
| **Serie** | algo que cambia co tempo | poboación, lume por ano, clima, DOG por ano |
| **Peza** | un obxecto que se abre e se le | mapas antigos, retratos, fotografías, documentos |

E dúas superficies onde se ve todo iso: **o mapa**, que responde á pregunta
«que hai aquí», e **a ficha do concello**, que responde a «que sabemos deste
lugar».

---

# 2. As seis categorías

Cada unha acende unhas capas e abre o seu panel. O contador de abaixo á
esquerda di a cifra da categoría, e sae de `datos/atlas/conta.json`, que se
xera contando.

| Categoría | Contador | Que acende |
|---|---|---|
| **A Nosa Terra** | 538.222 lugares con nome | microtoponimia, despoboación, relevo, lindes, eólicos, sendas, árbores senlleiras |
| **A Nosa Historia** | 1.001 anos de historia | a mapoteca, o catalexo de Fontán de 1845, a liña do tempo con 9 fitos |
| **Cultura** | 80.010 pezas de patrimonio | patrimonio, Galicia agochada, BIC, museos, gravacións orais, o mapa dialectal, os camiños |
| **Gastronomía** | 36 denominacións de orixe | lonxas, o viñedo por concello, as DOP e IXP |
| **Lendas** | 2.757 lugares con lenda | oito tipos de lenda no topónimo |
| **A Nosa Xente** | 14.316 persoas con biografía | as persoas por familia de oficio |

---

# 3. As capas do mapa

Catorce capas de puntos, todas co mesmo tratamento: cor propia, cartela ao
pasar o rato e **ficha ancorada ao premer**, que é o que permite lelas cun
dedo ou cun teclado.

| Capa | Debúxanse | De onde vén |
|---|---|---|
| Patrimonio catalogado | 14.272 | Catálogo do Patrimonio Cultural (Xunta) |
| Aeroxeradores | 4.820 | Rexistro de instalacións eólicas |
| Galicia agochada | 1.323 | o mesmo catálogo, extracción por nome |
| Bens de Interese Cultural | 664 | declarados no DOG |
| Gravacións orais | 361 | APOI, Museo do Pobo Galego |
| Eólicos en tramitación | 301 | Rexistro de instalacións eólicas |
| Árbores senlleiras | 205 | Decreto 67/2007 |
| Museos | 87 | rexistro oficial, datos abertos da Xunta |
| Lonxas | 65 | Pesca de Galicia |

Máis catro que non son pastilla senón capa da súa categoría: **microtoponimia**
(26.000 dos 538.222, unha mostra que se acende soa ao achegarse e que o di),
**lendas** (2.757 topónimos en oito tipos), **persoas** (5.526 das 14.316,
as que teñen o oficio clasificado) e **sendas** (266 etapas, 5.000 km).

**O patrimonio ten tres cifras e non unha, e as tres din cousas distintas:**
80.010 no catálogo, 64.397 con coordenada (os xacementos arqueolóxicos
gárdanse sen situar para non facilitar o espolio) e 14.272 debuxadas, que é
unha mostra por tipoloxía porque sesenta e catro mil puntos xuntos non se
ven.

---

# 4. A ficha do concello

Ábrese ao premer calquera dos 313 concellos, en calquera categoría. Ten
**doce bloques**, e cada bloque é sempre a mesma cousa: **unha frase que xa
di o que hai que saber, unha figura que se ve sempre, e unha lista detrás
dun clic**. Esa orde é deliberada: antes viña o rótulo e a cifra, e había
que ler trinta filas iguais para descubrir cal era interesante.

## 4.1 O que se conta, e en cantos concellos

| Fila | Concellos | Total | Fonte |
|---|---|---|---|
| Pezas dixitais | 302 | 164.000 | Europeana |
| Patrimonio catalogado | 313 | 64.397 | Xunta |
| Diario Oficial de Galicia | 251 | 23.844 | DOG |
| Persoas con biografía | 313 | 14.316 | Wikidata |
| Represión, sen nomes | 300 | 10.322 | Nomes e Voces, CRMH |
| Imaxes de hoxe | 297 | 4.441 | Wikimedia Commons |
| Observacións de natureza | 313 | 2.504 | GBIF |
| Gravacións orais | 121 | 2.094 | APOI |
| Retratos de época | 121 | 1.816 | Europeana |
| Galicia agochada | 244 | 1.323 | Xunta |
| Gazeta de Madrid | 281 | comprobados | BOE |
| Bens de Interese Cultural | 200 | 664 | DOG |
| Investigación publicada | 142 | 493 | Zenodo |
| Árbores senlleiras | 93 | 205 | Decreto 67/2007 |
| Mapas antigos deste lugar | 36 | 109 | IGN, Wikimedia |
| Museos | 50 | 87 | Xunta |
| Lonxas | 48 | 65 | Pesca de Galicia |

## 4.2 As figuras

Cinco tipos, todas en SVG e sen librería, calculadas por
`scripts/figuras-concello.py`:

| Figura | En | Que amosa |
|---|---|---|
| **Curva de poboación** | 313 | os censos desde 1842, a cola do padrón ata 2025 en trazo descontinuo, o máximo histórico marcado |
| **Fronte a Galicia** | 313 | o concello e o país postos os dous a cen en 1900 |
| **Barras por nome** | 300 | patrimonio por parroquia, tipoloxías, oficios, especies |
| **Barras por ano** | 307 | superficie queimada e mencións no DOG, cos anos sen nada respectados |
| **Liña do clima** | 262 | temperatura media anual e media móbil de once anos |

Onde a figura non pode debuxarse honestamente, non se debuxa. En 51
concellos a estación climática máis próxima ten menos de quince anos de
serie, e o bloque di iso en vez de amosar unha tendencia inventada.

## 4.3 O detalle

Cada cifra ábrese e dá a lista, con **tope de sesenta elementos** e dicindo
sempre cantos quedan fóra. Todo o que se pode ligar, lígase á súa fonte: as
persoas a Wikidata, a Gazeta ao PDF do BOE, o DOG á disposición.

**A represión abre coma as demais e non dá nomes.** Dá cantas persoas
naceron aquí, cantas vivían aquí e de que tipo foron os feitos, e di por que
non dá máis: publicar a lista de vítimas dun concello pequeno é sinalar
familias que aínda viven.

## 4.4 A ficha parroquial

Debaixo dos bloques, as parroquias do concello: **3.785 en total**, cada
unha coas súas aldeas, o seu patrimonio, as súas gravacións e as súas
denominacións. Ao premela, o mapa encádraa.

## 4.5 O que buscamos aquí

Ao final, pechado. As **23 fontes** que se consultan por concello e o que
deu cada unha: **hai**, **buscouse e non hai nada**, ou **aínda non se
mirou**. Son 2.292 afirmacións de ausencia, e non é o mesmo unha que outra.

---

# 5. Os ficheiros, e como se reparten

O navegador pide **dez rutas** e nunca máis:

| Ruta | Peso | Cando se pide |
|---|---|---|
| `atlas/*.json` | 4,6 MB en 20 pezas | cada peza cando fai falla |
| `concellos.geojson` | 882 kB | ao arrancar |
| `detalle/{ine}.json` | 5,8 MB en 313 | ao abrir unha ficha |
| `figuras/{ine}.json` | 970 kB en 313 | ao abrir unha ficha |
| `parroquias/{ine}.geojson` | 10,1 MB en 313 | ao abrir unha ficha |
| `parroquias-dossier/{ine}.json` | 1,8 MB en 313 | ao abrir unha ficha |
| `entidades-indice.json` | 2,2 MB | ao escribir tres letras no buscador |
| `cobertura.json` | 249 kB | ao abrir a primeira ficha |
| `caminos.geojson` | 151 kB | ao acender os camiños |
| `atlas/fontes.json` | 16 kB | ao arrancar |

**A carga base son 412 kB en once peticións.** Abrir unha categoría engade
entre 29 kB (Lendas) e 289 kB (Gastronomía).

E **158 MB máis que o navegador nunca pide**, en `data/silver/`: a
toponimia enteira (538.222 topónimos por concello), o DOG completo e o
patrimonio en bruto. Son entrada da cadea, e por iso non viven en `public/`.

---

# 6. As trece portas

Ningún destes números chega á pantalla sen pasar por aquí. Todas saen con
código 1, así que non poden degradarse en silencio.

| Porta | Que non deixa pasar |
|---|---|
| `idempotencia` | un derivado que cambia ao recalcularse |
| `puntos-no-sitio` | 647.040 puntos contra a xeometría real dos 313 concellos |
| `figuras-auditoria` | unha figura que non diga o mesmo que a súa fonte |
| `frases-auditoria` | 10.704 frases: nin «1 hectáreas» nin «ningunha hectárea queimadas» |
| `idioma` | 4.248 cadeas: nin raias nin plurais de parénteses |
| `cores` | 102 pares de cores, tamén en protanopía e deuteranopía |
| `orfos` | dato sen quen o xere, ficheiro roto, ou credencial nunha ligazón |
| `asignacions` | un código INE que non existe, un reconto que non cadra coa súa capa |
| `atribucions` | algo na pantalla sen fonte verificada |
| `a11y` | WCAG 2.2 AA nas seis categorías e no móbil de 390 px |
| `rendemento` | peso da carga base e o que non debe vir sen pedilo |
| `todas-lentes` | que as seis categorías debuxen |
| e catro probas | figuras, detalle, parroquias, fala, capas novas |

---

# 7. As trinta e tres fontes que sosteñen isto

Todas están en `data/fontes.yaml` coa súa licenza verificada, e
`scripts/atribucions.py` non deixa amosar nada que non pase por alí. A folla
enteira vese na propia páxina, detrás do botón «Fontes».

**Territorio:** IDEG (límites, entidades, patrimonio, biodiversidade,
eólicos, viñedo, sendas), IGN (PNOA, mapas antigos, minutas), NASA GIBS,
Terrain Tiles.

**Xente:** INE (censos desde 1842), IGE (padrón ata 2025), Wikidata.

**Memoria:** Nomes e Voces, CRMH, Gazeta de Madrid, DOG, Galiciana e a
Prensa Histórica vía Hispana e Europeana.

**Cultura:** APOI do Museo do Pobo Galego, ILG (ALGa), CSIC (ALPI),
Wikimedia Commons e Patrimonio Galego.

**Natureza e riscos:** GBIF, NOAA, SIRFOG, EFFIS, Rede Natura, Pesca de
Galicia.

---

# 8. O que non se fai, e por que

Tres regras que non se rompen, e que explican boa parte da forma que ten
todo o anterior:

**O que non se atopou dise que non se atopou.** Non se estima, non se
interpola e non se enche cun cero. Un bloque baleiro é información.

**Os xacementos arqueolóxicos gárdanse sen coordenada.** 15.613 elementos
dos 80.010. Cóntanse e non se sitúan, porque situalos é facilitar o espolio.

**Os nomes das vítimas da represión non se publican.** Cóntanse, dise de que
tipo foron os feitos, e dise que non se dan os nomes e por que.
