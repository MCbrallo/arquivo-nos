# Rexistro de decisións — Arquivo Nós

Rexistro **append-only**. Non se edita unha decisión pasada: engádese unha nova
que a substitúe e márcase a anterior como superada. Isto vale tamén para os
erros: quedan escritos.

---

## ADR-0001 — O nome nunca é clave primaria

**Data:** 2026-07-28 · **Estado:** aceptada

Todo lugar ten un URI estable (`gal:concello:ine:15078`) e un UUID inmutable
derivado del por UUIDv5 sobre un namespace fixo.

**Por que.** Galicia ten topónimos repetidos (hai varios *Santa María*, varios
*San Pedro*), formas oficiais, formas castelanizadas históricas e variantes
populares. Un nome como clave rompería á primeira. Ademais os concellos
fusiónanse: Cerdedo e Cotobade son hoxe un só concello.

**Consecuencia.** O UUID é determinista, así que reingerir a mesma fonte dá
sempre o mesmo identificador sen consultar a base de datos. O prezo é que
`NAMESPACE_ARQUIVO_NOS` non se pode tocar nunca: cambialo invalidaría todos os
identificadores emitidos. Está fixado nunha proba (`test_uuid_e_determinista`).

---

## ADR-0002 — A licenza é unha porta, non unha nota ao pé

**Data:** 2026-07-28 · **Estado:** aceptada

`data/fontes.yaml` é a única fonte de verdade sobre procedencia, e
`fonte_utilizable()` bloquea calquera ingesta dunha fonte cuxa licenza non
estea marcada como verificada.

**Por que.** O proxecto esixe que toda afirmación poida abrir a súa
fonte. Se a comprobación legal é documentación, esquécese; se é código que
lanza unha excepción, non.

**Consecuencia.** Fontes tecnicamente alcanzables quedan bloqueadas ata revisar
os seus termos. Hoxe é o caso de OpenStreetMap, o INE, o BOE e o Catastro: o
verificador dáas por OK e a porta legal segue pechándoas. É o comportamento
desexado, non un fallo.

---

## ADR-0003 — Wikidata e OSM enlazan; non afirman

**Data:** 2026-07-28 · **Estado:** aceptada

Wikidata e OpenStreetMap úsanse para desambiguar e enlazar entidades, nunca
como fonte primaria dunha afirmación factual cando existe un rexistro oficial.

**Por que.** Son extraordinarias como grafo de identidade e péximas como
autoridade: calquera pode editalas e non teñen cadea de custodia. Unha
poboación municipal ten que vir do IGE ou do INE, non dunha propiedade P1082.

---

## ADR-0004 — A capa de descargas ten que ser consciente das licenzas

**Data:** 2026-07-28 · **Estado:** aceptada

Os datos abertos da Xunta son **CC BY-SA 4.0**, verificado literalmente nas
condicións de uso do portal Abertos. É unha licenza **contaxiosa**: calquera
obra derivada debe distribuírse baixo a mesma licenza.

OpenStreetMap é **ODbL 1.0**, tamén copyleft, e **doutra familia**.

**Decisión.** Ningunha descarga derivada pode mesturar as dúas familias.
`ditame_descarga()` impídeo e devolve tamén a licenza resultante e as
atribucións obrigatorias acumuladas. As exportacións sepáranse por licenza.

**Consecuencia.** Non haberá un único botón de "descargar todo". Haberá
descargas por familia de licenza, cada unha co seu aviso. É máis feo e é o
único legalmente defendible.

---

## ADR-0005 — Catro clases de coñecemento, impostas pola base de datos

**Data:** 2026-07-28 · **Estado:** aceptada

`clase_evidencia` é un tipo enumerado, e `myth_or_legend` ten unha restrición
que impide que unha lenda se rexistre como `dato_oficial`.

**Por que.** Regra do proxecto: unha lenda nunca debe aparecer como feito
histórico. Se iso vive só na capa de presentación, unha migración descoidada
ou un conector novo pódeo saltar. Na base de datos, non.

Do mesmo xeito, un `claim` das clases `dato_oficial`, `evidencia_documental`,
`evidencia_satelital` ou `investigacion_academica` non pode existir sen
evidencia enlazada: imponse cun trigger diferido. Comprobado con probas reais
contra a base o 2026-07-28.

---

## ADR-0006 — A cobertura do PNOA sóndase, non se supón

**Data:** 2026-07-28 · **Estado:** aceptada

O PNOA voa cada rexión cada dous ou tres anos. Sobre Santiago de Compostela
hai imaxe en 2020 e 2023, e **non** a hai en 2021 nin en 2022. Comprobado con
peticións GetMap reais.

**Decisión.** O conector sonda a cobertura real por lugar e ano. A liña
temporal só ofrece os anos con imaxe confirmada para ese lugar concreto.

**Por que.** Amosar un ano baleiro como se fose unha ortofoto en branco é unha
afirmación falsa sobre o territorio: parece que non había nada, cando o que non
hai é voo.

---

## ADR-0007 — PostGIS e pgvector na mesma instancia, con imaxe propia

**Data:** 2026-07-28 · **Estado:** aceptada

Ningunha imaxe oficial trae as dúas extensións, así que se constrúe unha
(`db/Dockerfile`) sobre `postgis/postgis:17-3.5` engadindo
`postgresql-17-pgvector`.

**Por que.** Regra do proxecto: non introducir unha base de grafos ata demostrar
que Postgres non chega. O mesmo criterio aplícase aos vectores: unha soa base
mentres se poida, para que unha consulta poida cruzar xeometría e semántica sen
saír do motor.

**Nota operativa.** Non definir `POSTGRES_DB` nesa imaxe: crea a base desde
`template_postgis` e despois volve executar `CREATE EXTENSION postgis`, o que
mata o contedor. A base créase en `0000_crear_base.sql`.

---

## ADR-0008 — Bronze é inmutable e auditable peza a peza

**Data:** 2026-07-28 · **Estado:** aceptada

Cada ingesta escribe as respostas tal cal chegaron, cun manifesto que rexistra
por cada páxina o URL exacto, o código HTTP, os bytes, o SHA-256 e o instante.
A licenza vixente no momento da ingesta queda gravada no manifesto.

**Comprobación.** Dúas execucións seguidas do Place Registry produciron o mesmo
SHA-256 en provincias, comarcas e concellos. A reproducibilidade non é unha
aspiración: está medida.

---

## ADR-0009 — A ingesta falla en alto cando a realidade non cadra

**Data:** 2026-07-28 · **Estado:** aceptada

Se o número de entidades ingeridas non coincide co esperado, ou se unha
parroquia aparece colgada dun concello que non é o seu, a ingesta protesta en
lugar de continuar.

**Por que.** Un cambio no número de concellos de Galicia é un feito
territorial que ten que revisar unha persoa. Absorbelo en silencio convertería
un acontecemento administrativo nun dato corrompido.

**Xa pagou.** Durante a construción, esta regra destapou dous erros meus: que a
capa de provincias non expón `CODPROV` e que `CODCOM` só é único dentro de cada
provincia. Ningún dos dous se tería visto sen a comprobación.

---

## ADR-0010 — As teselas pasan por un proxy propio con lista branca

**Data:** 2026-07-28 · **Estado:** aceptada

O navegador nunca chama directamente ao IGN. Todas as teselas van por
`/api/tesela`, que só admite tres servizos rexistrados.

**Por que.** Os WMS do IGN non envían cabeceiras CORS e o navegador bloquea
parte das peticións de MapLibre. Ademais o proxy permite cachear un día, o que
evita castigar un servizo público e gratuíto con peticións repetidas.

**Por que con lista branca.** Un proxy que acepte calquera URL é un relé
aberto: outros poderían usar a nosa infraestrutura e a nosa IP.

---

## ADR-0011 — As etiquetas van sobre puntos, non sobre polígonos

**Data:** 2026-07-28 · **Estado:** aceptada

A capa silver xera un punto de etiqueta por concello e por parroquia, usando
`representative_point()` da parte de maior área.

**Por que.** Etiquetar directamente un polígono fai que MapLibre repita o nome
en cada parte da xeometría. Media Galicia é costa: O Hío (Santo André) aparecía
catorce veces, unha por illote. Úsase `representative_point` e non o centroide
porque o centroide dun concello con forma de ferradura, ou dun que rodea unha
ría, cae na auga.

---

## ADR-0012 — O primeiro contacto é cartografía, non ortofoto

**Data:** 2026-07-28 · **Estado:** aceptada

Ao abrir, o mapa amosa a cartografía base do IGN sobre Galicia enteira. A
ortofoto é unha elección posterior.

**Por que.** O PNOA só cobre España. Abrindo en ortofoto, o Atlántico e
Portugal saen en branco e a pantalla parece rota. Ademais §4.2 pide "amosar
Galicia completa": a Galicia completa lese moito mellor en cartografía, coas
rías, o relevo e os núcleos xerarquizados.

---

## ADR-0013 — O patrimonio ingírese agregado, non punto a punto

**Data:** 2026-07-28 · **Estado:** aceptada

O Catálogo do Patrimonio Cultural ten 80.010 elementos con coordenada. Ingírese
**só o reconto por concello e por tipoloxía**.

**Por que.** Entre esas 124 tipoloxías hai 24 sensibles: xacementos sen escavar,
áreas de dispersión de materiais, mámoas, necrópoles, cistas e pecios. As normas do
proxecto prohiben publicar información que facilite o dano ou o espolio.

**Para desbloquear** fai falta decidir que tipoloxías se poden publicar con
precisión e cales requiren xeneralización espacial. É unha decisión de
patrimonio, non de enxeñaría, e ten que tomarse a conciencia.

---

## ADR-0014 — Patrimonio: arquitectura visible con coordenada; arqueoloxía só contada

**Data:** 2026-07-28 · **Estado:** aceptada (decisión do propietario, opción a)

Dos 80.010 elementos do Catálogo, publícanse con coordenada precisa os
64.397 de arquitectura visible (igrexas, capelas, cruceiros, hórreos,
pontes, faros, casas brasonadas) e resérvanse 15.613 arqueolóxicos.

**Como se decide.** O catálogo ten dúas poboacións: 14.312 elementos con
tipoloxía (onde vive case toda a arqueoloxía: 4.154 túmulos, 1.628
petróglifos, 1.254 castros) e 65.698 sen ela, que son o catálogo
arquitectónico clasificado por nivel de protección. A regra: con tipoloxía
decide a tipoloxía; sen ela decide o NOME co mesmo filtro de palabras
arqueolóxicas. Un "Casa do Castro" que só é unha casa queda reservado:
asúmese o falso positivo antes que o expolio.

**A primeira versión do filtro estaba mal** (tratar "sen tipoloxía" como
sensible deixaba 6.294 de 80.010) e detectouse comparando co bronze real.

---

## ADR-0015 — A liña temporal xérase desde a matriz de cobertura sondada

**Data:** 2026-07-28 · **Estado:** aceptada · Substitúe a lista fixa de ADR-0006

`arquivo-nos tempo sondar` fai 260 peticións GetMap reais (26 capas × 10
puntos repartidos por Galicia) e escribe a matriz de cobertura. A liña
temporal da aplicación lese desde ese ficheiro: **13 épocas con imaxe**
(1956, 2003, 2004-2011 parciais marcadas con ◐, 2014, 2017, 2020, 2023),
e tres voos históricos descartados con proba (Interministerial, Nacional,
OLISTAT: 0 % sobre Galicia).

**Por que.** A lista fixa de catro épocas era o que se dera comprobado á
man. Sondar sistematicamente triplicou a máquina do tempo sen engadir
ningún ano sen demostrar.

---

## ADR-0016 — Satélite do pasado vía NASA GIBS, sen credencial

**Data:** 2026-07-28 · **Estado:** aceptada

Para a imaxe satelital histórica úsase NASA GIBS (WMTS con parámetro de
data): MODIS diario desde 2000 e HLS (Sentinel-2 + Landsat harmonizados,
30 m) desde 2013/2015. Probas reais sobre Galicia: 2003, 2023 e 2024.

**Por que.** Copernicus Data Space esixe rexistro para servir teselas; GIBS
non esixe nada e cobre a necesidade ("imaxes satelitais do pasado") desde
xa. Cando faga falta procesamento fino (índices, composicións sen nubes),
engadirase Copernicus con credencial como segunda fonte.

---

## ADR-0017 — A poboación municipal vén da táboa 5310 do IGE, con sintaxe documentada por nós

**Data:** 2026-07-29 · **Estado:** aceptada

A serie municipal (2002 en diante, Padrón) sae da táboa 5310 do IGE coa
selección `9912:{ine}...,1:0,2:0` (espazo múltiple, sexo total, idade
total), descuberta experimentalmente porque non hai documentación pública
desa sintaxe. Catro peticións traen os 313 concellos.

**Obriga.** Os termos do IGE esixen o aviso literal de non certificación:
viaxa dentro do silver (`poboacion.json`) para que a interface non poida
esquecelo, e amósase na ficha.

**Pendente.** A serie censal longa (1900-2001) municipal existe no banco de
datos do IGE pero non se localizou aínda a súa táboa na API.

---

## ADR-0018 — A microtoponimia crúzase por nome con alias documentados

**Data:** 2026-07-29 · **Estado:** aceptada

O CSV de Galicia Nomeada (538.222 filas reais) identifica o concello por
NOME, non por código INE. Crúzase co Place Registry por nome normalizado; a
ingesta falla en alto se queda sen casar máis do 1 %.

**O guardarraíl xa pagou:** a primeira ingesta parou con 12.893 filas sen
casar e destapou tres variantes reais entre fontes oficiais — "Cangas" /
"Cangas de Morrazo", "Alfoz" / "Alfoz do Castrodouro", "Castro Caldelas" /
"O Castro de Caldelas". Rexístranse como alias con proba propia, non se
relaxa o límite.

---

## ADR-0019 — A serie de poboación pasa á táboa 1558; supersede a elección de ADR-0017

**Data:** 2026-07-29 · **Estado:** aceptada

A 5310 (Padrón) só cobre 2002-2022. A 1558 «Series históricas de poboación»
dá serie anual **1981-2025** por concello, sen dimensións de sexo/idade, coa
mesma sintaxe de espazo múltiple. Catro peticións traen os 313 concellos.
A serie censal municipal anterior a 1981 segue sen localizarse na API.

---

## ADR-0020 — MEMORIA DO LUME: perímetros oficiais, concello polo centroide

**Data:** 2026-07-29 · **Estado:** aceptada

Os 4.376 perímetros de SIRFOG cárganse perezosamente (2,4 MB só se se
activa a lente LUME), coloreados por campaña, e agréganse por concello
cruzando o centroide de cada lume coas xeometrías do Place Registry. Un
lume que toca varios concellos cóntase nun só; o resumo dío.

**Trampa de datos descuberta:** o campo DATA mestura DD/MM/AAAA e DD/MM/AA.
1.899 lumes de 2022 veñen co ano a dous díxitos, e o min/max textual do
servizo dá "2021" como máximo — a cobertura real é 2020-2022. Normalízase o
ano na ingesta e queda avisado en fontes.yaml.

---

## ADR-0021 — Os metadatos de Galiciana cosechados vía Hispana son CC0

**Data:** 2026-07-29 · **Estado:** aceptada

Verificado nos convenios do Ministerio de Cultura publicados no BOE
(BOE-A-2022-15945 e homólogos): todos os metadatos agregados por Hispana
publícanse baixo CC0 1.0. Os OBXECTOS dixitais conservan os dereitos do seu
campo edm:rights e revisaranse peza a peza. O cosechador é acoutado e
reanudable por token; a colleita completa (341.359 rexistros) farase cando
haxa índice onde metela (Fase 4).

---

## ADR-0022 — A máquina do tempo chega a ≈1915 con mapas, non con fotos

**Data:** 2026-07-29 · **Estado:** aceptada

Engádense dúas épocas cartográficas: as minutas manuscritas do IGN (≈1915
en Galicia) e a primeira edición do MTN50 (≈1930). Cobertura verificada con
GetMap real en Santiago, Fisterra, O Courel e Viveiro. As etiquetas levan ≈
porque cada folla levantouse nun ano distinto.

**Matiz de licenza:** o servizo de minutas NON declara CC BY; o seu
AccessConstraints esixe a fórmula literal «© Instituto Geográfico Nacional
de España». Úsase esa, distinta da do MTN50 («CC BY 4.0 ign.es»).

---

## ADR-0023 — A estatística máis antiga: censos municipais do INE desde 1842

**Data:** 2026-07-29 · **Estado:** aceptada

Ingírense os 19 censos (1842-2021) dos 313 concellos desde a aplicación
intercensal do INE (robots.txt permíteo; 0,4 s de pausa por cortesía).
A serie do panel fusiona censos (ata 1970) coa serie anual do IGE (1981+),
citando cada tramo por separado. Gárdanse tamén poboación de feito,
fogares e AS DENOMINACIÓNS HISTÓRICAS de cada concello, que van á ficha
("Caurel · Folgoso de Caurel") e alimentarán a táboa de topónimos.

Oza-Cesuras e Cerdedo-Cotobade non existen nos censos antigos por seren
fusións de 2013/2016: quedan só coa serie moderna, e iso é o correcto.

---

## ADR-0024 — A Gazeta de Madrid intégrase como mencións, non como feitos

**Data:** 2026-07-29 · **Estado:** aceptada

O buscador histórico do BOE (1661-1959) consúltase por topónimo NO TÍTULO
(receita en gazeta.py; UTF-8 si, latin-1 rompe o filtro). Resultado: 238
concellos con mencións, 46.535 disposicións, a máis antiga de 1661.

**Por que "mencións".** "Padrón" colle padróns municipais de toda España e a
primeira mención de "Lugo" é o cardeal Juan de Lugo. Sen desambiguación
semántica, presentar isto como "sucesos deste concello" sería mentir. A
ficha etiqueta o reconto como «disposicións co termo no título», amosa o
aviso e liga á busca viva. A desambiguación (por provincia no texto, por
nomes históricos censais) queda como traballo futuro.

**Custo controlado:** unha consulta por concello (313), 0,5 s de pausa,
bronze gardado; a repromoción tras corrixir o patrón de cero-resultados
("No se han encontrado documentos") non tocou o BOE.

---

## ADR-0025 — O fondo dixital promóvese agrupado por publicación

**Data:** 2026-07-29 · **Estado:** aceptada

As colleitas de Hispana promóvense a un ficheiro por concello, casando o
nome do concello (con maiúscula e bordo de palabra) contra título, materias
e cobertura de cada rexistro Dublin Core. Mesmo marco de honestidade ca a
Gazeta: son MENCIÓNS, non xeolocalizacións verificadas, e a ficha dío.

**A agrupación é o achado de deseño:** o fondo está dominado por prensa
rexistrada número a número (o BOP de Lugo son milleiros de rexistros desde
1844). Soltos non contan nada; agrupados por cabeceira co reconto real e o
rango de anos ("BOP da Coruña — 1.486 números · 1905-1908") convértense en
memoria lexible. Fotos, mapas e libros quedan como pezas soltas.

O pipeline é re-executable: cada nova colleita en bronze (o token de
continuación está gardado) entra na seguinte promoción sen tocar nada.
16.800 rexistros procesados de 341.359 dispoñibles; medrará por lotes.

---

## ADR-0026 — Mapoteca histórica desde Commons, coa licenza lida peza a peza

**Data:** 2026-07-29 · **Estado:** aceptada

A árbore de categorías «Old maps of Galicia (Spain)» de Wikimedia Commons
recóllese pola API pública (raíz + un nivel): 463 mapas en 18 coleccións,
desde o mapamundi de Rávena (~650) e os Beatos (970, 975) ata Fontán (1845)
e o século XX. Galería accesible desde a liña temporal.

**Regra de licenzas:** Commons só admite contido libre, pero non se presume
nada: a licenza de CADA ficheiro lese dos seus metadatos estruturados
(LicenseShortName) e amósase na tarxeta. As miniaturas ligan sempre á
páxina orixinal, onde está a resolución completa e o historial.

**Pendente:** as follas de Fontán están escaneadas pero non georreferenciadas
como servizo de teselas; incorporalas como época da máquina do tempo
requiriría warping propio ou atopar un WMS/XYZ publicado (anotado no plan).

---

## ADR-0027 — A memoria do lume ten dúas voces e non se mesturan

**Data:** 2026-07-29 · **Estado:** aceptada

MEMORIA DO LUME combina dúas fontes de clase distinta e o §15 esixe que se
distingan SEMPRE:

- **SIRFOG (oficial):** 4.376 perímetros das campañas 2020-2022, recheo por
  cor de campaña.
- **EFFIS (satelital):** 1.136 áreas 2016-hoxe detectadas por MODIS a 250 m
  (324.957 ha), só contorno descontinuo, sen recheo, con "detección
  satelital" na lenda, no popup e na ficha.

**Trampas do servidor EFFIS documentadas:** bbox en orde LAT,LON (lon,lat
devolve 0 en silencio); outputFormat=geojson si pero application/json 502;
sortby non fiable → paxinación con duplicados que se dedupean por id; e
pasado o final devolve 500 en lugar de baleiro. A licenza cae baixo a nota
legal de Copernicus xa verificada ("Copernicus Service information [ano]").

---

## ADR-0028 — Os nomes censais históricos son termos de busca, non curiosidades

**Data:** 2026-07-29 · **Estado:** aceptada

As denominacións históricas recollidas dos censos do INE (Arteijo,
Finisterre, Boqueijón, Caurel…) úsanse como termos adicionais na Gazeta de
Madrid: son EXACTAMENTE as formas que usaba a administración antes das
oficializacións de 1983. Resultado: 62.321 disposicións adicionais en 109
concellos, con 134 consultas. A ficha amosa cada forma histórica co seu
reconto e a súa busca viva, e as "máis antigas" fusiónanse cronoloxicamente
entre todas as formas do nome.

Tamén se cruzou a mapoteca cos concellos (36 con mapas, 93 asignacións,
miniaturas na ficha) e o comparador gañou a fila de lumes por satélite.

---

## ADR-0029 — Persoas por concello vía Wikidata, en dous pasos e como ligazón

**Data:** 2026-07-29 · **Estado:** aceptada

14.388 persoas nacidas en Galicia, ligadas ao concello por P19 (lugar de
nacemento) a través de P131* — o que captura nacementos rexistrados a nivel
de parroquia ou aldea. Fluxo en dous pasos porque a consulta rica contra
WDQS morre aos 60 s (comprobado cun 9 MB truncado): (1) SPARQL mínimo
persoa-INE por provincia; (2) wbgetentities por lotes de 50 para etiquetas
(gl→es→en), datas, ocupación e artigo na Galipedia.

Aparecen 316 códigos INE, tres máis ca concellos actuais: son persoas
nacidas en municipios fusionados (Cerdedo, Cotobade, Oza/Cesuras). É
información, non erro.

ADR-0003 aplícase á letra: a sección "Persoas" ENLAZA (á Galipedia ou a
Wikidata), non afirma; a licenza CC0 dos datos estruturados verificouse na
política oficial e cítase na ficha. Para persoas vivas só nome, ocupación
e artigo público (§17/§25).

---

## ADR-0030 — Entidades, BIC e Camiños: tres conectores rápidos

**Data:** 2026-07-29 · **Estado:** aceptada

**Entidades (36.190):** o nivel entre parroquia e casa, con poboación 2024
por aldea. O buscador pasa a dúas etapas: índice principal instantáneo
(4.151) + índice compacto de 2,2 MB que só se descarga cando unha busca de
≥3 letras dá poucos resultados (§24). Unha aldea como Froxán atópase e
voa ao punto. Terceira colisión de nomes entre fontes da Xunta documentada:
a capa de entidades escribe "Coruña, A" e "Oza-Cesuras" onde a de límites
di "A Coruña" — a normalización cobre artigo posposto e guións.

**BIC (664):** con categoría e disposición de declaración (DOG/BOE).
Excepción razoada a ADR-0014: un BIC está declarado publicamente por lei,
con sinalización e visita; a coordenada precisa non desprotexe nada.
Visibles desde zoom 8,5 como puntos dourados co bordo óxido.

**Camiños de Santiago (8 trazados delimitados):** banda dourada tenue
sempre visible — Francés, Inglés, Portugués, Norte (dous), Fisterra e Vía
da Prata, co nome no popup.

---

## ADR-0032 — As seis lentes activas: que amosa cada unha e con que dato

**Data:** 2026-07-29 · **Estado:** aceptada

Complétanse catro lentes nunha pasada, todas con dato real e verificado:

- **XENTE** — coroplético diverxente da variación de poboación 1900→hoxe,
  calculado no cliente con `feature-state` (por iso a fonte de concellos
  leva `promoteId: "ine"`). Fusiona censos do INE e serie anual do IGE.
- **MEMORIA** — coroplético de DENSIDADE DOCUMENTAL (mencións na Gazeta +
  pezas do fondo dixital) e 11 eventos históricos xeorreferenciados de
  Wikidata. A lenda avisa de que non mide importancia histórica: un nome
  común aparece máis.
- **CULTURA** — a Galicia oculta (13 coleccións) e os 87 museos.
- **LENDAS** — bestiario de 42 seres míticos (Wikidata CC0, 12 con imaxe de
  Commons) coa clase de evidencia impresa na cabeceira, e as fontes santas
  no mapa reutilizando a fonte de coleccións cun filtro.

**Honestidade sobre os naufraxios:** buscáronse en Wikidata por tres vías
(bbox, P131*, P17+filtro) e NON existen xeorreferenciados en Galicia; só
batallas. En vez de forzar unha capa baleira, MEMORIA constrúese co que si
hai. O catálogo de Lema (~4.000 naufraxios) segue pendente de permiso.

**Primeiro contacto premium:** o panel baleiro amosa agora as cifras reais
do que a plataforma sabe (40.288 lugares, 538.222 topónimos, 108.856
mencións…) lidas de `cifras.json`, non escritas a man.

---

## ADR-0033 — O mar entra por Pesca de Galicia: 23 anos de primeira venda

**Data:** 2026-07-29 · **Estado:** aceptada

Ingírense 23 anos (2003-2025) de primeira venda nas lonxas: ~4,4 millóns de
vendas, 67 lonxas, 357 especies. Cada ano son 18 MB, así que o conector
AGREGA por lonxa e por especie antes de que nada chegue ao navegador (§24).

**Trampa de codificación resolta á terceira:** o ficheiro leva BOM de UTF-8
e corpo UTF-8, pero a consola de Windows facía crer que era latin-1. A
proba definitiva foi un `decode("utf-8", errors="strict")` illado, non a
vista da terminal. Documentado porque é o tipo de erro que se propaga a
todos os nomes propios.

**Xeolocalización en tres niveis (scripts/lonxas-xeo.py):** o CSV dá o nome
da lonxa e nada máis. O cruce por nome puro metía burbullas en Lugo e
Ourense, porque hai un Cangas en Foz e outro no Morrazo. A corrección
encadea tres fontes de posición, da máis precisa á menos, e cada punto di
de cal veu: nomenclátor de entidades (22), microtoponimia da RAG restrinxida
a tipos de asentamento (42) e centroide do concello como último recurso (1,
marcado "posición aproximada" no popup). Sobre as tres actúan dous filtros:
a provincia declarada no CSV e a distancia real á liña de costa, extraída da
unión dos 313 concellos percorrendo TODOS os polígonos do MultiPolygon —
quedarse co primeiro daba 4 vértices e tiraba case todo. Resultado: 65 de 67
lonxas situadas, o 100,0 % dos quilos. Baldaio e Panxón quedan sen punto (o
único Baldaio do nomenclátor está a 20 km do mar, logo non é o porto) e dise:
non se inventa unha posición.

No mapa (lente TERRA): círculo proporcional ao valor do último ano, co
popup dando toneladas, euros e a variación en peso desde 2003 — que en
moitos portos é a historia real do declive pesqueiro.

## ADR-0035 — A accesibilidade compróbase, non se declara (2026-07-29)

**Contexto.** §23 esixe WCAG 2.2 AA. Estaba escrito e respectado
por costume (roles, `aria-label`, foco), pero nunca medido. Unha esixencia que
non se mide non se cumpre: crese que se cumpre.

**Decisión.** `apps/web/scripts/a11y.mjs` audita as seis lentes máis o
viewport móbil de 390 px contra seis criterios: 1.3.1, 1.4.3, 2.1.1, 2.4.7,
2.5.8 e 4.1.2. Calcula o contraste real resolvendo o fondo efectivo pola
árbore do DOM (a app usa fondos translúcidos sobre o mapa, así que o valor
declarado non serve) e conta cantos controis se alcanzan realmente tabulando.

**Non se usa axe-core.** Isto é unha soa pantalla cun `<canvas>` no medio.
O que importa aquí non é a listaxe xenérica senón que todo o que o mapa
ofrece teña camiño alternativo, e iso compróbase mellor contra este DOM.

**As exencións do estándar cóntanse, non desaparecen.** 1.4.3 exime os
controis inactivos e 2.5.8 as ligazóns dentro dunha frase. En vez de
filtralas en silencio, o informe di cantas hai de cada tipo: se algún día
unha delas deixa de ser exención, vese.

**Que atopou e que se arranxou.**
- O buscador tiña `placeholder` pero non nome accesible (4.1.2). Un
  placeholder desaparece ao escribir e non todos os lectores o anuncian.
  Engadido `aria-label`.
- A lente AGORA, desactivada, quedaba en 2,5:1. Está exenta por ser un
  control inactivo, pero exento non é ilexible: subiuse a granito-300 (4,2:1).
- As dúas ligazóns da barra de atribucións miden menos de 24 px de alto.
  Están exentas por ir dentro dunha frase, e así se declara.

**Resultado:** 0 incumprimentos nas seis lentes e no móbil, 35 de 35 controis
alcanzables co tabulador, `lang="gl"`. `node scripts/a11y.mjs` sae con código
1 se algo rompe, para que non poida degradarse en silencio.

## ADR-0036 — Medir a primeira carga antes de opinar sobre ela (2026-07-29)

**Contexto.** §24 prohibe descargar datasets completos ao navegador. Como
`public/datos/` pesa 165 MB e a app fragmenta por concello, dábase por feito
que se cumpría. Ninguén o medira.

**Decisión.** `apps/web/scripts/rendemento.mjs` pesa cada resposta das seis
lentes e comproba explicitamente que os catro conxuntos pesados (índice de
entidades, toponimia, patrimonio e persoas por concello) NON aparecen na
primeira carga. Mídese `transferSize` da Resource Timing API, non o corpo
descomprimido: o corpo dá 4,4 MB e o que cruza a rede eran 1,21 MB, e
optimizar contra a cifra equivocada leva a decisións equivocadas.

**Que atopou.**
- As xeometrías traían 14,5 decimais de media, herdados do dobre flotante do
  ArcGIS. O quinto decimal xa é un metro.
- `gazeta.json` cargaba 441 kB de titulares dos 313 concellos para amosar
  tres liñas dun só.

**Que se fixo (`scripts/adelgazar.py`).** Redondeo a 5 decimais e partición
da Gazeta en resumo + `gazeta/{ine}.json` preguiceiro, co mesmo patrón que xa
usaban persoas, memoria e patrimonio.

**Non se simplifica a xeometría.** Douglas-Peucker por feature deforma o
litoral e abre fendas entre concellos veciños, porque cada un decide por
separado que vértices tira. Redondear é seguro: dous veciños comparten os
mesmos vértices e o mesmo redondeo dálles o mesmo resultado.

**Resultado:** 1.213 kB → **619 kB** transferidos na primeira carga (-49 %),
mapa listo en 3,0 s. `concellos.geojson` baixa de 1.766 a 884 kB e
`gazeta.json` de 552 a 73 kB. As once probas de regresión seguen en verde.

## ADR-0037 — As sondas medían seis veces a mesma lente (2026-07-29)

**O erro.** `a11y.mjs` e `rendemento.mjs` navegaban a `?lente=terra`,
`?lente=lume`… e o parámetro real do estado é `?l=` (lib/estado-url.ts).
`estado-url.ts` ignora o que non recoñece e cae en TERRA, así que as dúas
sondas mediron seis veces TERRA e informaron das seis lentes. Deron verde
por non mirar.

**Por que importa máis do que parece.** Unha proba que pasa sen probar é
peor ca non ter proba: dá permiso para deixar de mirar. O informe de
accesibilidade dicía "0 incumprimentos nas seis lentes" e era certo só
dunha. Ao corrixilo apareceu de inmediato que LENDAS ten 36 controis e as
demais 35, e que LUME baixa 520 kB máis ca a base.

**Correccións que trouxo consigo.**
- O denominador de 2.1.1 contaba controis que NON deben recibir foco: a
  lente AGORA (`disabled`) e as ligazóns dentro da atribución pregada
  (`<details>` pechado, ás que se chega polo `<summary>`, que si é
  focalizable). Daba "33 de 32". Agora exclúense e dise cal falta polo nome.
- O teito de peso era un só número para todo. Son dúas cousas distintas: a
  carga base págaa todo o mundo sen pedila (700 kB) e o que engade unha
  lente págao quen a abre a propósito (700 kB máis). Un só número daba por
  fallo os 1.139 kB de LUME, que son 619 de base e 520 de abrir a lente.

**Estado real, agora si medido lente a lente:** base 619 kB; XENTE +0,
MEMORIA +3, LENDAS +33, CULTURA +47, LUME +520 kB. 0 incumprimentos AA nas
seis. `concellos.geojson` transfire 252 kB (era 643 antes do redondeo).

**Xeneralización de perímetros de lume.** Aos incendios si se lles aplica
Douglas-Peucker (55 m), ao contrario ca aos concellos: un lume non comparte
fronteira con ninguén, así que non se poden abrir fendas. Compróbase o
desvío de área e dise: 0,53 % en SIRFOG, 0,01 % en EFFIS.

## ADR-0038 — Árbores senlleiras: 205 seres vivos con biografía (2026-07-29)

O Decreto 67/2007 protexe árbores CONCRETAS —a carreira de tilos do Pazo de
Oca, o metrosideros do xardín da policía da Coruña— polo seu porte, idade ou
historia. Son os únicos seres vivos que Galicia protexe un a un, e por iso
van na lente CULTURA e non nunha capa ambiental: aquí contan como patrimonio.

157 árbores individuais e 48 formacións, en 96 concellos, inventariadas pola
USC (Antonio Rigueiro). Capas 0 e 1 de
`ideg.xunta.gal/servizos/rest/services/DistribucionEspecies/Biodiversidade`.

**Aviso que vai no código e no popup:** o campo chámase `DIAM_COPA` e é o
diámetro da COPA. Esta capa non trae diámetro normal nin perímetro de fuste,
así que non se pode dicir "grosor do tronco" por moito que apeteza.

**Licenza.** O rexistro ISO desta capa é de 2015 e di literalmente "Consultar
co responsable dos datos", que non é unha licenza. O aviso legal do portal de
mapas da Xunta si o é, e autoriza expresamente a reutilización "para usos
comerciais e non comerciais" coa obriga de citar a fonte; os rexistros
modernos do mesmo Xeocatálogo xa declaran CC BY 4.0. Tómase esa.

## ADR-0039 — Un derivado sen orde que o reproduza envellece en silencio (2026-07-29)

**Contexto.** `memoria-densidade.json` servíase á lente MEMORIA sen ter no
repositorio quen o escribise: creárase a man nunha sesión anterior. Cando a
segunda colleita de Hispana levou o fondo dixital de 20 concellos a 207, o
coroplético seguiu pintando os 20. Ninguén rompeu nada: simplemente non había
quen o volvese calcular.

**Decisión.** `scripts/memoria-densidade.py` reconstrúeo desde as súas dúas
fontes (`gazeta.json` e `memoria-resumo.json`) e informa do cambio contra a
versión anterior. Regra xeral que se adopta: **todo ficheiro de
`public/datos/` ten que ter unha orde que o xere.** Se non a ten, non é un
derivado, é un dato inventado con boa letra.

**O que destapou.** A partición da Gazeta en resumo + detalle (ADR-0036)
levara os recontos das formas históricas do nome (Arteijo, Finisterre…) aos
ficheiros de detalle, e o resumo quedou só co nome actual. A Gazeta baixou de
108.856 a 46.535 mencións sen que ninguén tocase un dato. Arránxase gardando
`n_hist` no resumo, e o script de adelgazamento xa o escribe así.

**Estado:** 313 concellos, 207 con fondo dixital, 108.856 mencións na Gazeta
e 186.868 pezas do fondo dixital.

**Aviso que segue en pé.** Isto mide canto se escribiu cun nome, non
importancia histórica. Ordes acumula 27.805 mencións porque "ordes" é unha
palabra común en castelán do XIX. A lenda do mapa dío, e non se corrixe o
dato: corrixir sería inventar un criterio.

## ADR-0040 — Un concepto, un nome; e cada cousa atada ao seu lugar (2026-07-29)

**Contexto.** Revisión da organización dos datos antes de deseñar a interface
definitiva. O problema non se ve mirando unha capa: vese ao intentar escribir
un compoñente que sirva para todas.

**O que había.** Cinco maneiras de dicir "concello" (`ine`, `co`,
`ine_concello`, `concello`, e nada), dúas de dicir "nome" (`n`, `nome`) e
catro de dicir "tipo" (`t`, `c`, `cat`, `clase`). Cada capa nova obrigaba a
escribir o seu popup a man, e por iso `page.tsx` chegou a 1.612 liñas con 16
`addSource`, 23 `addLayer` e 12 popups.

Peor: **1.634 elementos que o mapa debuxaba non se podían unir a un lugar.**
`ocultas` e `senlleiras` traían o NOME do concello en texto —unir por nome é
o que meteu lonxas en Lugo (ADR-0037)— e `museos` non traía nin iso. A
pregunta fundacional do proxecto, "que hai neste lugar", non se podía
responder para eles.

**Decisión.**
1. Vocabulario único en todo o que se serve: `n` nome · `d` descrición ·
   `t` tipo · `ine` concello · `pa` parroquia. O propio de cada capa (a
   altura dunha árbore, os quilos dunha lonxa) queda como está.
2. `scripts/normalizar.py` ata cada elemento ao seu concello **pola
   xeometría** (punto dentro de polígono), non polo nome. 1.623 atados; os 3
   que caen fóra quedan sen `ine` e non se lles inventa un.
3. Os percorridos que atravesan varios concellos (os Camiños) levan `ines`,
   en plural, porque un Camiño non está nun concello: pasa por trinta.
4. `indice.json` tamén pasa a `n`. Antes o comparador tiña unha columna
   lendo `base.nome` (do mapa) e a outra `outro.nome` (do índice): a
   asimetría era o síntoma.

**Comprobado:** as 15 probas de regresión da interface seguen en verde.

## ADR-0041 — Distinguir "aquí non hai" de "aquí non se mirou" (2026-07-29)

**Contexto.** Un concello sen nada nunha sección da ficha estaba a dicir
dúas cousas moi distintas coa mesma cara en branco. O fondo dixital cobre 207
dos 313 concellos: nos outros 106 a ficha quedaba baleira coma se non
existise nada publicado sobre eles, cando o que pasa é que a colleita OAI-PMH
vai pola metade. Iso é mentir por omisión, e vai contra §3.1 e §30.

**Decisión.** `scripts/cobertura.py` escribe, por concello e por fonte, canto
hai e en que estado está:

  · `hai` — temos isto, e cantos.
  · `baleiro` — buscouse en toda Galicia e aquí non hai. **Iso É un dato.**
  · `sen_colleitar` — aínda non se mirou aquí. **Iso NON é un dato.**

O estado non se adiviña: cada fonte declara se é completa. As dúas que medran
por colleita (fondo dixital e mapas antigos de Commons) saben ONDE miraron, e
fóra dese conxunto a ausencia non conta como información.

**Na interface.** A sección "Que sabemos deste lugar" abre a ficha e serve de
índice dela. Tres aparencias: reconto en azul, atenuado para o buscado e
baleiro, e riscado laranxa con "?" para o que non se colleitou, cunha liña
que o explica. **383 celas** estaban a amosarse como ausencia sen selo.

**Efecto lateral que importa para deseñar:** agora hai unha soa consulta que
contesta "que sabemos deste lugar", en vez de quince peticións e quince
formas distintas de `por_concello`.

## ADR-0042 — 2,7 millóns de observacións sen descargar ningunha (2026-07-29)

**Contexto.** GBIF ten 2.728.431 observacións de seres vivos en Galicia. A
pregunta que interesa —que vive neste concello— é agregada, así que baixar os
rexistros sería mover centos de megas para contestar algo que se pode contar
no servidor.

**Decisión.** GBIF acepta un polígono como filtro. Pregúntaselle 313 veces,
unha por concello, con `limit=0` (queremos o reconto, non as filas) e facetas
de especie. Dúas peticións por concello en vez de 2,7 millóns de filas.

**A agrupación GADM non serve.** Galicia é `ESP.12_1` e as provincias son o
nivel 2, pero o nivel 3 en Galicia son comarcas sen nome (`n.a. (145)`). Hai
que ir polo polígono real.

**Reanudable, porque oito minutos de rede rompen.** A primeira pasada deixou
261 dos 313 e os 52 restantes caeron xuntos ao final: sinal de límite de
peticións, non de datos ausentes. O conector le o que xa hai e salta eses
concellos, e garda cada 20. Un proceso que morre pola metade non deixa un
ficheiro coa metade dos concellos parecendo completo.

**A suma non é un total, e dise.** Os polígonos simplificados solápanse nos
bordos: a suma dos 313 concellos (2.837.304) supera en 4 % o total que GBIF
dá para Galicia. Cada reconto vale para o seu concello; a suma non vale como
cifra rexional, e o ficheiro dío.

**O aviso que fai honesta a sección.** Santiago encabeza a lista con 115.720
observacións porque ten universidade, non porque teña máis natureza. Sen esa
liña o número engana, así que vai no propio dato e amósase na ficha.

**Privacidade (§25) aplicada tamén á natureza.** Unha coordenada precisa
dunha orquídea rara ou dun niño facilita a colleita ilegal ou a molestia.
Publícanse recontos e nomes a escala de concello —a resolución dos atlas de
distribución publicados— e ningunha coordenada. GBIF xa escurece os rexistros
sensibles e este conector non desfai ese traballo.

**Licenza.** Cada rexistro de GBIF ten a súa (CC0, CC BY ou CC BY-NC), polo
que o conxunto NON se pode redistribuír. O que se publica non son rexistros
senón feitos agregados derivados deles, citando a GBIF.

**Resultado:** 313 concellos, 2.837.304 observacións agregadas, 101 especies
resoltas con nome vulgar en galego cando existe (paporrubio, porco bravo,
papuxa das amoras).

## ADR-0043 — Rede Natura 2000: a pregunta non é o polígono (2026-07-29)

**Contexto.** A ficha dun lugar non podía contestar unha pregunta con
consecuencias reais: **este sitio está protexido?** Unha ZEC ou unha ZEPA non
son unha estatística, son unha limitación legal sobre o que se pode facer nese
monte.

**KMZ e non shapefile.** MITECO publica os dous. O SHP son 132 MB en
coordenadas proxectadas e nesta máquina non hai `pyproj`; o KMZ son 19 MB e o
KML vai sempre en lon/lat WGS84. Menos rede e menos dependencias para o mesmo
dato. (A ruta que a propia web de MITECO enlaza dá 400. A que
funciona é a directa a `/content/dam/`.)

**Non se serve a xeometría.** 86 espazos son 725 kB, que cargarían no arranque
de TERRA e romperían o teito de §24. Pero é que ademais **a pregunta da ficha
non é o polígono, é a resposta**: que espazos protexidos toca este concello.
Iso pesa 40 kB, trinta veces menos. A xeometría queda en bronze, lista para
cando o mapa teña un interruptor que a mereza.

**Unha inferencia marcada como tal.** O KMZ só afirma `ZEC: SI`. Non trae
campo de ZEPA, e os 18 espazos galegos sen esa marca teñen todos código
`ES0000…`, que na codificación oficial corresponde a ZEPA. Iso é unha
dedución nosa, non algo que o ficheiro diga, así que vai nun campo aparte
(`t_inferido`) e a ficha escríbeo distinto: **«probable ZEPA»**. §3.2 non
distingue entre dato e interpretación só para a historia.

**86 e non 73.** O informe de fontes daba 73 espazos polo campo administrativo
"GALICIA". Filtrando pola xeometría real saen 86: os 13 de diferenza son
espazos que cruzan desde Asturias e desde León e que tocan concellos galegos.
Para a pregunta "que hai neste concello", eses contan.

**Non se usa a capa da Xunta** aínda que sexa máis lixeira: declara
CC BY-NC-SA 3.0, e o NC contaminaría o resto do proxecto. A de MITECO permite
uso libre citando a fonte.

**Resultado:** 86 espazos protexidos, 229 dos 313 concellos teñen algún.

## ADR-0044 — As capas do mapa pasan a ser datos (2026-07-29)

**Contexto.** Engadir unha capa obrigaba a tocar seis sitios: `addSource`,
`addLayer`, o manexador de clic, os dous de cursor, a lista de visibilidade da
lente e o `fetch`. `page.tsx` chegou a 1.621 liñas con 16 fontes, 23 capas e
12 popups escritos un por un. O custo real non era a lonxitude: era que cada
capa se parecía á anterior *case* en todo, e as diferenzas eran accidentes en
vez de decisións. Cada capa nova era unha ocasión de esquecer algo, e
esquecéuse: as senlleiras seguían pintando o radio por `clase` despois de que
o campo pasase a chamarse `t` (ADR-0040), e ningunha proba o viu porque as
probas miraban o popup.

**Decisión.** Dous ficheiros novos:

- `lib/catalogo.ts` — **datos, non código**. Doce capas temáticas, cada unha
  un obxecto: de onde saen os datos e CANDO se piden, como se debuxa, que di
  o popup, en que lentes aparece. Engadir unha capa é escribir unha entrada.
- `lib/mapa-capas.ts` — o único sitio que fala con MapLibre polas capas
  temáticas. Monta, acende, apaga e carga.

`page.tsx` baixa de 1.621 a 974 liñas. **O total non baixa** (catálogo e
montador suman 666): non era un problema de tamaño senón de sitio.

**Un `ficha()` común para os popups.** Todos tiñan a mesma anatomía escrita
doce veces. Agora a fonte é un parámetro **obrigatorio** desa función: §3.1
di que toda afirmación abre a súa fonte, e así non se pode esquecer.

**O que NON entra no catálogo, e non por descoido.** O esqueleto territorial
(concellos, parroquias) e os dous coropléticos dependen da selección e do
`feature-state`. Meterllos á forza faría o catálogo máis xeral e menos claro.

**Punto de inspección.** `window.__mapaGalicia` exponse a propósito para que
unha proba poida preguntarlle ao mapa real que capas existen e cales están
acesas, en vez de fiarse de que o ficheiro está ben escrito. Non é API. Todo
o que hai nese mapa xa é público.

**A quinta porta, e o que NON pode comprobar.** `scripts/catalogo-test.mjs`
abre as seis lentes e verifica que as 15 capas están montadas e acesas onde
toca. Pero compara o mapa contra o mesmo catálogo que o produce: **non
detecta que unha capa estea na lente equivocada**, porque se se cambia o
catálogo o mapa obedece e os dous concordan. Comprobouse mutando o catálogo
(non cae, e é correcto que non caia) e mutando `aplicarLente` (cae con catro
fallos). Verifica a fontanería, non o criterio, e o comentario do ficheiro
dío para que ninguén lle pida máis do que dá.

**A proba naceu dando verde sen mirar.** O `split` partía por `"\n  {\n"` e o
repositorio garda CRLF: lía cero capas e pasaba. É a segunda vez nesta obra
(a primeira foi `?lente=` en vez de `?l=`, ADR-0037). Agora leva un cinto de
seguridade: se o parseo devolve case nada, peta.

**Estado:** 19 probas de regresión, 5 portas de calidade e 29 probas de
Python en verde. Corrixiuse de paso o radio das senlleiras.

## ADR-0045 — Memoria climática: 95 anos de temperatura diaria sen clave (2026-07-29)

**Contexto.** A meteoroloxía era un dos tres dominios sen ningunha
ingesta, e estaba bloqueada por unha razón tonta: MeteoGalicia e
AEMET esixen clave por autoalta, que hai que pedir a man.

**A tentación que se rexeita.** Open-Meteo non pide clave e ten reanálise
desde 1940. Pero a súa capa gratuíta di literalmente **"Commercial use ❌"**.
Collela e mirar para outro lado sería incoherente co criterio que levou a
rexeitar a capa CC BY-NC-SA da Xunta hai dúas horas (ADR-0043). O criterio
non pode depender de canto apetece o dato.

**Decisión: GHCN-Daily da NOAA.** Obra do goberno federal dos EE. UU., logo
**dominio público**: sen clave, sen límite, sen restrición comercial. E
resulta ser mellor dato: medidas reais de estación, non reanálise.

**Que hai.** Seis estacións, 361 anos completos, 133.350 días medidos.
A Coruña ten temperatura e precipitación diaria desde 1931; Santiago desde
1944. Ourense (Instituto) pechou en 1969 e inclúese precisamente por iso.

**O que se publica.** Non a serie diaria —serían 133.350 filas ao navegador—
senón o agregado anual e os récords: o día máis quente, o máis frío, o de
máis choiva, e a diferenza entre a media da primeira e da última década.
Na Coruña: 39,6° o 28-08-1961, −3° o 22-02-1948, 132,7 mm o 08-03-1999, e
**+1,9° entre a primeira e a última década**.

**Seis estacións non son 313 concellos, e dise.** Non se interpola nin se
reparte: cada ficha di a que estación pertence e **a que distancia está**
(mediana 36 km, máxima 95). Sen esa distancia, un número medido a 90 km
parece local e non o é. Unha serie de 95 anos medida nun sitio non se
converte en 313 series inventando o que pasou nos outros 312.

**Dúas trampas do servizo, documentadas no conector.** As respostas longas
córtanse (pídese por tramos de 15 anos) e `units=metric` non se respecta
sempre nas series vellas, así que hai que comprobar o rango do valor: unha
TMAX de 970 son 97,0 décimas de grao, non 970°.

**Anos incompletos fóra.** Só entran os anos con 300 días medidos ou máis:
un ano a medias daría un récord falso.

## ADR-0046 — Un derivado que non é idempotente é unha trampa (2026-07-29)

**O que pasou, dúas veces.** `partir_gazeta()` move os recontos das formas
históricas do nome (Arteijo, Finisterre…) ao ficheiro de detalle. Na segunda
execución eses recontos xa non están no ficheiro común, así que se recalculan
como cero e a Gazeta baixa de **108.856 mencións a 46.535**. Ninguén tocou un
dato: só se volveu executar unha orde que se supón que se pode volver
executar. Detectouse a primeira vez por casualidade, e a segunda tamén.

**Decisión.** A función le agora de volta o detalle que ela mesma escribiu, e
`scripts/idempotencia.py` executa cada derivado dúas veces e compara os bytes.
Non entran os conectores que baixan da rede: aí é normal que cambien.

**O que atopou nada máis nacer.** `memoria-densidade.py` levaba fallando ao
final desde a unificación de vocabulario (ADR-0040): quedaba un `e["nome"]`
onde xa había que dicir `e["n"]`. Non se notara porque o ficheiro escríbese
antes desa liña e porque as execucións ían cun `| head -4` que se comía o
erro. Sae con código distinto de cero desde hai horas e ninguén o vira.

**E un falso positivo, corrixido.** A primeira versión da proba dicía que tres
derivados "se degradan ao repetirse" cando o que pasaba é que non chegaran a
executarse: silenciaba a saída cun `StringIO` pelado e todos os guións
empezan por `sys.stdout.reconfigure()`, que un `StringIO` non ten. Un falso
positivo é tan malo coma un falso negativo, e por iso a proba distingue agora
"cambia" de "non se puido executar".

**Estado:** os catro derivados comprobados son estables. Gazeta 108.856,
fondo dixital 262.145 pezas en 214 concellos.

## ADR-0047 — Raspar non é o primeiro recurso, é o último (2026-07-29)

**Revisión completa do que se pode raspar** en `docs/SCRAPING-E-REPOSITORIOS.md`.
Léronse os `robots.txt` reais de 25 sitios. Dúas conclusións que mandan sobre
todo o demais:

**1. Galiciana veta o raspado automático.** O seu `robots.txt` pecha a porta
aos rastrexadores. É a biblioteca dixital de Galicia, é
exactamente o que máis interesaría, e **non se raspa**. Non hai interpretación
posible.

**E aínda así o seu contido está no proxecto**, pola porta e non pola
rendija: Galiciana expón os seus metadatos vía **Hispana** por OAI-PMH, un
protocolo que existe para ser colleitado. A lección xeral queda escrita:
cando un sitio veta o raspado, adoita haber un canal oficial que non o veta,
e buscar ese canal é mellor que buscar unha excusa.

**2. `robots.txt` e licenza son dúas portas distintas.** patrimoniogalego.net
permite percorrer as fichas (`Disallow: /wp-`, `Crawl-delay: 10`) pero non
declara licenza. Poder ler non é poder publicar. Segue dependendo dun correo.

**Ningunha das fontes en uso veta o raspado automático**: comprobado un por un en
GBIF, Commons, NOAA, IGE, BOE, INE, PARES, IDEG, Hispana, Zenodo, MITECO,
Archive e Wikidata.

## ADR-0048 — «Que se investigou aquí»: referencias, non obras (2026-07-29)

Faltaba unha dimensión enteira: a plataforma sabía que hai nun lugar e quen
naceu nel, pero non que se **estudou** nel. Zenodo (CERN) dá 3.278 rexistros
para Galicia, e o cruce por nome de concello deixa **493 referencias en 142
concellos**.

**Publícase unha referencia, non unha obra**: título, DOI, ano, tipo e a
licenza que declara cada peza. As licenzas son mixtas (CC0, CC BY, CC BY-NC-SA
e "sen declarar"), polo que o conxunto NON se pode redistribuír — e non se
redistribúe. Citar unha obra e ligar ao seu DOI non depende da súa licenza.

**Non son 313 consultas** senón unha colleita acoutada que se cruza en local:
castiga menos o servizo e permite aplicar o mesmo filtro de nomes ambiguos ca
os mapas antigos.

**Dous fallos silenciosos, atopados e pechados.** Zenodo limita a 25 por
páxina sen autenticar e limita o ritmo. A primeira versión pedía 100, recibía
400 e facía `break`: o conector remataba dicindo **«0 rexistros»** coma se
Galicia non tivese investigación. A segunda paraba calada na páxina 30 e daba
750 de 3.278 como se fose o total. Agora hai reintentos con espera e o
manifesto declara `colleita_completa`, para que un resultado parcial non se
poida confundir cun completo.

## ADR-0049 — «Non hai mapa titulado» non é «non hai mapa» (2026-07-29)

277 concellos aparecían con «Mapas antigos ?» na ficha, marcados como *sen
colleitar*. Era falso: buscáronse os 313 en Commons, coas formas actuais e
históricas do nome. O que pasa é que a cartografía histórica nomea costas,
cidades e provincias, non cada concello rural.

Dúas correccións:
- A fonte pasa a **completa**, cunha nota que declara o alcance do método: un
  cero significa que non hai mapa TITULADO así, non que o lugar non estea
  cartografado.
- Cando non hai ningún, a ficha **deixa de calar** e remite ao que si existe:
  as follas do IGN de ≈1915 e ≈1930, que cobren Galicia enteira e están na
  liña do tempo.

«Sen colleitar» baixa de 376 celas a 99, e as 99 son só o fondo dixital, que
segue colleitándose de verdade.

## ADR-0050 — A colleita de Hispana, rematada: «sen colleitar» chega a cero (2026-07-29)

343.159 rexistros baixados, o **set galego completo** (declaraba 341.359).
374.559 procesados contando as colleitas de prensa histórica, 267.955 cunha
mención de concello identificable, **358.322 pezas** repartidas en 214
concellos.

**A consecuencia que importa non é o número, é o estado.** `cobertura.json`
pasa a ter **cero celas en «sen colleitar»**: xa non existe ningún sitio onde
a ficha amose branco sen saber por que. Todo o que está baleiro está baleiro
porque se buscou e non hai, e iso é un dato.

E non houbo que lembrarse de cambiar nada: `estado_do_fondo()` compara o
baixado co total declarado e decidiu soa que a fonte xa é completa
(ADR-0046 aplicado a outra cousa).

**A proba de cobertura caducou por ter razón o código.** Dicía «Gomesende ten
fontes sen colleitar» e deixou de ser certo ao rematar a colleita, así que
fallaba. Corrixida para derivar a expectativa do propio `cobertura.json`: se
en toda Galicia non queda nada sen colleitar, iso é o éxito e non un fallo. O
que si se esixe sempre é o contrario — que unha marca «?» nunca apareza sen a
súa explicación ao carón.

## ADR-0051 — O medio século que faltaba na liña do tempo (2026-07-29)

**O oco.** A máquina do tempo saltaba de 1956 a 2003: corenta e sete anos nos
que Galicia se transformou máis que en ningún outro momento —a emigración, a
concentración parcelaria, o eucalipto, a costa construída— e non se podían
ver. A razón era razoable: o PNOA histórico do IGN é a fonte que se sondou, e
os seus voos intermedios **non teñen imaxe sobre Galicia** (comprobado en
`epocas.json`).

**O achado.** Enumerando o catálogo do IDEG apareceron 111 servizos, e entre
eles os voos propios da Xunta. Sondados cos mesmos dez puntos que usa
`arquivo-nos tempo sondar`, para que a cifra sexa comparable e non unha
impresión:

| Voo | Cobertura |
|---|---|
| Interministerial 1980-86 | **10/10 — Galicia enteira** |
| Voo 1999-2000 | 7/10 |
| Costa 1994-97 | 6/10 |
| Cidades 1946 | 6/10 (non engadido: solápase co de costa) |

O Interministerial é o achado: **é o único voo que cobre Galicia enteira
entre 1956 e 2003**, e é precisamente o que o IGN daba por baleiro. A Xunta
tíñao.

**A liña do tempo pasa de 17 a 20 épocas** e queda: ≈1915 · ≈1930 · 1946 ·
1956 · **1980-86 · 1994-97 · 1999-2000** · 2003 … Actual.

**Dous erros de orde, e o que se fixo para que non volvan.** Ao meter 1946
quedou «≈1915, 1946, ≈1930»; ao meter os voos da Xunta quedarían antes de
1956, porque `cargarEpocas` concatenaba as propias diante das sondadas e iso
só funcionaba mentres todas as propias fosen anteriores. Agora a listaxe
completa ordénase por ano cun `ordenar()`, con «Actual» sempre ao final.

**Renomeouse `EPOCAS_MAPA_HISTORICO` a `EPOCAS_PROPIAS`**, porque xa non son
só mapas: hai fotografía aérea. E `cifras.py`, que contaba as épocas lendo
ese nome, **petou ao instante** en vez de devolver un número menor sen avisar.
Iso é o comportamento que se buscaba ao escribilo así (ADR-0034): agora
comproba a marca e di que hai que actualizar a conta.

## ADR-0052 — Fontán, 1845: a liña do tempo empeza setenta anos antes (2026-07-29)

A Carta Xeométrica de Galicia de **Domingo Fontán**, levantada entre 1817 e
1834 e gravada en 1845, é o primeiro mapa científico do país. No proxecto
figuraba desde había semanas como «pendente de xeorreferenciar (warping ou
WMS externo)».

**Non facía falla: xa estaba feito.** O IDEG serve `Raster/Fontan` como
MapServer con WMS activado. Sondado nos puntos de control: **6 de 6**. É
Galicia enteira, non un anaco.

Detalle que custou un intento: hai dous servizos chamados `Fontan`. O de
`MapasBase` ten dez capas (carátula, batimetría, sombreado) e **non ten WMS**;
o de `Raster` ten unha soa capa, `MapaFontan`, e si o ten. Mirar o REST antes
de dar por perdido o WMS aforrou descartalo.

**A liña do tempo pasa a empezar en 1845** e queda con 21 épocas:
1845 · ≈1915 · ≈1930 · 1946 · 1956 · 1980-86 · 1994-97 · 1999-2000 · 2003 …

A mapoteca xa tiña a Carta de Fontán como **imaxes** (folla a folla, desde
Wikimedia Commons). Agora tamén se pode navegar **sobre o territorio**, que é
outra cousa: unha é mirar o mapa, a outra é poñerse enriba del.

## ADR-0053 — As imaxes de cada lugar, e a pregunta que bloquea cinco fontes (2026-07-30)

**As imaxes.** 4.441 fotografías en 312 concellos desde Wikimedia Commons,
cada unha coa súa licenza e autoría. A ficha deixa de ser só texto: Ames abre
cunha foguera de San Xoán.

Tres cousas que custaron e convén non repetir:
- A categoría de Commons de cada concello **non se adiviña polo nome**
  («Muros, A Coruña» non existe). Sáese de Wikidata, e alí os concellos
  galegos son `P31 = Q2276925` — **non** `Q2074737`, que é o tipo español e
  devolve 6.213 municipios dos que só DOUS son galegos.
- **Un nivel de subcategorías e non máis**: dous niveis desde «Ourense»
  acaban en fotos de Brasil.
- **Fai falla criterio de selección.** A primeira versión ensinaba
  «2003-Abegondo eleccions municipais.png» como retrato do concello, porque
  alfabeticamente «2003-» gaña sempre. Agora as fotografías puntúan por riba
  dos gráficos, e escudos, bandeiras e mapas de situación restan.

## ADR-0054 — Unha soa pregunta bloquea cinco fontes (2026-07-30)

Verificáronse as rutas propostas, e eran correctas:
**os dous ocos que eu clasificara como «insubstituíbles» son accesibles.**

| Fonte | Comprobado |
|---|---|
| **Nomes e Voces** | `vitimas.nomesevoces.net/media/base-datos.csv` · 3,9 MB · **14.952 filas** con `Natural Concello` e `Veciño Concello` · iso-8859-1 · `robots.txt` con `Disallow:` baleiro |
| **APOI** | fichas `/id/eprint/N` responden; a 50 é «A Belén camina», concello Forcarei, informante Dolores Portos, 3-5-1983. O OAI-PMH existe e funciona, pero vive en `/cgi/`, que o robots veta |

**A miña clasificación estaba mal.** Non era que os datos non existisen: era
que non atopara a porta. Queda corrixido.

**Pero as dúas son CC BY-NC**, e iso non estaba na investigación. Nomes e
Voces declara «Recoñecemento-Non comercial-Compartir baixo a mesma licenza»;
o APOI, «Atribución-No Comercial».

É a mesma familia de licenzas que se rexeitou en Open-Meteo (ADR-0045), na
capa de Rede Natura da Xunta (ADR-0043) e nos 298.507 rexistros CC BY-NC-ND
de Europeana. **Rexeitáronse porque o estado comercial do proxecto está sen
confirmar**, non porque a licenza sexa mala.

**Polo tanto hai unha soa pregunta, e desbloquea cinco fontes á vez:**

| Se o proxecto é NON comercial | Se é comercial |
|---|---|
| APOI (~2.100 gravacións orais) | ✘ |
| Nomes e Voces (14.952 vítimas por concello) | ✘ |
| 298.507 rexistros de Europeana | ✘ (quedan 257.197 en dominio público) |
| Rede Natura da Xunta | ✘ (xa se usa a de MITECO) |
| Open-Meteo | ✘ (xa se usa NOAA, que é mellor dato) |

Non se ingire ningunha ata telo respondido. Construír un conector que despois
non se poida publicar sería peor que non telo.

**E unha decisión tomada de antemán para Nomes e Voces:** publicaríanse
**recontos por concello** e ligazón á busca, **non os nomes**. Son vítimas de
asasinato con nome e apelidos; §25 pide ese coidado e é o que fan os
proxectos memorialistas serios.

## ADR-0055 — Uso non comercial: a decisión que desbloquea, e o que custa (2026-07-30)

**Decisión: Arquivo Nós NON terá uso comercial.** Queda escrita en
`meta.uso_comercial: false` no rexistro de fontes, que é onde manda, e non
nunha nota solta.

Mentres estivo sen responder rexeitáronse por defecto todas as licenzas «non
comercial», e iso deixaba fóra cinco fontes de golpe. Agora entran, **pero
non de balde**, e o `ditame_descarga()` sábeo:

- O conxunto queda **atado a NC**. Se algún día se quixese uso comercial,
  habería que retirar estas fontes, non renegociar nada.
- As de «compartir igual» (CC BY-NC-SA) contaxian a obriga ao derivado.
- As de «sen obras derivadas» (CC BY-NC-ND, boa parte de Europeana) seguen
  **sen poder transformarse**: pódense citar e ligar, non recortar nin
  mesturar. O ditame agora rexéitaas explicitamente cunha mensaxe que o di.

## ADR-0056 — Nomes e Voces: recontos, nunca nomes (2026-07-30)

Era o oco máis grave: sabíase cantas persoas naceran en cada concello e non
cantas foran asasinadas nel. Non era un oco técnico, era un silencio.

**14.951 fichas** do CSV de Nomes e Voces (HISTAGRA-USC, UDC e UVigo), en
iso-8859-1 —comprobado decodificando— e con `robots.txt` que permite todo.
Repartidas en **306 concellos**: 10.322 por lugar de nacemento e 12.207 por
lugar de residencia.

**Non se publica ningún nome.** Son persoas asasinadas con nome e apelidos.
A ficha dá o reconto, os tres tipos de suceso máis frecuentes e a ligazón ao
buscador da fonte, que é onde os nomes están contextualizados e onde os
investigadores poden corrixilos. §25 non se aplica só ao expolio.

**Dous números e non un.** «Nadas aquí» e «vivían aquí cando as mataron» son
cousas distintas —Ferrol ten 580 e 914— e sumalas inventaría un terceiro dato
que non existe.

**A táboa de alias, unificada.** Os nomes do CSV son os de 1936 e desde entón
houbo fusións: «Cerdedo», «Cotobade», «Cesuras» e «Oza dos Ríos» xa non
existen. Sen alias perdíanse 524 fichas. Pero a táboa xa estaba escrita
**dúas veces** (en `entidades.py` e `toponimia.py`) e esta ía ser a terceira,
así que se extraeu a `alias.py`, se ampliou coas fusións e cada entrada di
**por que** existe (forma curta ou concello desaparecido). Resultado: cero
topónimos sen casar, agás «Descoñecido», que é un dato e non un fallo.

## ADR-0057 — A ficha cargábase enteira antes de abrila (2026-07-30)

Ao engadir represión e imaxes, o arranque pasou de 700 a **703 kB** e a porta
de rendemento caeu. Subir o teito sería a saída fácil e a maneira de que un
orzamento apodreza.

Mirando que había dentro apareceu o desperdicio de verdade: **dezaseis
ficheiros que describen un LUGAR cargábanse ao abrir o mapa**, e ata que
alguén non escolle un sitio non se mira ningún. Estaban aí «por comodidade».

Agora pídense na primeira selección. O arranque queda en **535 kB e 12
peticións** —mellor que antes de engadir nada— e a ficha segue igual de
completa.

Detalle do proceso que convén lembrar: o filtro que moveu as liñas levouse
tamén tres `fetch` que estaban DENTRO doutros bloques (as lentes CULTURA e
MEMORIA), deixando `.then()` orfos. O compilador colleuno ao instante. Editar
código con expresións regulares funciona ata que non.

---

## ADR-0058 — Europeana entra cunha clave persoal, non de proxecto (2026-07-30)

Europeana contestou pedindo que **primeiro se use unha clave persoal**: só dan
a de proxecto cando ven actividade rexistrada. Non é un rexeitamento, é a orde
correcta, e ademais a persoal abonda de sobra: declara
`ratelimit-policy: "personal";q=100000;w=3600` —cen mil peticións por hora— e o
conector fai **313**.

**A consulta cambiou por medición, non por instinto.** A primeira idea era
baixar os 570.387 rexistros e repartilos despois: 5.704 peticións. Probouse
preguntar concello a concello con `title:"Nome"` acoutado aos tres fondos
galegos e dá resultados moito máis limpos —Allariz pasa de 320 ruidosos a 169
pertinentes— con 313 peticións. Menos carga e mellor dato.

Resultado: **164.000 pezas** repartidas nos 313 concellos.

A clave lese de `EUROPEANA_KEY` e o conector lanza `RuntimeError` se falta.
Non se garda no repositorio: xa houbo unha filtración de chave nun proxecto
anterior e non se repite.

---

## ADR-0059 — Trece recontos de Europeana van marcados por ambiguos (2026-07-30)

O primeiro resultado tiña **Lugo con 63.314 pezas e Miño con 4.234**. Non son
de alí: «Lugo» é a provincia, así que calquera documento provincial leva o
nome no título, e «Miño» é o río.

Podíase descartar eses concellos, ou calar. Ningunha das dúas serve: o dato
existe e é útil, o que non se pode é presentalo como se fose limpo.

Así que se **mide** cales son ambiguos, con dúas probas:

1. **É o nome dunha provincia** — Lugo, Ourense, Pontevedra, A Coruña.
2. **É unha palabra corrente da paisaxe** — compróbase contra a microtoponimia
   da RAG, contando cantas veces aparece como río, terra ou accidente costeiro,
   con límite en 300. Saen «A Veiga» (2.873 topónimos), «Carballo» (1.144),
   «Ribeira» (1.001), «A Lama» (950), «Laxe» (861), «Leiro» (769), «O Corgo»
   (570), «Muíños» (567) e «Barreiros» (425).

Trece de 313. A ficha dinos: «Este reconto vai alto: é tamén o nome da
provincia». Quen o le sabe o que ten diante.

---

## ADR-0060 — O Arquivo da Represión entra porque declara a licenza (2026-07-30)

19.041 fichas da Comisión pola Recuperación da Memoria Histórica da Coruña. O
que decidiu foi o aviso legal, que di literal: «Permítese a reprodución total
ou parcial dos contidos con fins educativos, divulgativos e de investigación,
sempre que se cite de maneira expresa», e prohibe expresamente o comercial. Con
`meta.uso_comercial: false` entra limpo, e **non fai falla pedir permiso a
ninguén** — a diferenza de patrimoniogalego.net, que é crawlable pero non
declara nada.

**Probouse o barato antes de aceptar o caro.** A API REST expón o tipo `persoa`
pero non trae ningún campo de lugar; a súa busca só mira o título («Betanzos»
devolve 4 fichas, que son apelidos); a única taxonomía é `rol`. O concello vive
unicamente no HTML da ficha. Son unhas dez horas a un segundo por ficha, e a
orde é reanudable, garda cada 50 e cachea o índice unha semana para non repetir
191 peticións en cada retoma.

**Non se publica ningún nome**, igual ca en Nomes e Voces. Aquí hai vítimas de
asasinato e tamén os seus represores, con biografías que nomean a terceiros.
Sae o reconto por concello e a ligazón ao arquivo. A diferenza con APOI é
deliberada: alí o informante nomeábase porque é atribución de quen transmitiu
unha cantiga, e isto é outra cousa.

**Os totais NON se suman cos de Nomes e Voces**: o propio proxecto declara que
parte da base da USC. O que engade e ningunha outra fonte ten é a clasificación
por rol —636 represores e 569 guerrilleiros identificados—, e cobre tamén xente
nacida fóra con relación con Galicia, que é por que moitas fichas dan Xixón ou
Asturias e é correcto que non casen.

---

## ADR-0061 — «Fonsagrada, A» é a Fonsagrada (2026-07-30)

O arquivo do Museo do Pobo perdía **113 gravacións**, 65 delas da Fonsagrada
soa. O motivo non era un alias que faltase: os catálogos alfabetizan movendo o
artigo detrás —«Fonsagrada, A», «Neves, As», «Incio, O»— para que ordene pola
inicial do nome.

Iso é unha convención de ficheiro, non un erro da fonte, e vai aparecer noutras
fontes. Así que se arregla na normalización compartida (`alias.normalizar`) e
non cun parche no conector. O arquivo pasou de 112 a 121 concellos e de 1.992 a
2.094 gravacións asignadas.

Do que segue sen casar, un era real —«San Cristovo Cea», ao que a fonte lle
come o «de»— e ten alias con motivo escrito. **Ao poñelo púxenlle o código INE
32021, que é Castrelo do Val.** Unha comprobación contra o índice colleuno
antes de que unha gravación acabase no concello equivocado; adiviñar un código
INE de memoria non é aceptable e agora compróbase sempre.

O resto **non son fallos**: seis gravacións en Montevideo, dúas en Nova York,
unha en Barcelona e dúas nos Ancares de León. É a emigración, e tirar con elas
sería perder o dato máis elocuente do arquivo. Gárdanse en `fora_de_galicia`.

---

## ADR-0062 — O DOG si ten canle estruturada, e estaba noutro sitio (2026-07-30)

Antes dicíase «non se localizou unha canle estruturada do DOG» e levaba dous
días sendo certo por buscar onde non estaba. Descartáronse tres vías, e cada
descarte foi útil:

* **O buscador oficial** carga os resultados por JavaScript. Un POST co token
  CSRF e os once campos do formulario devolve a páxina de resultados **baleira**.
* **O RSS** existe —dezanove canles, unha por rango— pero só trae o día de hoxe.
* **O índice diario** (`Indice142_gl.pdf`) é PDF, e o `robots.txt` da Xunta
  veta `/dog/*.pdf`. Non se toca.

**A porta estaba no sumario por seccións**, ao que liga a propia portada:
`mostrarContenido.do?…&ruta=/AAAA/AAAAMMDD/SeccionesN_gl.html`. É HTML, non
está vetado, e lista todos os documentos do día. Chega ata 2013.

Dúas trampas que convén ter escritas:

1. **Devolve 200 cunha páxina de erro** para as datas que non existen. Fiarse
   do código de estado daría por bo un día baleiro. É a mesma trampa de
   Galiciana, e xa van dúas.
2. A extensión é **`.html`**, non `.htm`. Probar co segundo dá 404 e fai
   pensar que os documentos non son accesibles cando si o son.

Só se collen os `.html`: de cada documento hai tamén PDF e ese está vetado.

E o que interesaba: **os regulamentos das denominacións de orixe publícanse
aquí**, así que a colleita marca por título os que falan de denominacións para
poder pedir despois só eses textos. É a vía para cubrir as denominacións sen depender
de ninguén.

---

## ADR-0063 — Unha porta que comproba que cada dato está onde di estar (2026-07-30)

Escríbese despois de meter un código INE de memoria —32021, que é Castrelo do
Val e non San Cristovo de Cea—. Non o colleu ningunha proba: as que había
comprobaban que o alias TIVESE motivo, non que apuntase ao concello correcto.

**Un dato mal asignado non se ve. Parece un dato.** Esa é a razón de que isto
sexa unha porta e non unha revisión a man.

`scripts/asignacions.py` comproba cinco cousas contra o índice territorial:
que todo código INE existe, que ningún concello está baleiro en todo, que
ningún reconto é desproporcionado sen explicación, que ningún elemento queda
sen nome nin sitio, e que ninguén volveu chamar «nome» ao nome.

Atopou catro cousas na primeira execución, e ningunha se sabía:

1. **Dezasete persoas nun burato.** Wikidata segue dando os códigos anteriores
   ás fusións —15026 Cesuras, 15063 Oza dos Ríos, 36012 Cerdedo, 36014
   Cotobade— e o mapa non os coñece: non aparecían nin no concello vello nin
   no novo. Unha delas estaba nun ficheiro de detalle dun código que nin
   sequera figuraba no resumo. Arránxase cunha táboa `ALIAS_INE`, que vai
   aparte de `ALIAS_CONCELLO` porque alí arránxanse nomes e aquí códigos.

2. **A homonimia levaba semanas nas capas vellas e ninguén a vira.** Ordes ten
   **27.805 mencións na Gazeta** e o termo buscado é «Ordes», que casa con
   «órdenes», nun concello de cinco mil habitantes. O Riós busca «Riós» e casa
   con «ríos». A Guarda casa con «guarda». A capa tiña un aviso xenérico ao pé
   —«pode incluír homónimos»— que non serve de nada: **un aviso que non está
   onde está o número non é un aviso, é unha coartada.** Ver ADR-0064.

3. **Dous terzos dos lumes de satélite non eran de Galicia.** EFFIS cobre
   Europa, e o ficheiro servido levaba **2.022 incendios de Portugal, Asturias
   e León** que se debuxaban fóra do mapa. Ademais perdíanse **42 galegos de
   fronteira**, porque se preguntaba se o CENTROIDE do perímetro estaba DENTRO
   dun concello. Agora pregúntase por intersección e asígnase ao concello onde
   queimou máis superficie. O ficheiro pasa de 1.345 kB a 615 kB.

4. **Un campo duplicado en dúas capas.** `concello_nome` convivía con `ine` en
   1.528 elementos: 43 kB de peso e unha segunda verdade que acaba diverxendo.

Tres cousas que a porta dicía e NON eran erros, e que houbo que corrixir na
porta en vez de no dato:

* **As cidades grandes teñen máis de todo.** Vigo con 27.203 mencións é Vigo.
  A porta usa agora a poboación do censo que xa temos.
* **Un lume non ten nome.** Esixirllo sería inventalo. Pídese nome **ou** sitio.
* **`ines` en plural non é un erro**: un camiño cruza varios concellos.

---

## ADR-0064 — A marca de ambigüidade non acusa, explica (2026-07-30)

O detector naceu en `europeana.py` e ao aplicalo ás capas vellas apareceu unha
tentación: dicir «este número está mal». Non se pode.

**Mondoñedo foi capital de provincia ata 1833** e ten 1.692 mencións no fondo
dixital. **Mondariz vendeu auga por media Europa.** Ningún dos dous é un
homónimo: son sitios pequenos hoxe cun pasado que pesa. Marcalos como erro
sería mentir tanto como calar o de Ordes.

Así que a frase é: «é un número moi alto para o tamaño do concello (564 veces
a mediana). Pode incluír homónimos, ou reflectir un pasado con máis peso do
que di a poboación de hoxe». Di o que se sabe —que chama a atención e canto—
e deixa o xuízo a quen le.

O detector vive en `ambiguidade.py`, non repetido en cada conector, e as
regras de lectura de cada capa viven **con el**: cando a porta lía `n` e o
marcador lía `n_hist`, Marín saía como problema nunha e como normal na outra,
e esa discrepancia non era un dato, era un despiste.

---

## ADR-0065 — A cadea de construción existe porque un arranxo que non sobrevive non é un arranxo (2026-07-30)

A pregunta que o destapou foi se todos eses erros estaban xa corrixidos.
A resposta honesta era «case», e o «case» era isto: as marcas de ambigüidade
estampábanse ben e **desaparecían á primeira reconstrución**, porque
`marcar-ambiguos.py` non estaba en ningunha cadea — corría cando alguén se
lembraba. E a porta de idempotencia, que rexenera os derivados para
comparalos, borrábaas ela mesma e despois a porta de asignacións acusaba do
buraco que a súa compañeira acababa de facer.

O erro de fondo non eran as marcas: **non había cadea**. Doce scripts cunha
orde que vivía nun documento e na miña memoria.

`scripts/construir.py` escríbea: normalizar → derivados → cobertura e cifras
→ **idempotencia** (rexenera, así que vai ANTES do que estampa) →
**marcar-ambiguos** (o último que escribe) → órfos e asignacións (só len).
Sae con 1 se calquera porta falla. `--rapido` salta a normalización cando non
entraron datos novos.

De paso, `normalizar.py` deixou de fabricar o campo duplicado: `co` e
`concello` agora TÍRANSE (con `DESCARTES` dicindo por que) en vez de
renomearse a `concello_nome`. Limpalo só nos ficheiros servidos era outra
mentira de reconstrución: volvían á seguinte pasada.

---

## ADR-0066 — A gastronomía e os encoros entran por un CSV feito a man, con casamento medido (2026-07-30)

Transcribiuse a man o que ningunha API dá: as delimitacións
das denominacións de orixe (36, e 422 filas a nivel parroquia das 9 que se
delimitan así) e os 18 encoros co seu ano e as súas 38 aldeas asolagadas.
os dous últimos ocos de datos.

**A carga casou, non forzou.** Os pregos escriben os nomes como queren:
«A Garda» por A Guarda, «Pexegueiro» por Pesegueiro, «Bamonde» por Baamonde,
«Castrelo» polo plural «Castrelos», «San Facundo» por San Fagundo. Cada
equivalencia está na táboa do script coa súa orixe comentada, e apareceu unha
regra xeral: o prego escribe «Santa Mariña de Barcala» onde o Nomenclátor di
«Barcala (Santa Mariña)», así que se rexistra tamén a forma reconstruída
advocación-diante. O resultado: das 422 filas parroquiais casaron todas menos
tres, e esas tres son zonas urbanas de Ourense que o BOE de 2009 chama
parroquias e o Nomenclátor non recolle — quedan fóra e documentadas, porque
un dato forzado ao sitio equivocado parece un dato (ADR-0063).

**Un fallo de primeira versión que convén lembrar:** a táboa de equivalencias
escribiuse coas claves SEN normalizar («a garda») e aplicábase DESPOIS de
normalizar, que quita o artigo — así que «A Garda» non casaba nunca. O
síntoma era visible na primeira execución; a lección é que unha táboa de
casamento pon as claves na mesma forma na que se consulta.

**As 15 de «toda Galicia» non se reparten.** Dicir que o Queixo Tetilla é dos
313 concellos non é información, é ruído: van nunha lista aparte.

**A discrepancia vai co dato.** Os Peares di 1955 e galiciamaxica di
1947-1952: a ficha amosa as dúas cousas. E a nota dos pregos consérvase:
estar na zona delimitada non fai apto todo o territorio.

**E o nivel parroquia xa está listo.** `gastronomia.json` leva
`por_parroquia` con 365 parroquias casadas por URI: cando a ficha parroquial
exista, Doade dirá «estás en Amandi» sen tocar máis datos.

---

## ADR-0067 — Un código que case acerta é peor que ningún (2026-07-31)

**Contexto.** O Rexistro Vitícola de Galicia trae `PROVINCIA` e `MUNICIPIO`
en cada unha das súas 348.149 parcelas. Concatenados dan cinco díxitos que
teñen a forma exacta dun código INE, e a maioría son un código INE válido.

Non o son. Nunha mostra de 480 parcelas comprobadas contra os límites reais,
**160 caían noutro concello**: declaraba Parada de Sil onde a parcela está
en Padrenda, Amoeiro onde está Allariz.

A primeira lectura tíñao publicado. Os concellos con máis viña de Galicia
saían San Xoán de Río e O Castro de Caldelas, dous concellos de montaña.
Cadraba o bastante como para non chamar a atención.

**Decisión.** Non se corrixe a ollo nin se supón un desprazamento constante,
porque non o hai: 320 das 480 cadraban. Constrúese a equivalencia **medindo**.
Para cada código declarado báixanse trinta parcelas con xeometría, mírase en
que concello caen de verdade e queda o que gaña. O que non gañe co 85 % dos
votos non entra na táboa, e as súas parcelas quédanse sen concello e cóntanse
no manifesto.

Resultado: 179 dos 180 códigos resoltos, 999 parcelas de 348.149 sen asignar,
e os concellos con máis viña pasaron a ser Cambados, Ribadavia, Castrelo de
Miño, Leiro e Salvaterra de Miño. Ou sexa, os que a teñen.

**Por que.** Isto xa pasara co INE 32021 e coas persoas nos códigos previos
ás fusións. A lección repítese porque é a máis cara de aprender: **un dato
mal asignado non se ve. Parece un dato.** Un valor ausente chámache; un valor
verosímil no lugar equivocado quédase aí para sempre.

**Corolario que se aplicou tamén á proba.** A primeira versión de
`novas-capas-test.mjs` comprobaba os cinco concellos con máis viña **polo
código INE**, e eu escribín eses códigos de memoria. Tres estaban mal. A
proba agora comproba **polo nome**, resolto contra os datos servidos. Se hai
unha regra neste proxecto é que os códigos INE non se escriben de cabeza,
nin sequera nas probas.

---

## ADR-0068 — O ALGa non dá un mapa dialectal, e a interface non pode finxir que si (2026-07-31)

**Contexto.** Chegou o permiso do Instituto da Lingua Galega. A expectativa,
escrita neste mesmo repositorio, era poder debuxar as tres Galicias:
escoller «cans / cas / cais» e ver as isoglosas aparecer soas sobre os 167
puntos de enquisa.

Ao ir polos datos apareceu o que non se comprobara antes de prometelo. O que
o ILG ten en liña é o **índice dos volumes publicados**: di que o mapa
«Noitebra» é o 14b do volume IV, páxina 61, e lista as dezaseis formas que
nel figuran, entre elas «noite de cans» e «noite de alpabardas». **Non di
que punto dixo cada unha.** A xeografía quedou impresa en papel.

**Decisión.** Non se debuxa o mapa. Nin coas isoglosas dos mapas
divulgativos, que son imaxes e non xeometrías: calcalas a ollo sería inventar
unha fronteira lingüística e presentala como medida.

O que se publica é o compendio, que non é premio de consolación: **2.697
conceptos e 36.240 formas**. Cento seis maneiras de nomear a vulva. Noventa
de dicir salucar. Vinte e unha de dicir que amence. E, para quen queira o
mapa de verdade, o volume e a páxina exactos onde está.

**A interface ten que dicilo.** Por iso A Fala é un buscador e non unha capa
do mapa, e por iso leva un aviso fixo ao pé que explica que isto é o índice e
non a enquisa. Unha proba automática comproba que ese aviso segue aí: se
alguén o borra por estética, a porta péchase.

**Por que importa.** A tentación non era mentir, era rematar a promesa. Ese
é o tipo de erro que unha plataforma de memoria non se pode permitir, porque
o seu único activo é que o que di se poida comprobar.

---

## ADR-0069 — O mapa dialectal faise co ALPI, e os puntos sitúanse con proba (2026-07-31)

**Contexto.** O ADR-0068 pechou a porta ao mapa dialectal porque o índice do
ALGa non ten a xeografía. Pero o mapa segue sendo contido que ninguén ten, así
que fóiselle buscar outra fonte, e existe.

O **Atlas Lingüístico de la Península Ibérica** enquisou 53 puntos en
territorio galego entre 1934 e 1935, e fíxoos **un só home, Aníbal Otero**. En
1936 acusárono de espionaxe polos signos fonéticos dos seus cadernos, e
condenárono a morte; conmutáronlle a pena e saíu do cárcere en 1941. O CSIC
ten hoxe eses cadernos nunha base de datos consultable, **resposta por
resposta e punto por punto**, en ortografía e en alfabeto fonético.

Licenza, literal do seu aviso legal: «Se permite exclusivamente el uso no
comercial de la información obtenida en este portal (...) siempre que se cite
el portal». O proxecto é non comercial e cita, así que pasa a porta legal.

**Decisión.** Colléitanse as 102 preguntas publicadas (44.407 respostas, das
que 5.844 son galegas) e sérvense 96 conceptos sobre os 53 puntos.

**Como se sitúa cada punto, que é o que importa.** O ALPI di «113 Rois» e nada
máis: nin concello, nin coordenada. Corenta e cinco casan sós contra o noso
rexistro, porque levan o nome dun concello ou dunha parroquia que só existe
unha vez nesa provincia. Os oito restantes resólvense **a man, cada un coa súa
proba**, nunha táboa conxelada no módulo:

- **Covas** son dous en Lugo. Navarro Tomás escríbelle a Otero: «Ya he visto
  que en Covas recogió usted en cambio bastantes términos locales **de
  pesca**». Covas de Viveiro está no mar; a outra está na montaña.
- **Bandeira**: Espinosa manda a lista de Pontevedra e di «con excepción de
  **Chapa-Bandeira** todos son Ayuntamientos». Chapa e A Bandeira están as dúas
  en Silleda.
- **Ferreira do Valadouro**, **San Pedro de Neiro**, **Muros (112bis)** e
  **Santa María de Oleiros**: o propio nome do punto non admite outra lectura.

E dous **non se puideron pechar**: A Lavacolla (a de Santiago ou a de Outes) e
San Clodio (o de Ribas de Sil ou o de Outeiro de Rei). Van marcados como
`certeza: probable`, coa razón escrita, e a interface amosa esa razón. Unha
proba automática comproba que os dous seguen marcados e que a razón segue aí.

`xeolocalizar()` **levanta** se algún punto queda sen situar. Un mapa
dialectal ao que lle falta un punto non parece incompleto: parece que alí non
se dicía nada.

**Como se comproba que non está do revés.** A proba mide a latitude media de
«arco de vella» e de «arco das vellas». Se a asignación dos puntos se rompe, a
separación norte-sur desaparece e a porta péchase. Hoxe: 43,19 fronte a 42,32.

**Na interface.** Acender un concepto apaga o patrimonio e os camiños. Non é
capricho: son catorce mil puntos laranxas contra cincuenta e tres, e dous
mapas á vez non son dous mapas, son ningún.

---

## ADR-0070 — O contraste arránxase co sistema, non cor a cor, e a porta tamén tiña un fallo (2026-07-31)

**Contexto.** A porta de accesibilidade levaba tempo en vermello, con 38
incumprimentos de contraste. Ao mirala en serio apareceron tres cousas
distintas metidas no mesmo número.

**Un: había dez azuis grisáceos soltos polo CSS** e seis non chegaban ao
mínimo. Non se corrixiron un a un: introdúcese unha escala de tres chanzos
(`--texto-2/3/4`), cada un medido contra o peor fondo no que aparece, e
substitúense os literais. Se algún día fai falla un cuarto chanzo, mídese
antes de escribilo.

**Dous: había problemas reais que non se vían.**
- A burbulla do menú era celeste claro con letra branca: **3,15:1**. Baixa ao
  azul profundo, que xa é o que usan as pastillas premidas das capas, e sobe a
  5,49:1.
- A pastilla acesa enchíase coa cor da capa con letra branca. Pero esas cores
  son a lenda do mapa e non se poden escoller polo que lle conveña a un texto
  de once píxeles: o ouro dos museos daba 2,45:1. Agora a cor queda no aro e
  na bóla, e a letra segue sendo tinta.
- A liña do tempo medía catro píxeles de alto, e catro píxeles é tamén o que
  se podía premer. Agora o control mide 24 e é a pista, dentro, a que mide
  catro.
- Oito `backdrop-filter` sen prefixo `-webkit-`: en Safari e en iOS o cristal
  non se debuxaba e quedaban caixas opacas, o contrario do deseño.

**Tres: a porta tiña un fallo, e acusaba de ilexible o que se le ben.**
`fondoDe()` mesturaba as capas con alfa 1, o que quere dicir que non
mesturaba: a primeira capa semitransparente que atopaba quedaba como fondo á
súa saturación enteira. Un tinte do catorce por cento de azul sobre branco
contábase como azul. Agora recóllense as capas ata dar cunha opaca e
compóñense dende abaixo.

**E as tres portas apuntaban ao sitio equivocado.** `a11y`, `rendemento` e
`todas-lentes` ían a `/?l=<lente>` cos nomes da interface vella. Esa URL xa
non selecciona nada: cargaban seis veces a mesma pantalla inicial e nunca
abrían un panel, así que non podían ver o texto pequeno, que é onde estaba
todo o problema. Agora préstase o botón de verdade.

**Resultado.** De 38 a **cero**, e das 38 só 9 eran o que parecían. As outras
apareceron ao facer que a porta mirase onde había que mirar: ao arranxala
subiron a 59 antes de baixar a cero.

**A lección.** Unha porta que dá falsos positivos gástase soa, porque á
terceira vez xa ninguén a mira. E unha porta que mira o sitio equivocado é
peor que non tela, porque dá verde.

---

## ADR-0071 — A ficha parroquial vai dentro da tarxeta do concello (2026-07-31)

**Contexto.** `parroquias-dossier.py` levaba meses xerando 3.785 fichas, unha
por parroquia, con aldeas, patrimonio, toponimia e denominacións de orixe. Non
se vían en ningún sitio. Traballo feito e pagado que non chegaba a ninguén.

**Decisión.** Non se fai unha pantalla nova: vai dentro da tarxeta do
concello, ao final, como unha lista despregable. E vai aí por unha razón que
non é de programación: **aquí ninguén é «de Abegondo» a secas**. É de Santaia,
ou de Cabanas. A parroquia é a unidade coa que a xente di de onde vén, así que
o camiño natural é chegar polo concello e atopala.

Cada parroquia amosa o nome grande e a advocación pequena ao lado, porque a
advocación é o que distingue dúas que se chaman igual. Ao abrir, as aldeas van
seguidas, separadas por puntos, coma unha ringleira de nomes, que é como se
din cando alguén che conta o que hai na súa parroquia.

Cárganse ao abrir a tarxeta e non antes: son 313 ficheiros e quen só mira o
mapa non ten por que pagar ningún.

**A colisión de nomes, que xa vai pola segunda.** A primeira versión chamáballe
`.cifras` á liña de reconto. Esa clase xa existía como a caixa flotante da
despoboación, que vai en `position: absolute`, así que o span saía da fila e
debuxábase enriba da parroquia seguinte. Xa pasara igual con `.conta`.

A folla de estilo é unha soa e plana, e un nome xenérico nun ficheiro de
seiscentas liñas colle o que non é seu. A proba mide agora tres cousas: que
ningunha fila pise a seguinte, que ningún fillo quedase en `position:
absolute`, e que a fila teña alto para as súas dúas liñas. Se volve pasar,
péchase a porta no acto en vez de descubrirse nunha captura.

---

## ADR-0072 — Cada cifra da tarxeta ábrese, e a represión ábrese sen nomes (2026-07-31)

**Contexto.** A tarxeta do concello amosaba oito cifras cunha barra de
percentil: «Persoas con biografía: 4», e aí remataba. Catro persoas que
existiron, cos nomes recollidos e comprobados desde Wikidata, e sen maneira
ningunha de saber quen eran.

**Unha cifra que non se pode abrir é unha cifra que hai que crer.** E este
proxecto non pide que se lle crea nada: todo o que dá ten fonte, e o único
que faltaba era o camiño.

**Decisión.** Cada fila é un botón. Ao premela ábrese o que hai detrás, e
todo o que se pode ligar lígase ao documento: as persoas á súa ficha de
Wikidata, as mencións da Gazeta ao PDF do BOE, as disposicións ao DOG, as
imaxes á súa páxina en Commons coa licenza e o autor. Que unha cifra se poida
seguir ata o papel é o que distingue isto dunha infografía.

**A represión ábrese, e non dá nomes.** Dá cantas persoas naceron aquí,
cantas vivían aquí, e de que tipo foron os feitos: prisión, proceso,
detención. E dá a razón de non dar máis, escrita na propia ficha: nun
concello pequeno unha lista de vítimas sinala familias que aínda viven. Non
é un oco que quedou sen encher; é unha decisión, e as decisións explícanse
alí onde se notan.

**O DOG estaba nun ficheiro de 29 MB.** Non se lle pode mandar iso a un
navegador para amosar doce liñas. `scripts/detalle-concello.py` xunta o que
fai falla nun ficheiro por concello: 14 kB de mediana, menos que unha das
fotos que xa se serven. Tope de sesenta elementos por fila, pero **o reconto
que se amosa é sempre o real** e a interface di cantos quedan fóra.

**Dous campos que puxen de memoria e non existían.** As imaxes de Commons
levan `pax` (a páxina) e `min` (a miniatura), non `url` e `img`: quedaban
filas mudas, sen ligazón nin foto. E a tipoloxía do patrimonio vén baleira en
moitas fichas, así que cando falta dise o lugar e a parroquia, que é o que un
quere saber igual. Ningún dos dous fallaba en voz alta.

**A porta.** `detalle-test.mjs` percorre o mapa ata dar cun concello que teña
as catro filas que quere comprobar, porque unha proba que se queda co
primeiro que atopa acaba comprobando cousas distintas cada vez. E comproba,
sobre todo, que a represión segue sen dar nomes e seguindo a explicar por que.

---

## ADR-0073 — Un mapa temático sen lenda é unha mancha bonita (2026-07-31)

**Contexto.** O mapa da despoboación pintaba media Galicia de terra queimada
e a outra media de azul, e non había en ningures unha soa liña que dixese que
quere dicir cada cor. O mesmo pasaba coas capas de puntos: as pastillas do
panel facían de lenda mentres o panel estaba aberto, e ao pechalo o mapa
quedaba cheo de puntos de cores sen explicación ningunha.

**Decisión.** Unha lenda persistente abaixo á dereita, que aparece só cando
hai algo que explicar e amosa **unha soa capa**: a que máis manda no que se
está a ver. Dúas lendas competindo pola mesma esquina son peor que ningunha.

Leva tres cousas: o título do que se está a medir, a escala ou os símbolos, e
unha nota curta co que non se ve. Esa nota é a parte que importa. Na
despoboación di que **cada concello se compara consigo mesmo e non cos
demais**, que é a decisión que fai que o mapa signifique o que significa e
que ninguén podería adiviñar mirando as cores. No viñedo di que a escala vai
por raíz cadrada e por que. Nos eólicos, que non se contan as torres de
medición.

**As cores da lenda calcúlanse, non se escollen.** As cinco do viñedo saen da
mesma fórmula que pinta o mapa. Se se escribisen a man, o día que alguén
tocase a fórmula a lenda seguiría dicindo o de antes, e unha lenda que mente
é peor que non tela.

---

## ADR-0074 — A parroquia é un lugar, non unha liña dunha lista (2026-07-31)

**Contexto.** O ADR-0071 puxo as 3.785 parroquias na tarxeta do concello. Pero
eran nomes: «Cardama (Santa María), 7 aldeas», e nada máis. Quen le iso quere
ver **onde cae**, e non había maneira.

**Decisión.** Cada parroquia leva agora o seu punto e o seu cadro, sacados da
xeometría real do IGE en `parroquias-dossier.py`. Ao premela, o mapa voa ao
seu cadro e acende o seu linde exacto.

Dúas decisións pequenas que son o que fai que funcione:

- **Non se centra: encáixase con marxe á dereita.** Se se fai un `flyTo` ao
  centro, a tarxeta tapa xusto o que se acaba de acender. O `fitBounds` leva
  460 píxeles de marxe dereita, que é o ancho da tarxeta.
- **Os lindes das outras parroquias debúxanse moi fráxiles**, cunha liña de
  puntos ao 35 %. Fai falla velos para entender que a acesa é unha de once,
  pero se se debuxan fortes o concello convértese nun encaixe e non se
  distingue nada.

Gárdase o punto e o cadro, **non a xeometría**: esa pídese aparte, e só
cando se abre un concello. Son 26 kB de mediana.

---

## ADR-0075 — As cifras da tarxeta agrúpanse polo que son (2026-07-31)

**Contexto.** A tarxeta amosaba oito cifras seguidas, todas do mesmo tamaño e
do mesmo ton: o patrimonio catalogado, as persoas con biografía, as vítimas
da represión e as fotos de Commons, unha detrás doutra como se fosen a mesma
clase de cousa.

**Decisión.** Catro seccións, cada unha co seu título e cunha liña ao pé que
di que se está a contar: *O que aquí se conserva*, *A xente que pasou por
aquí*, *O que quedou escrito*, *Como se viu*. As vítimas da represión van coa
xente, non cos documentos, porque son persoas.

**E a barra do percentil leva agora unha raia no medio.** Estaba ao 37 % e non
dicía nada: sen sinalar onde queda a mediana, un non sabe se ese concello
está ben ou mal, porque non hai contra que comparar. Ademais dise en palabras
cando o concello está entre os que máis ou os que menos teñen, que é a única
lectura que a xente fai de verdade cun percentil.

---

## ADR-0076 — A poboación que se amosa é a de 2025, non a do último censo (2026-07-31)

**Contexto.** A tarxeta dicía «32.062 veciños no censo de 2021». Sabíase a de
2025 e non se amosaba: `poboacion.json` trae a serie do padrón, anual, ata
2025 para os 313 concellos, e levaba meses colleitada.

O erro non foi de datos senón de escolla: a tarxeta tiraba de `censos.json`
porque era o que alimentaba a gráfica, e a gráfica quere a serie longa, que
efectivamente remata en 2021 porque os censos son cada dez anos.

**Decisión.** As dúas series, cada unha para o que serve. A **censal** de 1842
a 2021 debuxa a curva longa, que é a historia do país. O **padrón** dá a cifra
de portada e a dirección dos últimos cinco anos, que é o que a xente pregunta
de verdade: non canta xente había hai catro anos, senón se sobe ou baixa.

**A regra que queda.** Cando hai dúas series do mesmo, a que se amosa é a máis
recente e a que se debuxa é a máis longa. Nunca a mesma para as dúas cousas.

---

## ADR-0077 — As figuras van diante, as listas detrás (2026-07-31)

**Contexto.** A tarxeta tiña dúas gráficas e trinta cifras repartidas en catro
seccións con título. Non funcionaba: departamentos opacos non xeran
interese para lelos. Un rótulo e
unha cifra, oito veces seguidas, é un formulario. Ninguén le un formulario.

**Decisión.** Dáse a volta á orde. Cada cousa é un bloque que empeza por unha
**frase calculada** que xa di o que hai que saber, leva a súa **figura sempre
á vista**, e garda a **lista detrás dun botón**.

A figura é o que convida; a lista é o que comproba. Antes había que ler oito
filas iguais para descubrir cal era interesante.

**Nove figuras novas**, todas de datos que xa estaban colleitados e que non se
debuxaban en ningures:

- a curva censal de 1842 a 2021 co máximo marcado
- **o concello fronte a Galicia**, os dous en índice cen no 1900. É a que máis
  paga: en cifras absolutas non se pode responder «e aquí foi peor?», porque
  un concello de tres mil non se compara cun país de dous millóns
- onde se concentra o patrimonio, por parroquia
- os oficios da xente con biografía
- cantas veces sae no DOG cada ano
- canto ardeu cada ano, dos 4.376 incendios rexistrados
- **como quentou**, coa serie da estación máis próxima desde 1931 e a media
  móbil de dez anos por riba
- que se ve voar aquí, das observacións de campo

SVG a man e sen librería. Non é purismo: unha librería de gráficas trae
catrocentos kilobytes e un aspecto que non é o desta casa, e aquí non fan
falla eixes configurables senón cinco formas coa mesma tipografía ca o resto.

**Tres figuras que se descartaron por non poder debuxalas honestamente.**

- **A tipoloxía do patrimonio**: só o 10 % das fichas a levan. Un gráfico onde
  nove de cada dez porcións din «sen clasificar» non informa. Amósase o
  clasificado dicindo sobre cantos, e engádese o reparto por parroquia, que si
  está en case todas e responde a mesma pregunta por outro lado.
- **As mencións por década**: contábanse dos documentos servidos, e só se
  serven seis do DOG e cinco da Gazeta. Sería un histograma dos seis últimos
  chamándolle historia. O DOG conta agora os anos **na propia colleita**
  (cadra co total nos 251 concellos), e da Gazeta dise o único que se sabe de
  certo: o ano da primeira vez.
- **As clases de fauna**: saían das seis especies máis observadas, e as máis
  observadas son sempre paxaros. O gráfico diría «aves 100 %» en todo o país,
  que é unha propiedade da lista e non do territorio.

**E unha contradición que houbo que resolver.** O encabezado do patrimonio
dicía 169 e a frase 122. Non era un erro de cálculo: son os bens catalogados
fronte aos que teñen coordenada, e a diferenza son os xacementos
arqueolóxicos, que se gardan sen situar para non facilitar o espolio. Danse
os dous números e dise por que. Unha proba comproba que ningún bloque diga
dúas cifras distintas sen explicar a diferenza.

---

## ADR-0078 — Un bloque, unha fonte (2026-07-31)

**Contexto.** Nun concello de Curtis a tarxeta dicía «1 retratos de época e 20
imaxes de hoxe», amosaba a cifra **1** no encabezado, unha barra do 62 % e
unha lista cun só elemento. Prometía vinte e unha cousas e abría unha.

O erro era de deseño e era meu: metera dúas fontes distintas nun bloque
chamado «Como se viu», e o bloque colle a cifra dunha, a barra dunha e a
lista dunha mentres a frase falaba das dúas. E de camiño escribía «1
retratos», que tampouco.

**Decisión.** **Un bloque, unha fonte.** Se dúas cousas teñen recontos
distintos, listas distintas e posicións distintas entre os 313 concellos,
son dous bloques. Xuntalas porque encaixan nun título é un capricho de
redacción que rompe o que a tarxeta promete.

---

## ADR-0079 — As vinte e tres fontes, non oito (2026-07-31)

**Contexto.** `cobertura.json` rexistra **23 fontes por concello** e a
tarxeta amosaba oito. Quedaban fóra os pombais e os petos de ánimas da
Galicia agochada, os Bens de Interese Cultural, as árbores senlleiras, os
museos, as lonxas, os mapas antigos do lugar, a investigación publicada e as
pezas dixitalizadas dos arquivos, que en Santiago son case tres mil.

Estaban colleitadas, comprobadas e servidas. Simplemente non había camiño.

**Decisión.** Todas as que teñan algo que amosar teñen bloque. Non se
escriben unha a unha senón que van nunha táboa, porque son moitas e fan o
mesmo, e só aparece a que ten contido: un concello sen lonxa non ve un
bloque baleiro de lonxas.

As cinco capas de puntos (agochada, BIC, senlleiras, museos, lonxas) veñen
nun geojson de Galicia enteira, non por concello. Repártense **unha soa
vez** ao xerar o detalle, en vez de abrir cinco ficheiros trescentas trece
veces.

---

## ADR-0080 — A marca de ambigüidade vai onde está a cifra (2026-07-31)

**Contexto.** `marcar-ambiguos.py` marca a Gazeta, Europeana, o DOG e a
densidade documental cando o nome do concello casa con palabras comúns:
«Ordes» dentro de «órdenes», «Miño» dentro de «miño». Pero a tarxeta amosaba
**un só aviso ao pé** e falaba sempre da Gazeta.

De xeito que unha cifra inflada en Europeana quedaba sen avisar, e o aviso
que si aparecía estaba a trinta centímetros do número ao que se refería.

**Decisión.** O aviso vai dentro do bloque, xusto debaixo da frase e enriba
da figura. Se a cifra que se está a mirar é dubidosa, dise aí e non ao final
da páxina. Un aviso que non está ao lado do que avisa non avisa.

---

## ADR-0081 — As barras de desprazamento tamén son a interface (2026-07-31)

**Contexto.** A do sistema é gris, ancha e con frechas. Nunha tarxeta de
cristal ao carón dun mapa branco e celeste vese como o que é: unha peza
doutra aplicación pegada enriba desta.

**Decisión.** Cinco píxeles, sen frechas, sen fondo, e do celeste da casa ao
26 %. Dentro da tarxeta queda **invisible ata que o rato entra**: mentres se
le, o que ten que haber é o texto e non o control de desprazamento.

**Escríbese dúas veces a propósito.** `scrollbar-width` e `scrollbar-color`
son o estándar e valen en Firefox; os pseudoelementos `::-webkit-scrollbar`
son o que entenden Chrome e Safari. Non se pode escoller un dos dous, e o
comentario dío para que ninguén borre a metade pensando que sobra.

---

## ADR-0082 — Unha porta que comproba que as figuras din o mesmo que a fonte (2026-07-31)

**Contexto.** Unha gráfica é máis convincente ca unha cifra, e por iso é máis
perigosa: **ninguén comproba unha curva**. Véndose que baixa, dáse por boa.
Nove figuras novas entraron na tarxeta sen máis garantía que a de estaren
xeradas do ficheiro correcto.

**Decisión.** `figuras-auditoria.py` percorre os 313 concellos e comproba cada
figura contra o seu ficheiro: que a serie censal sexa a de `censos.json` ano
por ano, que a do padrón remate no ano máis recente, que **o índice sexa a
división que di ser** coa base que di, que a serie de Galicia sexa a suma real
dos concellos e non un número copiado, que o DOG por ano some o total
declarado, que os incendios cadren cos rexistros, que a serie do clima sexa a
da estación que se nomea e que o patrimonio por parroquia cadre co ficheiro
xeográfico. Máis os imposibles: poboacións negativas, anos fóra de rango,
temperaturas medias que non existen en Galicia.

Resultado da primeira execución: **as 313 pasan**. Non atopou nada, e iso é o
que se quería saber.

---

## ADR-0083 — Os índices non se lle contan a ninguén en linguaxe de índice (2026-07-31)

**Contexto.** A figura que compara o concello con Galicia levaba esta frase:
«Postos os dous a cen en 1900, hoxe Pastoriza está en 36,9 e Galicia en
137,4». Non se entende.

O índice é unha **ferramenta de cálculo**, non unha maneira de
contarlle nada a ninguén. «Está en 36,9» non significa absolutamente nada
para quen non sabe que hai detrás, e quen sabe que hai detrás non precisaba a
frase.

**Decisión.** Dise o que a cifra quere dicir: «De cada cen veciños que
Pastoriza tiña en 1900, en 2021 quedaban 37. Galicia enteira subiu a 137. Aquí
foi peor ca no resto do país.»

E dise **o ano**, porque a comparación faise cos censos e o último é o de 2021,
mentres a cifra de portada da tarxeta é a do padrón de 2025. Sen o ano, a
tarxeta parecería contradicirse soa.

---

## ADR-0084 — O que non se pode premer non se pinta coma un botón (2026-07-31)

**Contexto.** No panel de A Nosa Xente había dúas filas:

    833      San Froilán, o máis antigo con data · naceu en Lugo
    14.388   biografías con lugar e data · Wikidata · CC0

Dous problemas nun. **833 é un ano e 14.388 é un reconto**, e estaban pintados
co mesmo tamaño, a mesma cor e a mesma tipografía, así que se lían como se
fosen a mesma clase de cifra. E os dous usaban a clase `.fila`, que leva fondo
ao pasar o rato e se despraza ao premela: parecían botóns e non facían nada.

**Decisión.** Un dato solto que non se pode premer é texto, e escríbese como
texto: «Son 14.388 biografías que saben onde naceu a persoa. A máis antiga con
data é a de San Froilán, nado en Lugo no ano 833.» A cifra vai destacada
dentro da frase, e o ano queda onde os anos se entenden, que é nunha oración.

**A regra.** `.fila` é para o que se preme. Se algo non responde ao clic, non
pode levar o aspecto do que si responde.

---

## ADR-0085 — Retírase /classico (2026-07-31)

**Contexto.** A interface anterior seguía publicada en `/classico` mentres se
construía o atlas. O atlas leva xa o mapa dialectal, as figuras, a ficha
parroquial, o detalle de cada cifra e a lenda, e `/classico` non ten nada
que a nova non teña mellor.

Manter dúas interfaces non sae de balde:

- **5.187 liñas** que hai que manter vivas: unha páxina, sete compoñentes e
  cinco librarías que non usa ninguén máis. A interface viva son 2.822.
- **Vinte e cinco probas** apuntadas a URL que xa non significan nada
  (`?l=`, `?lon=`, `?lugar=`, `?e=`). Once rebentan e catro dan **verde sen
  probar nada**: navegan a `/?l=xente`, cargan a pantalla inicial do atlas,
  non atopan erros de consola e din «incidencias: ningunha».
- E o peor: a atención repartida. Ningunha das dúas recibe o traballo enteiro.

**Decisión.** Retírase. Vanse a páxina, os sete compoñentes exclusivos
(`Bestiario`, `Buscador`, `Comparador`, `LinhaTemporal`, `Mapoteca`,
`PanelContextual`, `RailLentes`), as cinco librarías que só el usa
(`capas`, `catalogo`, `estado-url`, `i18n`, `mapa-capas`) e as probas que o
acompañaban.

**Unha porta que dá verde sen mirar é peor que non tela**, porque dá
confianza falsa. Esa é a razón de fondo para que non queden.

**O que se perde e non se recupera.** `/classico` tiña tradución a varios
idiomas (`lib/i18n.ts`, 405 liñas) e o atlas non. Non é un descoido: o
atlas está só en galego a propósito, e cando faga falla traducilo farase de
novo e ben, non arrastrando un ficheiro dunha interface morta.

**Reversible.** Todo está no historial de git e subido ao remoto. Se algún
día se quere recuperar algo, está.

---

## ADR-0086 — ALIAS_INE roubáballe as biografías a Crecente (2026-08-01)

**Contexto.** Unha auditoría con dezaseis lentes independentes atopou isto, e é
o achado máis grave de todos.

A táboa de códigos desaparecidos dicía:

    "36012": "36902",   # Cerdedo → Cerdedo-Cotobade
    "36014": "36902",   # Cotobade → Cerdedo-Cotobade

**As dúas liñas estaban mal.** Cerdedo é o 36011 e Cotobade o 36012,
comprobado en Wikidata (Q1631759 e Q661657, propiedade P772). E o **36014 non
é Cotobade: é Crecente**, un concello vivo dos 313, cunha serie censal enteira
e 2.019 veciños en 2021.

O efecto: toda persoa que Wikidata sitúa en Crecente reescribíase a
Cerdedo-Cotobade. **Crecente quedaba con cero biografías** e Cerdedo-Cotobade
con setenta e catro, delas catorce alleas. Tras a corrección, Crecente ten as
súas oito e Cerdedo-Cotobade sesenta.

**O que máis doe.** É exactamente o que o ADR-0067 prohibe («os códigos INE
nunca se supoñen, compróbanse contra a xeometría»), cometido **dentro da
propia táboa que existe para arranxar códigos**. E levaba aí desde que se
escribiu, porque un concello baleiro non chama a atención: parece que non hai
datos, non que llos levasen.

**Decisión, e a comprobación que faltaba.** `alias.py` **levanta ao importarse**
se algún código aliasado segue vivo entre os 313, ou se algún destino non
existe. Un alias di «este código morreu, usa este outro»; se o de partida
segue vivo, o alias non arranxa nada: quítalle os datos a un concello e
dállos a outro.

---

## ADR-0087 — O móbil non era o escritorio encollido: estaba roto (2026-08-01)

**Contexto.** A porta de accesibilidade medía a 390 px e daba verde, así que
parecía que o móbil estaba tolerado. Non o estaba: catro dos dezaoito achados
críticos da auditoría eran de móbil, e ningún era de matiz.

- A barra das seis categorías declaraba `max-width: calc(100vw - 430px)`. Nun
  teléfono de 390 px iso resolve a menos corenta, o navegador acóutao a cero, e
  **os seis botóns quedaban nunha caixa de ancho nulo**. Non había ningún outro
  camiño para chegar a Historia, Cultura, Gastronomía, Lendas nin A Nosa Xente:
  cinco das seis seccións do produto eran inalcanzables.
- As pastillas de capas (451 px de contido, ancoradas á dereita, sen envolver)
  **saían pola esquerda da pantalla** e non se podían traer. Nin satélite nin
  despoboación.
- A liña do tempo quedaba **soterrada baixo o panel**, visible por
  transparencia e sen poder tocala.

A porta non o vía porque mide contraste, nomes accesibles e tamaño de
obxectivo, e todo iso estaba ben. **Ningunha porta comprobaba que os controis
estivesen dentro da pantalla.**

**Decisión.** Por baixo de 860 px o deseño é outro, non o mesmo máis pequeno:

- o topo pasa a dúas filas, coas categorías a todo o ancho e rolables;
- as capas baixan ao pé, a todo o ancho e rolables;
- **a tarxeta convértese nunha folla que sobe do fondo**, con asa, ocupando ata
  o 72 % do alto e deixando o mapa á vista por riba, que é como se le nunha man;
- a liña do tempo sobe por riba da folla;
- e o que estorba (o contador, a caixa de cifras, a lenda) apártase cando a
  folla está aberta.

**O atallo de teclado desaparece.** Anunciar «Ctrl K» nun teléfono é ocupar
sitio para dicir algo que non se pode facer.

---

## ADR-0088 — As portas comprobaban capas distintas das que fallaban (2026-08-01)

**Contexto.** Tras a auditoría, o patrón dos 142 achados é un só: **case todos
son unha comprobación que existe pero non chega ata onde fai falla.**

- A porta de datos comproba as fontes, e as frases escapábanselle.
- A porta de frases comproba `lib/frases.js`, e as frases que seguían inline en
  `Atlas.tsx` escapábanselle: aí estaban os «1 gravacións recollidas» de 32
  concellos e os «1 pombais».
- A porta de asignacións comproba `ALIAS_CONCELLO`, e `ALIAS_INE`
  escapábaselle: aí estaba Crecente.
- A porta de accesibilidade mide contraste e nomes, e que un control estea
  fóra da pantalla escapábaselle: aí estaba o móbil enteiro.

**A regra que queda.** Cada vez que unha porta atopa un fallo, a pregunta que
segue non é «xa está?» senón **«que capa veciña non mira ninguén?»**. Un fallo
atopado é sempre a punta dunha clase enteira.

---

## ADR-0089 — Os censos ían corridos, e ninguén o vía porque cadraba (2026-08-01)

**Contexto.** Dous fallos no analizador do INE, un dentro do outro.

**Un.** A expresión que buscaba os anos corría sobre o documento enteiro, e
casaba tamén con valores das filas de datos: un concello con 1.969 fogares
metía «1969» na lista de anos. **Abegondo publicaba vinte e nove anos, dez
deles inventados así.** Non se notaba porque `atlas-datos.py` filtra despois
contra a lista canónica de censos, pero `censos.json` levaba a mentira dentro
e calquera que o lese directamente collíaa.

**Dous.** Cando un concello tivo unha alteración municipal, o INE repite ese
ano nunha segunda columna: unha co territorio de antes e outra co de despois.
Santiago ten vinte e unha columnas, con 1930 e 1970 dúas veces. O analizador
quitaba os repetidos **antes** de emparellar e despois collía os dezanove
primeiros valores dunha fila de vinte e un. Desde o primeiro duplicado a serie
enteira ía corrida un censo e perdíanse os dous últimos.

**Santiago publicaba 90.188 habitantes en 2021 cando o real son 97.798**, e
1981 con 65.270 cando o padrón dicía 82.404 **na mesma tarxeta**. A
contradición estaba á vista e ninguén a mirara.

**Decisión.** Os anos sácanse **só do encabezado**, que é o que hai antes da
primeira fila de datos. Emparéllanse por posición cos valores. E só despois se
quitan os repetidos, quedando co último, que é o do territorio vixente, que é
o que se quere comparar coa poboación de hoxe.

**E unha ferramenta que faltaba.** `censos-reanalizar.py` volve ler as 313
páxinas do bronce sen baixar nada. Para iso existe o bronce: cando se arranxa
un analizador non hai por que volver molestar ao INE nin agardar as pausas
entre peticións.

---

## ADR-0090 — A xeometría manda sobre o código, tamén no patrimonio (2026-08-01)

**Contexto.** A auditoría dicía «839 elementos no concello equivocado». Ao
perseguilo apareceu a causa, e non era nosa.

Unha vivenda da rúa Churruca ten na súa propia ficha do catálogo: parroquia
**Camariñas (San Xurxo)**, coordenada **en Camariñas**, e código INE **15017**,
que é **Cambre**. Camariñas é o 15016. É un desprazamento de un no catálogo de
patrimonio da Xunta, e copiabámolo fielmente a noventa e un quilómetros de
distancia.

**Decisión.** Aplícase a mesma regra do ADR-0067: cando hai coordenada, a
xeometría manda. `asignar-por-xeometria.py` corrixe o `ine` dos elementos que
caen a máis de trescentos metros do concello que declaran. Corrixíronse
**268**, e cada un garda `ine_orixe` co que dicía a fonte, para poder auditalo
e para poder avisar a quen publica o catálogo.

**Os trescentos metros non son arbitrarios.** A primeira versión da porta
acusaba **7.872 elementos**, e a maioría eran correctos: unha ponte entre
Cabanas e Pontedeume está na raia dos dous por definición, un mareógrafo da
Coruña está no mar porque é o seu sitio, e un muíño no río Mero está no río,
que é o que separa Abegondo de Oza-Cesuras. Unha porta que sinala oito mil
cousas das que sete mil son correctas non a mira ninguén á terceira vez.

**E o erro de criterio que estivo a piques de estragar dato bo.** A porta
marcaba **1.022 puntos como «fóra de Galicia»**. Fun velos: «O Petón de Nois»,
«O Preverso de Fóra», «A Ventoeira». Son penedos, baixos e marcas de pesca.
**O mar non está fóra de Galicia cando o que se rexistra son nomes de lugar**,
e a microtoponimia mariña é parte do que se colleitou. Retiráronse as 1.022
marcas. Quedan sete a máis de vinte e cinco quilómetros da súa costa,
atribuídos a Santiago de Compostela, que non ten costa: eses si son erros da
fonte, e quedan marcados no dato con `lonxe_do_concello`.

A porta distingue agora tres cousas que non son a mesma: o linde, o mar e o
erro. E pasa co que xa está marcado, para fallar só co que apareza novo.

---

## ADR-0091 — A portada non pode depender dun servidor alleo (2026-08-01)

**Contexto.** A portada retirábase co evento `idle` de MapLibre, que só chega
cando acabou de pedir teselas. E as teselas veñen de tres servidores alleos: o
modelo de elevación de Amazon, o satélite de ArcGIS e o PNOA do IGN.

Se calquera dos tres non responde, `idle` non chega nunca. A portada quedaba
opaca e captando os clics: **a páxina enteira inutilizable por un servidor de
fóra**, e sen maneira de saír.

**Decisión.** Agárdase por `idle`, pero con reloxo. Aos oito segundos ábrese
igual. O mapa xa está debuxado co que teña, e é mellor un mapa incompleto que
unha pantalla que non se pode tocar.

---

## ADR-0092 — Nada se amosa sen fonte, e agora hai quen o comprobe (2026-08-03)

**Contexto.** A promesa é do primeiro día. Cumpríase na interface vella, que
tiña un catálogo de capas con `fonte` en cada entrada. Ao reescribir o atlas o
catálogo desapareceu, e con el a promesa: **trinta e catro fontes con
atribución obrigatoria e ningunha delas na pantalla**. O único que quedaba era
unha cadea escrita a man dentro do código de MapLibre.

E tres servizos de teselas de terceiros no atlas vivo que non estaban no
rexistro: o PNOA do IGN, o modelo de elevación de Amazon e ArcGIS World
Imagery. Non pasan pola colleita, así que `fonte_utilizable()` non os mira, e
por iso ninguén reparara en que estaban fóra de todo control.

**Decisión.** `scripts/atribucions.py`. `AMOSA` di, para cada cousa que se ve
na pantalla, de que fontes sae. O rexistro di quen son. E o script comproba
que toda fonte citada existe e ten a licenza verificada, que toda capa do mapa
está citada, e que todo ficheiro servido en `datos/atlas/` está citado. Escribe
`fontes.json`, que a interface le para poñer a atribución **na lenda da capa**
e a folla enteira detrás do botón «Fontes».

Vai na cadea e sae con código 1: se mañá se engade unha capa e ninguén di de
onde vén, a construción non remata.

**A atribución vai na lenda, non nunha páxina legal ao pé.** Unha fonte lida a
tres pantallas de distancia da cousa que sostén non é unha fonte, é un adorno.

**E o que a porta atopou o primeiro día que correu.** Tres fontes citadas coa
licenza sen verificar: Galiciana, a Prensa Histórica e OpenAlex. As dúas
primeiras non se colleitan directamente (os retratos chegan por Europeana, que
colle de Hispana, e son eses dous os que poñen a licenza: CC0 nos metadatos);
son quen garda o orixinal, e iso dise no texto de cada peza. OpenAlex non está
na interface. Corrixiuse o mapa, non a comprobación.

---

## ADR-0093 — Fóra ArcGIS: unha licenza que non se pode ler non se pode aceptar (2026-08-03)

**Contexto.** O satélite de fondo era ArcGIS World Imagery. Cobre o que o PNOA
non cobre, que é o mar e a raia con Portugal.

Ao rexistralo houbo que ler os seus termos, e non se poden ler: a páxina de
Esri non serve texto a quen non execute o seu JavaScript, e o servizo devolve
`copyrightText` pero nin `licenseInfo` nin `useLimitation`. A regra do proxecto
é que unha fonte sen licenza comprobada non se usa. Aplicábase ao dato e non se
estaba a aplicar ás teselas só porque as teselas non pasan pola colleita.

**Decisión.** Retírase. En troques vai o **Blue Marble con batimetría de NASA
GIBS**, que ten a política publicada («full and open sharing») e a cadea de
recoñecemento escrita na súa documentación, e non pide credencial. Chega ao
nivel oito, que para o mar sobra: onde hai terra manda o PNOA, a vinte e cinco
centímetros por píxel.

Rexístranse as tres: `ign-pnoa-teselas`, `nasa-gibs` (que estaba coa licenza
sen verificar) e `aws-terrain-tiles`. Esta última ten licenza distinta segundo
a rexión, e cítase a que toca: en Galicia o dato de debaixo é o EU-DEM de
Copernicus.

---

## ADR-0094 — As cifras da interface calcúlanse; ningunha se escribe (2026-08-03)

**Contexto.** O contador dicía **14.388 biografías**. `cifras.json` dicía
**14.316**. E no mapa había **5.526**, porque só se debuxan as persoas cuxo
oficio casa cunha das cinco familias. Tres números para a mesma cousa, e o que
se lle amosaba á persoa non era ningún dos calculados: estaba escrito a man en
TypeScript.

O mesmo no patrimonio: a pastilla dicía **64.397**, o texto ao lado dicía «unha
mostra representativa de **80.010** elementos» e no mapa había **14.272**. E a
frase contradicíase soa, porque se a arqueoloxía se garda sen coordenada non
pode estar na mostra.

**Decisión.** `atlas-datos.py` escribe `conta.json` contando o que acaba de
xerar, e a interface leo coma calquera outra peza. `CONTA` desaparece de
`lib/atlas.ts`; queda `VERBA`, que son as palabras, non as cifras.

**E distínguese o que se coñece do que se debuxa,** que non é o mesmo e non se
pode chamar igual. O patrimonio di agora as tres cousas coa súa causa: 80.010
no catálogo, 64.397 con coordenada porque os xacementos gárdanse sen situar, e
14.272 no mapa porque sesenta e catro mil puntos xuntos non se ven.

O panel de A Nosa Xente tamén dicía «espallada dentro del **para que se vexan
todas**» debuxando o 38 %, e «do ano **833** a hoxe» tendo na mesma capa a
Hidacio, nado no 400. Un superlativo escrito a man dura ata a seguinte
colleita.

---

## ADR-0095 — Wikidata di canta precisión ten cada data, e agora escóitase (2026-08-03)

**Contexto.** A tarxeta imprimía literalmente **«xornalista · 1900 a 1897»**.
Dezaseis persoas morrían antes de nacer e corenta e dúas pasaban dos cento
quince anos, todas con anos redondos: 1500, 1600, 1700, 1900, 2000.

Wikidata garda a precisión de cada data: 11 é o día, 9 o ano, 8 a década, 7 o
século. Por debaixo de 9 o valor almacénase igual como `+1900-00-00`, e cortalo
por catro caracteres dá un ano redondo con pinta de exacto. Non o é: é «o
século XIX» escrito noutro formato. `_valor_tempo()` devolvía o tempo e tiraba
a precisión.

**Decisión.** A precisión viaxa coa data. Por debaixo do ano non se serve ano:
**o que non se sabe non se di**, que é a regra de sempre aplicada a un sitio
onde non se estaba aplicando. E se as dúas datas dunha persoa non poden ser
certas á vez, non se serve ningunha: escoller unha sería decidir cal está mal,
e iso non se sabe.

Recolleitouse. Das 7.236 fichas servidas quedan **cero datas imposibles**, e
400 persoas pasan a non ter ano de nacemento, que é o que de verdade se sabe
delas.

---

## ADR-0096 — O mapa tamén se le cun dedo (2026-08-03)

**Contexto.** As capas de puntos amosaban o seu nome só con `mousemove`. Nun
teléfono non existe o `mousemove`. Así que os trinta mil datos con nome do
mapa (5.526 persoas, 2.757 topónimos de lenda, 266 sendas, 22.098 puntos de
patrimonio, eólicos, museos, lonxas e tradición oral) eran manchas de cor
mudas para quen non usa rato. Con teclado ou lector de pantalla, o mesmo.

Iso deixaba **catro categorías enteiras sen a súa función principal**.

E había outra porta pechada: o clic no concello comezaba cun `if (cat !==
"terra") return`, e entrar nunha categoría pechaba a ficha e voaba de volta a
Galicia enteira. En **cinco das seis categorías** o obxecto central do produto,
a ficha coas vinte e tres fontes do lugar, non existía.

**Decisión.** Tres cousas.

**Un.** As capas de puntos responden ao clic, e o clic abre unha ficha
ancorada, pechable e anunciada. Non pegada ao punteiro: unha cartela que foxe
do cursor non se le cun dedo.

**Dous.** A categoría di **que capas se acenden**; a escolla di **que lugar se
mira**. Son dúas cousas distintas e non teñen por que apagarse unha á outra.
Prémese o concello en calquera categoría, e cambiar de tema non pecha a ficha.

**Tres.** Unha rexión viva permanente. A aplicación é unha soa pantalla onde
todo cambia sen recargar, e non había un só `aria-live`: escoller un concello,
cambiar de categoría ou premer un punto non producían unha palabra para quen
non ve a pantalla.

---

## ADR-0097 — A escala tipográfica, e un anel de foco só (2026-08-03)

**Contexto.** `atlas.css` declaraba **cento oito tamaños de letra con vinte e
cinco valores distintos**, trece deles entre 8 e 15 px con pasos de medio
píxel. Iso non é unha escala, é axuste peza a peza. E os medios píxeles
redondean distinto segundo a densidade da pantalla, así que o mesmo rótulo non
medía o mesmo en dous portátiles.

O anel de foco herdábase de `globais.css`, que serve o tema escuro: o ouro do
toxo sobre as superficies brancas do atlas dá **2,12:1** cando a WCAG 2.2 esixe
3:1. E había cinco aneis distintos, máis dous controis sen ningún.

**Decisión.** Nove chanzos en variables, ningún con medio píxel, e o chan sobe
a dez: o oitenta e un por cento do texto da ficha ía a 12,5 px ou menos, e
había rótulos de oito. A disciplina xa existía no proxecto (a ADR-0070 fixérao
cos dez azuis grisáceos); só non se aplicara aos tamaños.

E un anel de foco só, do azul profundo da paleta, que sobre branco dá 7,4:1.

**Tres cousas máis que se atoparon polo camiño e son do mesmo tipo:** os paneis
pechados só levaban `opacity: 0`, que non saca nada do percorrido do tabulador,
así que o foco desaparecía durante tres paradas; o `overflow: hidden` que
redondeaba os botóns do zoom recortaba o seu indicador de foco ata deixalo
nunha raia de un píxel; e a lenda do mapa estaba ancorada exactamente ao mesmo
curruncho ca o panel da categoría, que é catro veces máis ancho e vai por riba,
así que en tres categorías quedaba tapada ao cen por cento.

---

## ADR-0098 — Só se verte a capa que cambiou (2026-08-03)

**Contexto.** O efecto percorría as nove capas en cada cambio, e `verterCapa`
non distinguía entre unha capa que acaba de acender e unha que xa estaba
acesa: sempre reiniciaba a animación desde cero. Acender os oitenta e sete
museos volvía baleirar e reencher os catorce mil douscentos setenta e dous
puntos de patrimonio que había ao lado. **Corenta e seis mil feicións
reserializadas para nada**, o mapa a 32 fps e un cuarto de segundo conxelado.

**Decisión.** Gárdase o estado anterior e só se verte o que cambiou. E cada
capa garda o identificador da súa animación para poder cancelala: acender e
apagar dúas veces deixaba dúas animacións vivas escribindo por riba unha da
outra na mesma fonte.

**E a porta de rendemento medía mal.** Agardaba a que existise o lenzo de
MapLibre, que aparece **antes** de que se pidan os concellos, as etiquetas e os
camiños: daba 105 kB e seis peticións cando o real son 406 kB e nove.
Optimizar contra a cifra equivocada leva a decisións erradas, e aquí a cifra
equivocada era a metade da verdadeira. Agora agarda a unha marca que pon o
propio atlas cando remata de arrancar.

Os catro iconos de categoría servíanse a 240 px para verse a 17: pasan a 96 px
e a ruta crítica baixa de 88 kB a 26. E `public/datos/` deixa de servirse con
`max-age=0`: unha hora de caché e un día de revalidación en segundo plano, que
para uns ficheiros que só cambian cando corre `construir.py` é conservador.

---

## ADR-0099 — Todo o que escribe unha frase ten que estar onde a porta a vexa (2026-08-03)

**Contexto.** A porta de frases naceu contra «1 hectáreas queimadas» e
comprobaba as seis funcións de `lib/frases.js`. Pero a tarxeta escribía moitas
máis frases dentro de `Atlas.tsx`: a táboa `OUTRAS` levaba doce funcións de
redacción propias e o bloque de gravacións orais escribía a súa a man, con
«gravación(s) recollida(s)», que é a forma de non decidir o plural.

A porta daba verde sobre 1.859 frases mentres había outras cinco mil que non
miraba ninguén.

E aínda dentro de `frases.js` había un fallo que a porta non vía: o sufixo do
participio decidíase comparando co número cru (`ha === 1`), mentres a palabra
que o precede sae de `cantidade()`, que devolve singular en dous casos máis.
Trece concellos publicaban **«ningunha hectárea queimadas»** e a porta remataba
en verde, porque ningunha das súas nove regras miraba a concordancia.

**Decisión.** `OUTRAS` e a frase das gravacións van a `lib/frases.js`, e a
porta xéraas para os 313 concellos. Pasa de 1.859 frases a **7.258**.

`contia()`, unha irmá de `cantidade()`, devolve tamén o número gramatical, e engádese unha regra
de concordancia ás nove que había. A regra estrutural é a que importa: **unha
función que escribe unha frase non pode vivir dentro dun compoñente**, porque
alí non a xera ninguén máis ca o navegador.

---

## ADR-0100 — O baleiro volve dicirse (2026-08-03)

**Contexto.** `cobertura.py` grava, para cada un dos 313 concellos e cada unha
das 23 fontes, se hai algo, se se buscou e non hai nada, ou se aínda non se
mirou. Son **2.292 afirmacións de ausencia**, calculadas e servidas.

Non se amosaban. A sección que as pintaba vivía na interface vella, e na
tarxeta do atlas todos os bloques son condicionais á existencia de dato: unha
fonte baleira desaparecía e unha fonte sen colleitar desaparecía igual. Non é o
mesmo nin de lonxe: «buscamos gravacións orais aquí e non hai ningunha» é unha
afirmación, e «aínda non miramos» é un oco.

**Decisión.** Volve á ficha, ao final, pechada. É o que se le cando xa se leu
todo o demais e queda a pregunta de sempre: e disto non hai nada, ou é que non
o buscastes?

**E o buscador aprende as aldeas.** A portada promete «sinala calquera lugar de
Galicia» e o índice coñecía 4.098: os concellos e as parroquias. As 36.190
entidades de poboación estaban colleitadas e sen usar, así que **a metade dos
nomes cos que a xente di de onde é non se atopaban**. Van á parte porque son
dous megas, e pídense cando se escriben tres letras.

---

## ADR-0101 — Contar en vez de fiarse dunha clave (2026-08-03)

**Contexto.** `cifras.py` lía `patrimonio["publicables"]` para publicar a
cifra de portada. `patrimonio.ingerir` deixara de escribir esa clave: hoxe
escribe `publicables_con_coordenada` no manifesto do bronce e o documento
servido só conserva `publicables` porque é o que quedou da última vez que si
se escribía. **O ficheiro do disco témolo bo por sorte, non por
construción**, e reinxerir patrimonio rompería a cadea cun KeyError.

**Decisión.** Cóntanse os fragmentos servidos. Dá o mesmo número (64.397) e
non depende de que ninguén se lembre de manter unha clave.

**Do mesmo tipo, dous máis.** `adelgazar.partir_gazeta()` reconstruía o resumo
de cero e levábase por diante o `ambiguo` que `marcar-ambiguos.py` acababa de
estampar; a nota que promete que hai marcas vive un nivel máis arriba e
sobrevivía, así que o ficheiro dicía «algúns recontos van marcados» ao pé de
cero marcas. Agora arrastra o que non xera.

E `lume-effis-resumo.json` declaraba 3.158 áreas e 445.365 hectáreas mentres o
seu propio reparto por concello sumaba 1.094 e a capa que se debuxa ten 1.136
e 324.957. Tres cifras para a mesma cousa, e a que se lle amosaba á persoa era
a máis alta. O código actual xa non pode producir iso (o resumo e a capa saen
do mesmo bucle); o ficheiro era anterior á corrección e ninguén o volvera
xerar. `lume-effis-recontar.py` reconstrúeo da propia capa, e a porta de
asignacións esixe agora que un resumo e a súa capa conten o mesmo, e que un
ficheiro coa nota de ambigüidade teña polo menos unha marca.

---

## ADR-0102 — A norma do idioma tamén ten porta (2026-08-03)

**Contexto.** Neste proxecto non se usan raias, nin a longa nin a media.
Non é unha manía tipográfica: a raia longa convida a meter incisos, e un
inciso nun texto que explica un dato adoita ser a maneira de non decidir
como se di. Cando se quita a raia, a frase ou se parte en dúas ou se escribe
ben.

A norma levábase a man, e a man non chega. A auditoría atopou raias en
**corenta e tres liñas de texto de cara ao usuario**, no **título da páxina**
e, o máis elocuente, **no propio comentario que enunciaba a regra**. Máis
«gravación(s) recollida(s)» en cincuenta e dúas parroquias, que é a forma de
non decidir o plural.

**Decisión.** `apps/web/scripts/idioma.mjs`, na cadea coma as demais.
Revisa 4.248 cadeas: as literais de `lib/`, `components/` e `app/`, e as que
se **calculan**, que non están escritas en ningún ficheiro e por iso hai que
xeralas para poder lelas.

Persegue catro cousas: a raia longa, a raia media, o plural de parénteses e
a comiña recta no medio dunha palabra.

**O que non revisa, e por que.** O dato colleitado. Un título do DOG de 1994
que leva unha raia é o título que ten, e reescribilo sería falsificar unha
fonte. A norma é sobre o que escribimos nós.

**A cadea de atribución de Tilezen é o caso límite,** e resólvese sen ceder
en ningunha das dúas cousas: consérvanse todas as palabras que a licenza
esixe e cámbiase só o separador, que no orixinal é unha raia e aquí é o
punto medio que xa usa o resto do proxecto.

---

## ADR-0103 — Paxinar polo que devolve o servizo, sempre (2026-08-03)

**Contexto.** O erro que custou 174.000 parcelas de viñedo estaba corrixido
nun conector e seguía vivo noutros catro: `entidades.py`, `lume.py`,
`patrimonio.py` e `place_registry.py` avanzaban o desprazamento sumando **o
tamaño que pediran**, non o que o servizo devolvera.

Os ArcGIS do IDEG teñen `maxRecordCount` propio. Se lle pides dous mil e o
servizo che dá mil, sumar dous mil salta mil rexistros. E o bucle remata
igual, porque a condición de saída (`len(lote) < tamaño`) tamén dá por
rematado o que só estaba topado.

**O peor deste erro non é que perda dato: é que non dá erro.** Devolve menos
cousas coa mesma cara de estar completo, e ninguén o nota ata que alguén
conta a man.

**Decisión.** `offset += len(lote)` nos catro. E o comentario queda ao carón
dicindo canto custou, porque isto xa se corrixiu unha vez nun sitio e
volveuse escribir mal en catro.

**Non se recolleitou aínda.** As catro fontes hai que volver traelas para
saber se algunha estaba a perder dato, e ata que se faga non se pode afirmar
que os recontos publicados destas catro sexan completos.

---

## ADR-0104 — As cores móvense o mínimo, e mídense (2026-08-03)

**Contexto.** As paletas do atlas son cualitativas e escolléronse polo que
evocan: o ouro das mouras, o ferruxe dos demos, o verde das mámoas. Iso está
ben ata que dúas evocacións caen na mesma familia térrea.

Medindo os 102 pares que poden estar acesos á vez, en visión normal e nas
dúas dicromacías comúns, **54 non se distinguían**. Os demos e os infernos
estaban a ΔE 1,8 baixo deuteranopía: **para unha de cada doce persoas o mapa
das lendas tiña sete categorías e non oito**, e as oito acenden por defecto.

**Decisión.** `apps/web/scripts/cores.mjs`, na cadea. Mide CIEDE2000 (non a
distancia euclidiana en RGB, que menté aquí) sobre a simulación de Viénot.

E as cores non se escolleron de novo. Buscouse **o desprazamento mínimo**
que fai que todo par pase o limiar: das trinta cores das catro paletas,
dezasete quedan exactamente como estaban e a maioría das que se moveron
cambiaron menos de cinco unidades. As tres que se moveron moito eran
precisamente as que colidían.

**Os limiares non son os de manual, e dise por que.** 15 e 11 son o consello
habitual; aquí son 12 e 9. Con oito e nove categorías sobre un lenzo claro,
15 e 11 non se poden cumprir sen tirar a paleta enteira e poñer primarias
saturadas, que é peor produto e peor identidade. 12 e 9 é a fronteira entre
«custa distinguilas» e «son a mesma cor».

**E onde a cor non chega, a cor non é a resposta.** Oito categorías nunca se
van poder ler só pola cor sen un cono. O que resolve iso é poder premer o
punto e que diga o que é, que se pode desde a ADR-0096.

---

## ADR-0105 — Un reconto que suma tres buscas non é un reconto (2026-08-03)

**Contexto.** «Retratos de época» buscaba en Europeana polo nome actual do
concello e polos históricos, e **sumaba os totais das tres buscas**. Unha
foto titulada «Orense» responde a dúas delas, así que se contaba dúas veces.

As **pezas** si se deduplicaban pola súa ligazón desde sempre. O que non se
deduplicaba era o número que se publica, así que a cifra grande e a lista de
abaixo dicían cousas distintas.

**Decisión.** Unha busca soa cos nomes en alternativa (`title:"Ourense" OR
title:"Orense"`), que Europeana entende, e o total vén xa sen repetir.

**E mentres non se recolleitou, dixo «ata».** A clave non estaba neste
contorno cando se corrixiu o código, e deixar a cifra vella con cara de
exacta sería peor ca non corrixir nada.

**Recolleitouse o mesmo día, e o desvío era grande.** O reconto total baixa
de 2.174 a **1.816**, un dezaseis por cento. E non estaba repartido: once
concellos concentran todo o erro, e **Santiago publicaba 726 retratos cando
son 425**. Contaba trescentas unha pezas dúas veces, porque «Santiago de
Compostela» e «Santiago» responden ás dúas buscas. Retirouse o «ata».

---

## ADR-0106 — As hectáreas do lume repártense; os lumes non (2026-08-03)

**Contexto.** Un incendio que cruza o linde asignábase enteiro ao concello
onde máis ardera, **coas súas hectáreas enteiras**. O de Cualedro de 2022
ardeu tamén en Monterrei e en Portugal, e Cualedro levaba as 40.227
hectáreas todas. Sumando por concello saía máis superficie queimada da que
ardeu de verdade.

**Decisión.** As dúas cousas non se tratan igual, porque non son iguais.

**O incendio é un feito** e vai enteiro ao concello onde máis ardeu: non se
pode contar medio incendio.

**As hectáreas son unha medida** e repártense pola superficie que de verdade
ardeu en cada un.

---

## ADR-0107 — As portas miraban o primeiro andar (2026-08-03)

**Contexto.** Dúas portas percorrían `apps/web/public/datos` con `iterdir()`
e `glob("*.geojson")`. Dun directorio collían **o nome** e nunca o contido.

`orfos.py` auditaba así 52 ficheiros de 3.714. `asignacions.py` miraba os
corenta primeiros geojson do primeiro nivel: 1.571 feicións de 654.880.

E o que había dentro era exactamente o que a segunda xurara parar. O campo
`concello_nome`, que duplica un nome que xa se deduce do `ine` e que a
ADR correspondente mandara tirar, **seguía vivo nas 3.785 parroquias**
porque ningún ficheiro por concello chegaba nunca á comprobación.

**Decisión.** As dúas baixan. `orfos.py` percorre os 3.649 ficheiros de
dentro; `asignacions.py` mira un de cada seis, que abonda para pillar un
renomeado (que afecta a todos á vez) sen ler medio xiga en cada construción.

**E de paso, un erro de criterio que a primeira versión trouxo.** Acusaba a
`imaxes/36060.json`, que ten corenta e dous bytes e di `{"cat":
"Vilagarcía de Arousa", "pezas": []}`. Iso non é un fallo: **é a afirmación
de que se buscou e non hai nada**, que é das cousas que este proxecto se
comprometeu a dicir. A regra pasa de contar bytes a mirar se o ficheiro se
pode ler e ten a forma que promete.

**E unha variable fugada.** O control de «concellos mudos» de
`asignacions.py` lía o reconto de todas as capas coa regra de `vinedo.json`,
porque a variable co nome do ficheiro non estaba ligada nese bucle e colábase
a do bucle anterior. Levaba tempo comprobando outra cousa da que dicía.

---

## ADR-0108 — O que se calculaba e non se vía (2026-08-03)

Catro cousas estaban no ficheiro servido e non chegaban nunca á pantalla.

**O padrón.** A curva de poboación debuxaba os censos, que rematan en 2021,
e a cifra grande de arriba dicía 2025. Entre as dúas non había nada. O padrón
ano a ano escribíase desde o principio e non o lía ninguén: agora é a cola da
curva, en trazo descontinuo porque non é a mesma medida (o censo cóntase, o
padrón declárase).

**Os eólicos e o viñedo por concello.** Dous números por concello, calculados,
gardados e invisibles.

**A cobertura.** 2.292 afirmacións de ausencia, que xa volveron coa ADR-0100.

**E a microtoponimia,** que é o contrario: **víase e non se explicaba**. A
capa acende soa ao achegarse o zoom, sen que ninguén a pida, e é unha mostra
ao chou do 4,8 %. Sen lenda e sen aviso, medio millón de topónimos parecían
ser vinte e seis mil.

---

## ADR-0109 — Ofrecer unha lista que non existe (2026-08-03)

**Contexto.** O botón «Ver a lista» debuxábase sempre, e en sesenta concellos
o que daba ao premelo era «temos a cifra pero aínda non o detalle desta
fonte». A desculpa aparecía mesmo en bloques que non amosaban ningunha cifra.

**Decisión.** O botón só sae se hai lista. **Un control que só pode
decepcionar é peor ca non ter control.**

E cando a cabeceira e a lista contan cousas distintas, dise cal é cal: en
patrimonio son 1.671 catalogados e 1.477 con ficha propia, e presentábanse
como se fosen o mesmo número mal.

---

## ADR-0110 — Os dous concellos fusionados xa teñen serie (2026-08-03)

**Contexto.** `censos.json` tiña 311 dos 313 concellos. Faltaban Oza-Cesuras
e Cerdedo-Cotobade, e a porta de poboación dábaos por **cero habitantes**.

A causa non era nosa. O INE non publica serie censal para un concello creado
en 2013 ou en 2016, porque en 1842 non existía: a súa páxina devolve 200 e
vén baleira. O analizador facía o correcto ao devolver `None`; o que estaba
mal era o que viña despois, que trataba «non hai serie» como «non hai xente».

**Decisión.** O INE **si** publica a serie dos concellos que se xuntaron.
Probouse: os catro devolven a súa táboa. Colléitanse os catro extintos e a
serie do fusionado é a **suma, ano a ano**, das dúas que o compoñen.

Non se estima nada. Onde un dos dous non ten dato para un ano, o ano queda
sen dato, porque a metade dunha suma non é a suma. E os extintos retíranse
do servido despois de sumalos: non son lugares que existan hoxe.

Oza-Cesuras tiña 10.767 habitantes en 1900 e hoxe ten 4.929. Iso agora
pódese ver.

**A curva remata en 2011 e dise por que.** É onde remataron os concellos que
a compoñen. A cifra grande da tarxeta segue vindo do padrón, que si cobre o
concello fusionado e chega a 2025, e a ficha explica a costura en vez de
deixar unha curva que se corta sen razón aparente.

---

## ADR-0111 — Unha porta documentada que non existía (2026-08-03)

**Contexto.** `ige.py` levaba desde a ADR-0009 un comentario que di **«falla
en alto se falta algún concello: unha serie incompleta é un feito que ten
que ver unha persoa, non un oco silencioso»**.

Debaixo do comentario, o código anotaba a lista no manifesto e seguía.

**Unha porta documentada que non existe é peor ca non ter porta**, porque
quen le o código cre que está protexido e deixa de comprobar a man.

**Decisión.** Agora falla. E de paso, o aviso que o IGE esixe publicar
literalmente en todo produto que use a súa API (que non está certificado nin
aprobado por eles) deixa de vivir só no manifesto do bronce: viaxa coa fonte
ata a folla de fontes, onde se le.

---

## ADR-0112 — A idempotencia cubría catro dos doce (2026-08-03)

**Contexto.** A cadea ten doce pasos que escriben. A porta que comproba que
un derivado non se degrada ao recalcularse miraba catro.

**Decisión.** Os doce. Menos dous, e non é un descoido: `normalizar` e
`asignar-por-xeometria` reescriben o dato **no sitio**, así que correlos dúas
veces é exactamente o que fai a cadea normal e o que teñen que aguantar. Do
que hai que asegurarse neles é doutra cousa, que é que a segunda pasada non
atope nada que arranxar, e diso xa se encargan as súas propias portas.

---

## ADR-0113 — As cores das figuras teñen unha orixe (2026-08-03)

**Contexto.** As cores das gráficas estaban repartidas entre `figuras.tsx` e
once atributos `cor="#..."` escritos no compoñente do atlas. A mesma raia
tiña sete cores segundo quen a debuxase, e **o ferruxe do patrimonio e o
ferruxe do lume eran o mesmo ton significando cousas distintas na mesma
tarxeta**.

**Decisión.** `TINTA`, oito entradas, cada unha co que quere dicir: a serie,
o agora, o cume, o que se garda, o que arde, o que vive, o papel e a xente.
Se fai falla unha novena, engádese alí e non no sitio onde se debuxa.

---

## ADR-0114 — O que non baixa o navegador non vive en `public/` (2026-08-03)

**Contexto.** `apps/web/public/datos` tiña 210 MB. A interface pide **dez
rutas** e son 27 MB. Os outros **183 eran entrada da cadea**: ficheiros que
teñen quen os xere e quen os lea, pero que ningunha páxina abre nunca.

Non sobraba nada. Estaban no sitio equivocado. Todo o que hai en `public/`
vai no paquete que se despregue, así que a toponimia enteira, o DOG enteiro e
o patrimonio en bruto viaxaban a produción para que non os baixase ninguén.

**Decisión.** Móvense os tres grandes, que son 158 dos 183 MB:

    toponimia/   118 MB   538.222 topónimos. O atlas serve unha mostra en
                          `atlas/micro.json` e a ficha parroquial o seu
                          recorte; o bruto non o pide ninguén.
    dog.json      29 MB   O Diario Oficial enteiro. A interface le
                          `dog-resumo.json` e `detalle/{ine}.json`.
    patrimonio/   12 MB   Os 64.397 puntos con coordenada. O mapa debuxa
                          14.272, unha mostra por tipoloxía.

Van a `data/silver/`, ao carón do bronce, que é o seu sitio: son produto
intermedio, non produto publicado.

**E non se tocan cen sitios para conseguilo.** `scripts/rutas.py` define
`Datos`, que se comporta coma o directorio de datos para todo menos para
unha cousa: ao concatenar un nome, decide se ese nome vive no servido ou na
entrada. Os vinte e cinco guións seguen escribindo `WEB / "algo"` como
sempre. O que cambiou non é como se escribe unha ruta: é a que devolve.

**Por que só tres e non os cincuenta.** Porque estes tres son o 86 % do peso
e tocan doce ficheiros en vez de cincuenta e oito. O resto son ficheiros
pequenos cuxa presenza en `public/` custa case nada, e movelos custaría
varias roldas de verificación de quince minutos cada unha. **Cando o
beneficio marxinal cae por debaixo do risco marxinal, párase.**

**Isto non cambia ningún dato.** Os mesmos ficheiros, o mesmo contido e as
mesmas portas. `public/datos` pasa de 210 MB a 57.

---

## ADR-0115 — Un sitio só onde buscar as claves (2026-08-03)

**Contexto.** Toda credencial se le do contorno, e iso está ben e non cambia.
O que faltaba era o outro lado: se non estaba exportada, había que acordarse
de facelo en cada sesión, e a alternativa que a xente acaba usando cando iso
molesta é pegar a clave nun script.

**Decisión.** `segredos.py` engade **un só sitio máis** onde mirar: `.env` na
raíz, que está en `.gitignore` desde antes de existir este ficheiro. Nada
máis. Nin se sube, nin se imprime, nin se garda en ningún manifesto.

E o erro cambia. Antes dicía «falta EUROPEANA_KEY (nunca no repositorio)»,
que é certo e non lle serve a ninguén. Agora di para que fai falla e onde se
pon, porque quen se atopa ese erro adoita ser quen non sabe que Europeana
pide alta.

`fontes.yaml` segue dicindo que fontes precisan clave; isto só sabe onde
buscala.

---

## ADR-0116 — A clave que viña pegada a un URL (2026-08-03)

**Contexto.** Ao poñer a clave de Europeana para recolleitar os retratos,
unha comprobación rutineira de que non quedara escrita en ningures atopouna
**17.661 veces**: 6.744 en `europeana.json`, 1.632 en
`europeana-imaxes.json`, 909 nunha maqueta **versionada no repositorio** e o
resto repartido en 306 fichas por concello.

Ninguén a escribiu alí. Europeana devolve a ligazón de cada peza rematada en

    ?utm_source=api&utm_medium=api&utm_campaign=<a-túa-clave>

e gardábase tal cal. **Así é como se filtran as claves de verdade**: non por
escribilas nun sitio malo, senón por copiar sen mirar dentro un valor que
veu de fóra e que parecía inocente.

**Decisión, en catro pezas.**

**Un.** `europeana.py` limpa os parámetros `utm_` antes de gardar calquera
ligazón. Son medición de tráfico: quitalos non cambia a onde leva o enlace,
e comprobouse que tanto a ficha coma a miniatura seguen respondendo 200.

**Dous.** `scripts/limpar-claves.py` saca o que xa estaba escrito, sen ter
que volver colleitar. Non toca o bronce: se a clave está nunha resposta
orixinal, ese ficheiro é a proba de que se pediu así, e o bronce é inmutable
por decisión.

**Tres.** `orfos.py` falla se aparece un `utm_` en calquera cousa servida.
Non se busca «unha clave», que non se sabe que forma ten. **Búscase o
vehículo**, que é coñecido e que ademais non ten ningunha utilidade no dato.

**Catro.** `segredos.py` (ADR-0115) e o `.env`, para que a clave só teña que
existir nun sitio.

**Que se sabe do alcance.** O repositorio é privado: GitHub devolve 404 a
quen non ten sesión. A clave entrou o 30 de xullo de 2026 nun só commit e
estivo catro días. O dato servido que a levaba nunca se despregou.

**Aínda así hai que rotala.** Unha credencial que estivo escrita en disco e
nun historial de git deixa de ser secreta, e a alternativa a rotala é
confiar en que ninguén a viu. As de Europeana son gratuítas e de autoalta.

**Non se reescribe o historial.** Segue nun commit do 30 de xullo, e
reescribir unha rama xa empurrada é destrutivo para calquera copia que
exista. Rotar a clave resolve o problema de verdade; borrar o rastro só
resolve a aparencia.

---

## ADR-0117 — Marcar non abonda: o que non fala do concello sáese da ficha (2026-08-03)

**Contexto.** Ordes publicaba **27.805 mencións na Gazeta de Madrid**, e o
que había debaixo dese número eran noticias de Bruxelas de 1677 sobre as
tropas do duque de Villahermosa. A Guarda publicaba 10.923, e eran os
rexementos da Guardia Francesa en París.

A causa é simple: o termo de busca de Ordes é **«Ordenes»**, o seu nome
histórico, que é tamén a palabra castelá para as ordes. O de A Guarda é
«Guardia». O de A Veiga, «Vega».

Isto **xa estaba marcado**. `marcar-ambiguos.py` poñía un aviso ao lado da
cifra desde había semanas. **Un aviso non abonda cando o que hai debaixo non
é dubidoso senón directamente doutro sitio.**

**Decisión.** O que non fala do concello non se amosa na ficha do concello.
E a cifra que non se pode defender non se publica cun aviso ao lado: non se
publica.

## Como se decide cales son ambiguos

**A primeira versión decidiuno pola mostra, e estaba mal.** Se ningún dos
tres ou cinco documentos gardados falaba de Galicia, o nome era ambiguo.
Retiraba a cifra de **Tui**, de **Baiona** e de **Fisterra**, que non teñen
nada de ambiguo: o que pasa é que os documentos que gardamos son os **máis
antigos**, e os máis antigos da Gazeta son crónica de corte que nunca nomea
un concello galego.

**A segunda versión mídeo.** `ambiguidade-medida.py` pregúntalle ao BOE, por
cada termo, cantos documentos o conteñen solto e cantos o conteñen precedido
de «de», que é como aparece sempre un topónimo:

    Ordenes     27.807  →    447     2 %      palabra corrente
    Guardia     11.433  →    428     4 %      palabra corrente
    Bollo          102  →      4     4 %      palabra corrente
    Betanzos       329  →    255    78 %      nome de lugar
    Mondoñedo      298  →    251    84 %      nome de lugar
    Cambados       123  →     98    80 %      nome de lugar

**23 dos 122 termos son palabra corrente**, e Tui non está entre eles.

## Por que non se corrixe a cifra en vez de retirala

Probouse. Buscar a frase «de Ordenes» baixa de 27.807 a 447, que xa parece
razoable. Pero **o buscador do BOE ignora os acentos**, así que eses 447
seguen sendo case todos «Ayudante **de órdenes** de S.M. el Rey». A consulta
non pode separalas.

Non se pode contar. Así que non se conta. **A cifra da busca queda gardada
como o que é, un resultado de busca, e a ficha di os documentos que se
puideron comprobar un a un.**

## O resultado

**22 concellos** perden a cifra da Gazeta, e entre eles sumaban **42.379
mencións que non eran súas**. Sesenta e seis documentos alleos saen das
fichas.

**Europeana resólvese doutro xeito, e mellor**: cada peza garda quen a
custodia, así que non fai falla adiviñar. Se quen a garda é unha institución
de fóra de España, «Lugo» é Lugo di Romagna. Só dúas pezas caeron: o dato
xa viña case limpo porque case todo vén de Galiciana.

**O DOG non se toca.** É o boletín oficial de Galicia: unha mención do nome
está en Galicia por construción. O seu problema é outro e xa está dito na
propia tarxeta: en Ferrol o 76 % das mencións son o nome dentro dun
organismo («Área Sanitaria de Ferrol») e non do lugar.

**E as fontes con coordenada tampouco.** Patrimonio, BIC, árbores, museos,
lonxas, gravacións e natureza non se buscaron por nome: viñeron situadas, e
`puntos-no-sitio.py` xa comproba que caen onde din.

---

## ADR-0118 — O voo americano de 1956, e o tempo movendo o mapa (2026-08-03)

**Contexto.** A liña do tempo do atlas era decorativa: movía un número e un
rótulo, e o territorio non cambiaba. Vías o de hoxe, e xa está.

**Decisión.** O voo americano de 1956 e 1957, a serie B do Army Map Service,
que o IGN ten xeorreferenciada e serve como WMS. Comprobouse sobre Santiago
antes de escribir nada: devolve imaxe real.

Vai como capa raster por riba do PNOA de hoxe, e un control esvaece entre as
dúas. **Non hai dous mapas: hai un que muda debaixo do dedo.** Arrástrase e
a mesma parroquia pasa de 2026 a 1956, antes da concentración parcelaria,
antes do eucalipto, antes dos encoros e coas aldeas cheas.

**Dous detalles que parecen menores e non o son.** A capa de 1956 non leva
transición de opacidade, porque arrastrar un control cunha transición de
setecentos milisegundos é nadar en melaza. E o control só existe cando hai
ortofoto, porque é ela a que muda: un control que non fai nada visible non
se ensina.

---

## ADR-0119 — 1.893 aldeas baleiras, e as 7.873 que non se poden contar (2026-08-03)

**Contexto.** Galicia ten máis da metade das aldeas deshabitadas de España.
O dato estaba neste proxecto desde que se colleitaron as entidades de
poboación e ninguén o contara.

**E ao contalo saíu unha trampa.** Das 36.190 entidades do mapa, **7.873 non
teñen ficha no nomenclátor**: son lugares que a cartografía coñece e que o
INE non conta por separado. O servizo devólvelles poboación **cero**.

Contándoos, Galicia tería **9.768 aldeas baleiras**. Sen contalos son
**1.893**, que é o que cadra co que publica o IGE (1.960 a 1 de xaneiro de
2025, cunha data de corte distinta).

**A diferenza son case oito mil afirmacións que non se poden facer.** E é o
tipo de erro que soa ben: «Galicia ten dez mil aldeas baleiras» é un titular
mellor e é falso.

**Decisión.** Só se conta o que ten ficha e, polo tanto, reconto. O conector
pasa a escribir `null` e non cero cando a entidade non está no nomenclátor,
porque **cero non é o mesmo que non saber**.

**E cos nomes.** A ficha non dá un número: dá a lista. Un reconto non se pode
comprobar e non lle di nada a ninguén; unha lista de nomes de aldea si,
porque a xente recoñece os do seu sitio. Unha aldea baleira ten nome, e ese
nome é o que queda dela.

**O que segue sen poderse dicir é en que ano quedou baleira cada unha,** que
é o dato que de verdade importa. Precisa a serie do nomenclátor ano a ano e
o que temos é unha foto de 2024. Queda anotado e non se estima.

---

## ADR-0120 — Dúas pezas da fase 1 páranse na licenza, non no traballo (2026-08-03)

Do que se ía integrar «sen pedirlle nada a ninguén», dúas non se poden.

**Os campos de concentración.** A fonte reutilizable que se identificara era
a lista CC BY-SA de 15Mpedia, e **o sitio non responde**: nin a portada, nin
o `robots.txt`, nin a API. Buscouse alternativa en Wikidata, que é CC0 e xa
ten conector: ten **vinte e cinco campos en toda España e ningún galego**,
e nin San Simón nin Camposancos existen como elemento. Non hai fonte.

**As escolas da emigración.** Aquí si hai dato, e é bo: o mapa do Consello
da Cultura Galega serve un KML con **301 escolas**, cada unha co seu nome e
a súa coordenada. O que non hai é permiso.

O aviso legal do CCG di que a autorización copyleft se aplica **só ás
páxinas explicitamente marcadas**, e para o resto «non se permite
modificación, copia, reutilización, explotación, reprodución, comunicación
pública ou distribución». Comprobouse a páxina do mapa: **non leva marca**.
E a propia autorización copyleft esixe non modificar, que é unha cláusula
ND, e este proxecto ten decidido que ND non entra.

**Decisión.** Non se usa. Queda o borrador de correo en
`docs/CORREOS-PENDENTES.md`, e o dato queda descrito para poder integralo o
día que haxa resposta.

**Isto non é unha derrota.** É a regra funcionando: houbo un KML aberto na
man, con trescentos puntos que son a mellor historia que ten este país para
contar, e non se usou porque non se pode. Unha regra que só se cumpre cando
non custa nada non é unha regra.

---

## ADR-0121 — O monte que é de todos, e as leiras que deixaron de ser mil (2026-08-03)

**Contexto.** Buscando o catálogo de fichas do Plan Básico Autonómico
apareceu a lista de servizos do PBA, e nela dúas capas que ninguén mirara e
que son **os dous ocos máis grandes que a auditoría de contido lle atopaba
ao atlas despois da emigración**.

E o mellor: son do mesmo servizo do que xa se colle o patrimonio, coa
licenza xa verificada. Non había que pedir nada.

## Os montes veciñais en man común

**3.290 montes e 664.572 hectáreas**, preto dun cuarto do territorio.
Indivisibles, inalienables e imprescritibles, dunha comunidade de veciños:
unha figura xurídica única en Europa e a maneira en que se posúe unha cuarta
parte deste país.

A cifra publicada anda nas 665.000 hectáreas. **A suma da capa dá 664.572**,
así que non se está a estimar nada: cadra.

E trae as datas de clasificación e a comunidade titular, que o plan de
fontes daba por feito que esixían unha consulta administrativa ao Xurado
Provincial. **Estaban publicadas.**

## As concentracións parcelarias

**841 zonas con acordo firme sobre 412.329 hectáreas**, desde os anos
cincuenta ata hoxe: 5 nos cincuenta, 172 nos sesenta, 205 nos setenta.

E o número que resume o século: **3.556.881 parcelas convertéronse en
668.787 fincas.** Cinco parcelas por finca, de mediana.

**A dirección non se supón, mídese.** A capa trae dous campos, `PARCS` e
`FINCAS`, e non documenta cal é o antes e cal o despois. En **837 das 837
zonas** que teñen os dous datos, as parcelas superan as fincas, e non hai
unha soa excepción. Con iso pódese afirmar, e dise na propia ficha por que
se pode afirmar.

## Tres cousas que o servizo fai mal e que había que sortear

**Un 200 que devolve HTML.** A capa de concentracións non serve
`f=geojson`: devolve unha páxina de erro con código 200, que é a peor
combinación posible. Reintentase en ArcGIS JSON, que si serve, e conviértese
o polígono.

**Un 500 por pedir o que el mesmo di admitir.** A capa declara
`maxRecordCount: 1000`, e os seus polígonos son tan grandes que dous ocupan
78 kB. Con mil devolve un 500 sen explicación. Cincuenta caben.

**Campos que non son o que din.** `DECRETO` non é un número de decreto: é a
súa data, en milisegundos desde 1970 e **negativa** para todo o anterior,
que aquí é a maioría. E `CONCELLO` vén como texto e `DECRETO` como enteiro
na mesma capa, así que un `.strip()` rompía a colleita despois de baixar
oitocentas zonas.

Ningunha das tres estaba documentada. Quedan no código, que é onde se van
volver atopar.

---

## ADR-0122 — As sete maneiras de mentir cun dato (2026-08-03)

**Contexto.** As portas que había comproban cada unha unha cousa: que os
puntos caen no seu concello, que as figuras din o mesmo que a súa fonte, que
ningunha frase di o que unha frase non pode dicir.

Ningunha pregunta o que de verdade importa, que é: **isto que estamos a
afirmar, sostense?**

**Decisión.** `scripts/veracidade.py`, na cadea. Non ten unha regra xeral
porque non hai unha maneira xeral de mentir. Ten sete, e **este proxecto
cometeu as sete polo menos unha vez**:

**1. Contar unha busca e chamarlle unha cousa.** Ordes publicaba 27.805
mencións e o que había eran documentos coa palabra «órdenes».

**2. Un cero que quere dicir «non se sabe».** 7.873 entidades viñan con
poboación cero por non estaren no nomenclátor: Galicia tiña 9.768 aldeas
baleiras en vez de 1.893.

**3. Un total que non é a suma das súas partes.** O EFFIS declaraba 3.158
áreas, o seu reparto sumaba 1.094 e a capa debuxaba 1.136.

**4. Unha mostra presentada como un todo.** A microtoponimia debuxa 26.000
de 538.222 e non o dicía.

**5. Un campo que significa outra cousa.** `DECRETO` non é un decreto senón
unha data. `PARCS` e `FINCAS` non veñen documentados.

**6. Un dato no concello equivocado.** 839 elementos do patrimonio, porque a
fonte ten os códigos desprazados.

**7. Unha cifra escrita a man.** O contador dicía 14.388 biografías,
`cifras.json` dicía 14.316 e o mapa debuxaba 5.526.

A sétima é a única que se pode comprobar con precisión total, e faise así:
**ningún número de catro cifras ou máis pode aparecer literal no código da
interface se non existe nalgún ficheiro de dato.** Hai que descontar as
cores hexadecimais e os anos, porque `#507898` non é medio millón.

**E á primeira que correu atopou unha.** O fito de 1661 da liña do tempo
seguía dicindo «108.856 mencións recollidas», que é precisamente a cifra que
a auditoría de relevancia acababa de desmontar. Hoxe as que se poden
sostener son **19.942**, e en vinte e dous concellos non se publica ningunha.

**A quinta non se pode automatizar,** e dise. O que si se pode é esixir que
todo campo ao que se lle poña un nome distinto do que trae leve ao lado a
comprobación que xustifica ese nome. `PARCS` chámase «parcelas antes»
porque en 837 de 837 zonas supera a `FINCAS`, e iso está escrito onde se
decide.

---

## ADR-0123 — Preguntarlle á fonte, non ao propio ficheiro (2026-08-04)

**Contexto.** Todas as portas do proxecto comproban o dato **contra si
mesmo**: que o total cadre coa suma, que a figura diga o mesmo que o
ficheiro, que o punto caia no seu concello. Iso detecta a incoherencia.

**Non detecta a mentira.** Un ficheiro pode ser perfectamente coherente e
estar equivocado enteiro, e ningunha das quince portas o notaría.

**Decisión.** `scripts/contraste.py`. Colle unha mostra do que servimos,
**volve preguntarlle ao servidor de onde saíu** e compara. Non corre en cada
construción porque fai peticións reais: corre cando alguén queira saber se o
que hai na pantalla segue sendo certo.

Compara dúas cousas. O **reconto**, que é barato e detecta que unha capa
medrou ou que a nosa quedou vella. E o **rexistro**, que é o que importa:
colle N elementos ao chou, pídeos pola súa clave e compara campo a campo.

Hoxe: **dez capas co mesmo reconto que a fonte** e **24 rexistros
comprobados un a un** contra o IDEG, Wikidata e o INE, todos iguais. Os
censos non se comparan contra o bronce: **báixase a páxina do INE outra vez
e vólvese analizar**, que é onde estiveron os dous peores erros do proxecto.

## Tres cousas que aprendín escribíndoo, e que quedan no código

**Un contraste mal feito acusa en falso.** A primeira versión preguntaba
polos montes **polo nome** e dicía que «MEDA» tiña 139 hectáreas cando a
fonte daba 308. **Hai tres montes chamados MEDA.** O nome non é clave, e a
consulta devolvía outro. Iso obrigou a gardar `IDMONTE` e `ID`, que non se
amosan pero sen os cales **non se pode volver preguntar por un elemento
concreto**: un dato que non se pode contrastar co seu orixe é un dato que
hai que crer.

**Unha diferenza pode ser deliberada, e entón ten que estar escrita.** A
capa de eólicos ten 5.163 rexistros e nós servimos 4.820, porque a capa
conta infraestruturas e aí van torres de medición e subestacións. O
contraste compara agora contra o **mesmo filtro**, e esixe que todo filtro
teña a súa razón declarada. Un desacordo con razón non é un desacordo; o que
non pode haber é un desacordo sen razón.

**Decidir polo aspecto do valor non funciona.** O `ID` das concentracións é
un campo de texto e son todo díxitos, así que a heurística de «se son
números non se entrecomiña» fallaba as oito de oito. Próbanse as dúas
formas.

---

## ADR-0124 — A advertencia estaba escrita dentro dun `if False:` (2026-08-04)

**Contexto.** O contraste atopou que publicabamos **2.837.304 observacións
de natureza** e o GBIF di **2.730.103** para Galicia. Publicabamos **máis**
ca a fonte, que é a dirección imposible.

A causa era coñecida: consultamos concello a concello cun polígono, e unha
observación que cae nun linde responde ás consultas dos dous. A suma dos 313
supera o real nun catro por cento.

**E estaba escrita.** `natureza.py` tiña un texto que di literalmente **«a
suma dos 313 concellos supera en 4 % o total que GBIF dá para Galicia. Cada
reconto é bo para o seu concello; a suma non é un total rexional»**.

Ese texto vivía nun bloque **`if False:`**. Nunca se executou. O ficheiro
escribíao outra función, sen esa nota e cun campo chamado
`total_observacions` que levaba a suma, e `cifras.py` collíao e publicábao
como as observacións de natureza de Galicia.

**Decisión.** Retírase o bloque morto, e o que tiña de bo vén á función que
si corre. E o campo pártese en dous con dous nomes que non se poden
confundir: `suma_concellos`, que é boa para a ficha de cada concello, e
`total_galicia`, que é a resposta que dá o GBIF cando se lle pregunta pola
rexión enteira. Comprobouse que as catro provincias de GADM suman
exactamente esa cifra.

**A lección non é o catro por cento.** É que **unha advertencia escrita ao
lado dun campo que a contradí non protexe de nada**, e que ninguén se decata
de que un `if False:` leva meses aí. O que a atopou non foi ler o código:
foi preguntarlle á fonte.

---

## ADR-0125 — «Turdus merula» en 204 concellos, por un tope de sesenta (2026-08-04)

**Contexto.** A ficha de duascentas catro parroquias dicía que o que máis se
ve alí é **Turdus merula**. É o merlo, e ten nome en galego.

O conector pide os nomes vulgares de cada especie ao GBIF e prefire o
galego. Pedíaos con `limit=60`. **O merlo ten 257 nomes vulgares e o galego,
«Merlo común», está na posición 77.** Non aparecía nunca.

E a resposta do GBIF trae `endOfRecords: false`, é dicir, **o propio
servidor avisaba de que quedaba máis e non se lía**. É exactamente o mesmo
erro do paxinador que custou 174.000 parcelas (ADR-0103), noutro sitio e con
outra cara: fiarse dun tope en vez de mirar se rematou.

**Decisión.** Lese ata que a fonte di que rematou. Resolvéronse 264 especies
e desapareceron os binomios latinos das que si teñen nome de aquí: merlo,
pega, pardal.

## E de paso, o castelán

Ao arranxalo quedou á vista o segundo: onde non hai galego, o conector caía
ao castelán. O resultado era **«Zampullín Común»** e **«Alondra Común»** ao
lado de «merlo» e «lavandeira». Sete nomes en corenta e cinco entradas.

Nunha interface que está enteira en galego, e que ten unha porta
(`idioma.mjs`) para que siga estándoo, **un nome castelán non se le como un
respaldo: lese como un erro noso**.

Retírase o respaldo. Onde non hai galego queda o nome científico. `Ardea
cinerea` non é peor ca «Garza Real»: é máis honesto, porque non finxe ser o
nome de aquí. E onde o GBIF ten o galego, que son as especies que de verdade
se ven, non se nota a diferenza.

---

## ADR-0126 — Retírase «Investigación publicada» (2026-08-04)

**Contexto.** A metade de calidade da auditoría (só datos que sexan
interesantes) mediu, bloque a bloque, se o que se amosa di algo. Case todo
sae ben: os museos, os mapas antigos, os retratos e as gravacións teñen un só
elemento na maioría dos concellos, pero ese elemento é concreto e é certo.
Fene ten unha gravación oral e chámase **«O espírito Santo comeuno o gato»**.
Un bloque que só pode dicir unha cousa segue merecendo o seu sitio se esa
cousa é esa.

**Un bloque non pasou.** «Investigación publicada» servía 493 traballos en
142 concellos, e **o 84 % non nomeaba nin Galicia nin o concello**. A frase
que os acompañaba dicía *«un traballo científico publicado que toma este
concello como campo»*. Padrón levaba **«How many species of Mollusca are
there in Brazil?»**.

**A causa non foi a fonte.** Zenodo é boa e a licenza está verificada. Foi o
método: colléronse 3.278 rexistros de «Galicia» e cruzouse en local o nome do
concello contra o título e o resumo. Iso confunde catro cousas distintas:

- **Un apelido.** «Agudo-Padrón» é un autor brasileiro, e o guión conta como
  fronteira de palabra.
- **Un homónimo de fóra.** «Praia de Cabanas; 37°08′ N, 7°35′30″ W» está no
  Algarve.
- **Un homónimo de aquí.** «Cabanas, Serra de Ancares (Lugo)» non é o
  concello de Cabanas, que está na Coruña.
- **Unha palabra corrente.** «Prototipo de un señalador de esgrima para el
  control de **toques**» non fala de Toques.

**Probouse arranxalo, e non chega.** Restrinxindo ao título (unha afirmación
do autor, non un palleiro) e descontando o paréntese de provincia, quedaban
62 traballos en 22 concellos. Entre eles seguía **«Jesús Dopico e Manuel
Quiroga: a cara e a cruz do violín galego»** no concello de Quiroga. Un
apelido que tamén é un lugar non se distingue cunha regra.

E o que sobrevivía repetía o que xa fai mellor outro bloque: as fichas boas
eran rexistros de especies, e a natureza xa se serve con 2,7 millóns de
observacións do GBIF, coa súa xeometría e sen adiviñar nada.

**Decisión.** Retírase o bloque, o conector, a orde da CLI e o ficheiro
servido. **O bronce consérvase** e a fonte queda no rexistro cun campo
`retirada` que di por que. Non é a fonte a que está mal: é que **buscar un
topónimo en texto libre non é medir nada**, e xa custou isto mesmo na Gazeta
de Madrid (ADR-0122, primeira maneira de mentir).

Para revivilo faría falta un índice bibliográfico con **lugar normalizado**,
non busca de texto.

**O que queda escrito.** Dos dezasete bloques medidos, dous repiten moito o
mesmo texto entre concellos e **os dous están ben**: «Paporrubio» sae en 226
concellos porque o paporrubio vive en 226 concellos, e a represión ten once
títulos distintos porque son **tipos de feito** e non hai máis. Repetirse non
é mentir; afirmar o que non se comprobou si.

---

## ADR-0127 — Patrimonio Galego: o único dato que di como está (2026-08-04)

**Contexto.** Trinta e oito horas de colleita, respectando o `Crawl-delay` de
dez segundos que pide o `robots.txt`. Non hai permiso expreso: as fichas
publícanse coa cita e a ligazón á orixinal, e retíranse se a asociación o pide.
**13.844 fichas.**

Todo o demais desta páxina di **o que existe**. O catálogo oficial rexistra
que hai un hórreo e de que tipoloxía é. Isto é o único que di **como está**:
se se conserva ben, se ten maleza enriba, se se pode chegar, de quen é e para
que se usa, porque detrás de cada ficha hai alguén que foi ata alí e sacou a
foto. Ningunha institución ten iso, porque rexistrar bens non é visitalos.

**Tres decisións, e a razón de cada unha.**

**O concello sae da coordenada.** A ficha trae o nome escrito e hai **353
nomes distintos para 313 concellos**: uns son parroquias, outros son a mesma
palabra escrita doutro xeito. Mándase o punto contra a xeometría e decide ela
(ADR-0067).

**E onde os dous se contradín de verdade, non se publica.** Isto é o novo. En
242 fichas o nome escrito e a coordenada non coinciden, **pero 218 están a
menos de 500 metros da raia**: iso é precisión de linde, non un erro, e
Oímbra e Monterrei intercámbianse fichas nas dúas direccións, que é
exactamente o que fai unha fronteira. As que discrepan por máis dun
quilómetro son outra cousa: a **igrexa de Santa María de Ferreiros** di ser
de Paradela, e éo, e o punto mándaa a 32 km, á Peroxa. Os dous campos veñen
da mesma man e calquera dos dous pode fallar. **Non se sabe cal, así que as
dezaseis retíranse.** A xeometría non gaña por ser xeometría: gaña cando non
hai un segundo testemuño que a contradiga.

**A arqueoloxía cóntase e non se sitúa.** 2.802 fichas. A fonte publica as
coordenadas e nós non, porque as normas do proxecto o prohiben (ADR-0014). Úsase a
mesma lista de palabras que o catálogo oficial, importada de onde vive, para
que a regra estea nun só sitio.

**Resultado:** 13.717 fichas servidas en 312 concellos. Trabada é o único que
non ten ningunha, e non se inventa: non a ten a fonte.

**A descrición é o que fai isto distinto**, así que non se resume nunha
cifra. Sérvese o primeiro anaco, cortado pola última frase enteira que caiba,
e lígase á ficha de quen a escribiu. Ordénase por ter descrición, despois por
ter estado e despois por fotos, **antes** de cortar polo tope: senón o tope
tira xusto do mellor.

---

## ADR-0128 — Catro voces, e unha delas mide (2026-08-04)

**Contexto.** A páxina tiña dúas tipografías, Fraunces e Instrument Sans, e
servían para distinguir un título dun parágrafo. Iso é o que fai calquera
páxina.

**Decisión.** Catro voces, e cada unha di **que clase de cousa** está a
falar.

**A voz da casa: Galicia Futura**, de Costa para a Cidade da Cultura, con
permiso expreso da Cidade da Cultura en agosto de 2026. Son tres tipos modulares: cada un debuxa un
terzo de cada letra e **só superpostos os tres se le**. Pesan catro
kilobytes cada un.

**A voz de lectura e o eixo de certeza: Redaction**, baixo SIL OFL. Substitúe
a Fraunces, e non por gusto: Redaction ten **sete graos de degradación da
mesma letra**, e nun proxecto sobre a perda iso non é un efecto, é un eixo.
Todo o rexistro vai na mesma letra, e **canto máis rota está, menos sabemos
do que di**:

    grao 0    comprobado contra a fonte viva
    grao 35   reconto que houbo que retirar por non poder sosterse
    grao 70   o que xa non está

**A voz de rexistro: IBM Plex Mono.** Non existía e é a que máis traballo
fai. Un `gal:concello:ine:36008` en monoespaciada dentro dunha ficha en
serif di só coa forma «isto é o expediente, aquilo é a persoa». Ata hoxe
todo ía coa mesma letra, e por iso houbo que pregar os códigos ao final
para que non molestasen.

**A voz de interface: Instrument Sans**, que segue igual porque segue ben.

## O que se descartou, e é o que máis di

**Os graos 10 e 100 de Redaction.** O 10 non se distingue do 0 e cargalo
sería peso sen información. **O 100 é o máis expresivo dos sete**, e por iso
mesmo se descarta: rompe a letra ata onde non se pode defender diante da
porta de accesibilidade. Neste proxecto o que non se pode defender non se
publica, e iso vale tamén cando é bonito.

**E Cinzel**, que era o plan de reserva mentres faltaba o permiso.
Chegado o permiso de Galicia Futura, unha tipografía romana do século I
sobra nun sitio que xa ten a súa.

---

## ADR-0129 — Unha tipografía sen maiúsculas necesita unha porta (2026-08-04)

**Contexto.** Galicia Futura ten **66 signos**. Ten as minúsculas da `a` á
`z`, as cifras, `! , - . : ; ? @`, as reticencias e **os acentos galegos
completos**, que é o que fai posible usala nun sitio en galego.

**Non ten maiúsculas.** Nin paréntese, nin comiña, nin barra, nin comiñas
latinas, nin porcentaxe.

Cando un tipo non ten un signo, o navegador non avisa: debuxa un cadrado
baleiro, ou colle a letra doutra tipografía e mestura dous debuxos na mesma
palabra. As dúas cousas parecen un fallo de carga, e non o son: son un texto
que ninguén comprobou.

**Decisión.** `scripts/glifos.py`, na cadea. Le o cmap real dos tres
ficheiros e comproba que todo texto que pase polo compoñente `Casa` existe
nas tres capas. Non nunha: nas tres, porque se unha non ten o signo, esa
capa deixa un oco e as outras dúas quedan á vista soas.

Probouse que morde antes de metela: cun `<Casa>AS ALDEAS (BALEIRAS)</Casa>`
sae con código 1 e nomea os dous paréntese.

O que si se arranxa sen preguntar é a maiúscula, que a fai o compoñente. O
que non se pode arranxar é un signo que non existe, porque cambialo mudaría
o que di a frase.

## E tres cousas que custaron unha hora, escritas para non repetilas

**As letras son moi pequenas dentro do cadratín.** Medido nos ficheiros:
mil unidades por em, avance 213, alto da letra 230. **A tinta ocupa o 23 %
da altura que se lle pide.** Poñer `font-size: 17px` deu unhas letras de
catro píxeles, que foi exactamente o que pasou. Agora non se escribe o
tamaño da fonte: escríbese `--casa-alto`, que é a altura que se quere ver, e
a conta faina o CSS.

**E os acentos suben ao dobre.** A letra chega a 0,230 em e o acento a
0,474. Polo tanto o tamaño pídese pola letra, que é o que significa «quero
que se vexa así de grande», e a caixa resérvase polo acento, que é o que de
verdade ocupa. Ao revés, «lugo» e «ourense» verianse de tamaños distintos.

**Tres capas apiladas non se apilan con `position: absolute`.** O primeiro
intento puxo a capa 1 no fluxo e as outras dúas absolutas en `top: 0`. Unha
caixa absoluta abre a súa propia liña e a súa liña de base non cae onde a do
texto que flúe: a marca saíu cos tres terzos de cada letra separados, **con
pinta de fallo de fontes en vez de fallo de CSS**, que é o peor sitio onde
deixar un erro. Compróbase que os tres ficheiros teñen métricas idénticas,
así que non hai nada que compensar: `inline-grid` cos tres na cela `1 / 1`.

---

## ADR-0130 — A paleta mídese, e a medida desmentiu o plan (2026-08-04)

**Contexto.** Este proxecto comproba os códigos INE contra a xeometría en
vez de escribilos de memoria, e ten dende hai unha semana unha porta que
mide a distancia CIEDE2000 entre as cores do mapa en tres visións. As cores
da **interface**, mentres tanto, estaban escritas a man coma en calquera
outra páxina do mundo.

**Decisión.** `scripts/paleta.py`, na cadea. Baixa teselas reais, agrupa en
Lab con k medias deterministas e escribe `packages/core/paleta-medida.css`
con cada cor **e de que imaxe saíu**.

## O plan dicía sepia. A medida dixo que non hai sepia

O plan de agosto afirmaba que o sepia sairía do voo americano de 1956,
porque é «a cor coa que se gardou a memoria deste país».

Medido: **`a* = 0,00` e `b* = 0,00` nas quince mostras das tres zonas.** O
IGN serve esa serie en **gris puro**. Non hai sepia que extraer porque non o
hai na fotografía. Escribírase de memoria, que é como se escriben as cores.

Así que se mide o que si está: **a escala de grises do país en 1956**, de
L* 33 no Courel a L* 78 na Terra Chá. E o acento, que non pode saír dunha
fotografía sen cor, sae **das imaxes que a propia páxina xa amosa**.

## E a porta que lle puxen aos fondos era a porta equivocada

O primeiro intento pasoulle aos fondos a porta de ΔE 2000 >= 12 e
rexeitounos case todos. **Con razón, e por unha razón que era miña:** esa
porta existe para que dúas **categorías dun mapa** non se confundan, e un
fondo non é unha categoría. Unha escala de grises **ten** que ter os chanzos
preto; se cada dous fondos se distinguisen coma dúas cores dunha lenda, non
sería unha escala, sería un arlequín.

O que se lle esixe a unha escala é outra cousa: paso mínimo de luminosidade,
e **que o texto se lea**, que é a regra da WCAG e non a de ΔE.

## E aínda houbo unha terceira corrección

Coa regra boa, catro dos seis chanzos seguían fallando. Tampouco era un
fallo da medida: **ningunha escala que atravese o medio pode levar a mesma
tinta en todo o percorrido.** Un fondo de L* 33 leva letra clara e un de
L* 78 leva letra escura. Así que se mide tamén **onde cambia a tinta**, e o
punto de cambio sae da WCAG.

E despois diso quedaban dous, os do medio, que **non admiten ningunha das
dúas**. Sobre un gris do cincuenta por cento non se le nada, nin escuro nin
claro, e ningunha paleta do mundo o arranxa. O que si fai un sistema serio é
**dicilo**: eses dous chanzos existen, serven para enchidos, bordos e bandas
de figura, e saen ao CSS chamados `-sen-texto` para que ninguén lles poña
unha palabra enriba por descoido.

## A fórmula vive nun só sitio

`cores.mjs` calculaba e ademais lía o código e imprimía un informe. Mentres
foi o único que a usaba, deu igual. Deixou de dar igual cando `paleta.py`
quixo a **mesma** fórmula: ao importar `cores.mjs` executábase o informe e a
saída viña coa auditoría pegada diante do JSON.

A alternativa era copiar CIEDE2000 nun segundo sitio. Dúas copias da mesma
conta acaban sendo dúas contas distintas, e a que falla é a que ninguén
mira. Así que se parte: `cor.mjs` fai as contas e `cores.mjs` fai o informe.

---

## ADR-0131 — A lámina substitúe ao vidro (2026-08-04)

**Contexto.** Doce elementos da páxina levaban `.vidro`, que era
`backdrop-filter: blur(22px) saturate(1.5)` sobre branco ao 74 %, esquinas
de 22 píxeles e sombra difusa.

O plan de xullo, no apartado V2.4, **prohibe expresamente o glassmorphism**
como sinatura do deseño feito por unha máquina. Levabámolo posto mentres o
documento o prohibía, e é a razón principal de que un produto con vinte e
seis fontes verificadas se parecese a calquera panel de control con mapa.

**Decisión.** `.lamina`, e o nome importa: **un arquivo non flota, unha
lámina apóiase.**

- **Opaca.** O desenfoque existe para que se intúa o que hai debaixo, e aquí
  o que hai debaixo é un mapa que xa se ve enteiro. Non hai nada que
  intuír: hai que decidir se esta peza tapa ou non tapa.
- **Filete en vez de sombra.** A xerarquía faina a liña e o espazo, como nun
  atlas impreso. Unha sombra difusa é a maneira de simular altura sen
  comprometerse con ningunha.
- **Esquina de catro píxeles**, e as sete esquinas de 18 e 22 baixan a 5 e
  6. Vinte e dous é a esquina dunha aplicación de móbil.
- **A cor do filete sae medida**, do gris do Courel en 1956.

Queda unha sombra, pero é dun píxel e sen desenfoque: non finxe altura,
marca o bordo cando a lámina cae sobre unha parte clara do mapa.

**E renoméase, non se reescribe só o estilo.** Deixar unha clase chamada
`vidro` que xa non é vidro é o mesmo erro ca chamar `DECRETO` a unha data:
o nome sobrevive ao que describía e o seguinte que o lea entenderá outra
cousa.

---

## ADR-0132 — Partir Atlas.tsx, e a medida que dixo que non o cargase en diferido (2026-08-04)

**Contexto.** `Atlas.tsx` tiña **2.925 liñas nun só ficheiro**: o mapa, o
estado, a tarxeta do concello, os cinco paneis de categoría, o buscador da
fala e a sala de mapas antigos.

**Decisión.** Tres ficheiros:

- `Atlas.tsx` (1.722) queda co mapa, o estado e o cromado.
- `tarxeta.tsx` (819): a biografía dun lugar, co bloque que se abre, a lista
  de detalle, a ficha parroquial e o «que sabemos e que non».
- `paneis.tsx` (466): os cinco paneis, o buscador da fala e a sala de mapas.

Non se parten por tamaño. **O mapa é onde se sinala e a tarxeta é o que se
le**, e mesturados obrigaban a ler o código do mapa para atopar unha frase.

## E despois probouse a parte que era o motivo, e non saíu

A metade do motivo era poder pedir as pezas pesadas só cando fagan falta. A
sala de mapas é a candidata obvia, porque é onde vai vivir o visor de zoom
profundo das láminas antigas.

**Probouse con `next/dynamic`. Medido: 369 kB antes, 371 despois.** A sala
son douscentas liñas de JSX e o mecanismo de carga preguiceira pesa máis ca
elas.

Así que **non se fai hoxe**. Faise o día que a sala leve dentro o visor, e
no mesmo commit que el. Pagar dous kilobytes por unha vantaxe que aínda non
existe é o mesmo erro ca escribir unha cor de memoria: parece prudente e non
está medido.

O que si vale desde hoxe é a partición. E a costura queda feita, que era o
outro motivo: cando chegue o visor, o sitio xa está.

---

## ADR-0133 — O que se está a caer (2026-08-04)

**Contexto.** Todo o que hai nesta páxina di **o que existe**. Trece mil
setecentas fichas de Patrimonio Galego traen ademais un campo que ningunha
outra fonte do proxecto ten: **como está**, en cinco chanzos, anotado por
quen foi ata alí.

**Decisión.** Un ficheiro e un bloque propios, `estado-patrimonio.json` e
«O que se está a caer». Non un campo máis da tarxeta, porque responde outra
pregunta: a tarxeta di que hai neste concello, e isto di que se está a
perder.

**Resultado: 2.068 elementos en mal ou moi mal estado, en 259 concellos.**
Deles, 1.311 poden situarse e **757 son xacementos e só se contan**.

O que máis se cae, dos que se poden situar: **199 muíños, 163 cruceiros, 97
castelos, 81 ermidas, 79 reitorais e 67 petos de ánimas.** É exactamente o
patrimonio que ningunha administración cataloga, e é o que a xente
recoñece.

## Catro decisións que fan que a cifra signifique algo

**«Regular» non entra.** A fonte dá cinco chanzos e «en risco» son os dous
peores. Regular é o estado de moitísimo patrimonio menor de Galicia, e
metelo na mesma cifra convertería un aviso nunha queixa. Con «Regular»
dentro serían 5.686 en vez de 2.068, e ninguén miraría a lista.

**A cifra conta sobre as 13.717, non sobre a mostra.** A tarxeta amosa doce
fichas por concello, ordenadas polas que teñen descrición. Ese non é o mesmo
criterio ca estar en pé, así que contar sobre a mostra daría outra cousa.

**Os xacementos cóntanse e non se sitúan.** É a primeira vez que a regra
anti espolio (ADR-0014) se aplica a algo que non é un mapa, e aquí importa
máis ca nunca: **publicar onde hai un castro sen escavar en mal estado é
sinalarllo a quen o vai furar.** A cifra dise enteira; o punto non existe.

**E dise que non é unha inspección técnica.** É o que viu unha persoa o día
que estivo alí. Iso non o fai menos válido, faino outra cousa, e a nota
dio.

---

## ADR-0134 — A capa que non cabía nas cores, e o que iso ensinou (2026-08-04)

**Contexto.** Os 1.311 elementos en risco que si se poden situar merecen
estar no mapa, non só na tarxeta. Probouse a metelo en `CAPAS` coma unha
capa máis.

**A porta de cor díxolle que non a oito tons seguidos.** O vermello escuro
choca co verde do monte en deuteranopía a ΔE 1,4. O carmín, co castaño das
gravacións orais. A laranxa forte, coa do patrimonio. O granate, a ferruxe,
o ocre. **As nove capas que xa hai ocupan todo o rango cálido, e o cálido é
o que significa aviso.**

Quedaban libres un violeta e un azul mariño. E aí estivo a tentación:
collelos e seguir. Pero **un violeta non di «isto está a caer», di «isto é
outra categoría»**, e daquela a cor mentiría, que é o mesmo pecado ca unha
cifra que non conta o que di contar.

**Decisión.** A saída non foi buscar outro ton: foi mirar que era isto de
verdade. **Non é unha capa que se espolvorea por riba dos museos e dos
muíños: é outra pregunta.** Así que se acende soa e apaga as demais, e ao
revés. Entón a porta de cor xa non ten nada que dicir, porque nunca están á
vez, e o aviso pode ser da cor dun aviso.

Os dous tons si se comprobaron entre si, e distínguense nas tres visións:
`#c2703a` para o que está mal e `#6e1b1b` para o que está moi mal. E o que
está moi mal debúxase máis grande, porque de lonxe as cores aínda non se
separan e a xerarquía ten que verse igual.

**A lección, e vale para o que veña:** cando unha porta rexeita oito
solucións seguidas, o problema raramente é a novena. É a pregunta.

## E unha corrección miña, que estaba no comentario e non no código

Ao escribir a lenda vin «1311 de 2068» sen punto e dei por feito que
`toLocaleString("gl-ES")` fallaba por non ter esa localización. Escribín iso
nun comentario.

**Era falso.** A norma omite o separador nos números de catro cifras: por
iso 1.311 sae «1311» e 13.717 sae «13.717». O formato estaba ben e o que
estaba mal era eu. Deixar unha razón falsa ao lado dun código correcto é
peor que non poñer razón ningunha, porque o seguinte que a lea creraa.

---

## ADR-0135 — A rareza cóntase, non se decide (2026-08-04)

**Contexto.** Os 313 concellos abríanse exactamente igual. Chantada, que
ten catorce aldeas debaixo do encoro de Belesar, cunha delas chamada
Portomarín, abríase coa mesma cabeceira ca calquera outro.

**Decisión.** `scripts/destaques.py`: unha frase por lugar, a máis rara que
se pode dicir del con dato.

O plan de xullo propoñía unha lista de regras **ordenadas a man** por
prioridade. Aquí non. Cada regra mira as 313 fichas e conta en cantos
concellos se cumpre, e **manda a que menos**. A orde recalcúlase en cada
construción, así que o día que entre unha fonte nova recolócase soa. Hoxe:

    persoa_antiga  12 · asolagadas 24 · mapa_vello 25 · aldeas_baleiras 49
    oral_antiga    60 · gazeta_vella 83 · en_risco 84 · monte_comunal 104
    parcelas      114 · denominacion 192

**296 concellos teñen destaque. Dezasete non, e non se lles inventa.**

## Catro erros meus, e o que ensina cada un

**1. Un ficheiro que falta non pode calar.** A primeira versión chamaba
`ler("gastronomia")` sen extensión. O ficheiro non existía con ese nome e a
función devolvía o valor por defecto **en silencio**: as regras corrían
sobre dicionarios baleiros e daban cero destaques sen unha soa queixa.
Agora, se falta unha fonte, sae con erro.

**2. Unha regra que peta non pode parecerse a unha que non se cumpre.** O
primeiro pase tragaba a excepción e poñía `None`, así que unha regra rota
daba «cúmprese en 0 concellos», igual ca unha que non atopa nada.

**3. O heredoc volveu comer unha barra.** A expresión do ano das láminas
escribiuse con `\b` ao redor e chegou ao ficheiro cun **RETROCESO real
(0x08)** no seu sitio. Buscaba `\x08(1[5-9]\d\d)\x08`, que non casa nunca.
A regra daba cero parecendo que non había datos: **había vinte e cinco.**
Está documentado neste proxecto desde hai semanas e volveu pasar. Agora a
expresión vive a nivel de módulo, escrita cunha ferramenta que non a toca.

**4. E o peor, porque era falso e soaba ben.** A regra dos encoros dicía
**«14 aldeas deste concello dormen baixo o encoro Belesar»** en seis
concellos distintos. Era falso nos seis: esas catorce están **repartidas**
entre todos os que o encoro toca, e a lista repítese en cada ficha porque
describe o encoro, non o concello. Agora di o que se sabe: canto cubriu o
encoro e que chega ata aquí. Perde algo de forza e gaña ser certo.

## E tres frases que estaban mal escritas

«87 das 241 aldeas **xa non ten** a ninguén» non concorda. «Unha chámase
**Aciveiral, O**» lese como se o nome levase unha coma, porque o
nomenclátor garda os artigos ao final para ordenar. E «contado por» seguido
de **oito informantes unidos por «e»** non é unha frase, é unha lista de
asistencia.

E unha máis, que é da familia do erro número catro: **«San Simón da Costa,
subzona queixo»**. `p` non é unha subzona, é o produto. Un campo mal lido
non dá un erro: dá unha frase que parece certa.

---

## ADR-0136 — 1.816 fotografías que amosaban un cadrado gris (2026-08-04)

**Contexto.** A ficha ábrese agora polo retrato histórico: a fotografía máis
vella que hai deste lugar, das 1.816 que se serven en 121 concellos, todas
de dominio público e coa institución que as custodia.

Ao velo en pantalla non había fotografía. Había o debuxo de imaxe rota.

**A causa.** A vista previa chega así:

    https://api.europeana.eu/thumbnail/v2/url.json?uri=...%3FidImagen%3D12224937?type=IMAGE

**Dous interrogantes.** O segundo tiña que ser un `&`: nunha cadea de
consulta só o primeiro separa. E Europeana **non devolve un erro por iso**:
devolve **200 e unha imaxe de 2.319 bytes**, que é o seu debuxo de «aquí non
hai nada». A mesma ligazón co `&` devolve 22.617 e a fotografía.

Por iso ningunha porta o vía. O ficheiro tiña o campo, a ligazón respondía
200, e o que fallaba era **o contido do que respondía**.

**Decisión.** `scripts/ligazons-rotas.py`, na cadea. Repara a segunda e
seguintes aparicións de `?` dentro dunha cadea de consulta xa aberta, e
nada máis: non toca unha URL cun só interrogante nin nada que non empece por
`http`. Antes de escribir comproba que o ficheiro segue sendo JSON válido,
porque unha reparación que rompe o ficheiro é peor ca a avaría.

**1.088 ligazóns reparadas en 122 ficheiros.**

## E o retrato ensínase, non se usa de fondo

A tentación era poñer a fotografía detrás do nome do concello. Non se fai, e
por dúas razóns.

Unha fotografía debaixo dun título esixe un velo para que o texto se lea, e
ese velo é **o recurso máis gasto que hai**. E ademais estraga a foto, que é
o que se veu ver.

Un arquivo non usa unha lámina de textura: **ensínaa e catalógaa**. Así que
vai a peza enteira coa súa cartela na voz de rexistro, coa data en negra
porque é o que se busca primeiro, a institución detrás e a ligazón a quen a
garda, que non é cortesía senón a condición coa que se pode amosar.

---

## ADR-0137 — O que xa non está: unha superficie sen mapa (2026-08-04)

**Contexto.** As 1.893 aldeas sen ninguén eran unha lista con puntos dentro
dun panel da tarxeta. É o dato máis duro que ten o proxecto.

**Decisión.** Superficie propia, e **a única deste sitio onde non hai mapa**.

Iso é o achado. Un mapa reparte mil oitocentos noventa e tres puntos por
Galicia e o que se ve é unha mancha; aquí non se busca ver onde están,
búscase **lelos**. «1.893 aldeas baleiras» é unha estatística que ninguén
pode comprobar. «Fonte Sanguiñeira, Pena do Corvo, A Ferreira» é outra
cousa, porque a xente recoñece os do seu sitio.

Así que están **os 1.893**, non unha mostra, en catro columnas, cos seus
concellos, e cun buscador para atopar o teu.

Coas outras dúas perdas que si se poden datar: **38 aldeas debaixo de oito
encoros**, cos nomes e o ano de cada un (Belesar cubriu catorce en 1963,
unha chamábase Portomarín), e **3.556.881 parcelas convertidas en 668.787
fincas**. A terra non desapareceu: desapareceu como estaba repartida, que
era o que definía a paisaxe.

**Os nomes van en Redaction 70**, o grao que neste rexistro significa «o que
xa non está» (ADR-0128). Non é un efecto: é o mesmo eixo que usa todo o
demais, e aquí é onde máis sentido ten. Cun interruptor para volver á letra
limpa, porque **un memorial ilexible non é un memorial**.

**E non se di en que ano quedou baleira cada unha, porque non se sabe.** O
nomenclátor dá a poboación de hoxe, non a serie de cada entidade. Sería moi
fácil insinualo.

## O titular dicía un ano e non unha cifra

Escrito con `gl()`, o titular saía **«1893 aldeas de Galicia non teñen a
ninguén»**, e iso lese como o ano 1893 seguido dunha frase.

Non era un fallo do formatador: a norma omite o separador nos números de
catro cifras precisamente porque eses números adoitan ser anos. **A regra
pensada para evitar unha confusión estaba a crear a contraria.**

Así que hai dous formatadores e non un. `gl` para todo, e `glMil` para unha
cantidade de catro cifras que vai pegada a palabras que soan a historia. Non
se usa por defecto: úsase onde se comprobou que fai falta.

---

## ADR-0138 — Unha barra que ensina os seus propios ocos (2026-08-04)

**Contexto.** A viaxe polos mil anos ía de 1025 a 2026 e amosaba o último
fito anterior ao ano do cursor. Con nove fitos iso significa que **entre
1025 e 1661 arrástranse seiscentos trinta e seis anos e o texto non cambia
nunca**.

O peor non é que falten. É que **non se ve que faltan**: vese unha barra
que responde pouco, e un oco que non se declara parece unha avaría do
control en vez do que é, que é unha afirmación sobre o que aínda non
recollemos.

**Decisión.** Dúas cousas, e as dúas son a mesma norma do proxecto aplicada
a un control en vez de a un dato.

**Un carril con marcas.** Unha por fito, na súa posición real no tempo. Hoxe
o carril está case baleiro e amoréase todo á dereita, e **iso é o que hai
que ver**. Ao pé, o reconto: «1025 · 9 fitos · 2026».

**E o oco dise coas palabras.** Cando entre o fito actual e o seguinte hai
máis de cento vinte anos, escríbese: *«Ata 1661 non hai outro fito
recollido. Son 636 anos sen nada nesta liña.»* Non é un aviso de erro: é a
resposta honesta a «que pasou aquí», que ás veces é «isto aínda non o
recollemos».

E a barra pasa a ler de `datos/historia.json` cando exista, coa lista de
`lib/atlas.ts` como reserva mentres non chega. Cando entre o corpus
verificado, o control non hai que tocalo: os ocos pecharanse sós e as
marcas encherán o carril.

## E unha clase de categoría na raíz

O botón das perdas quedaba enriba do panel do tempo, porque os dous viven na
mesma esquina e o panel só existe en «A Nosa Historia». Agora a raíz leva
`cat-historia` e as pezas desa esquina saben apartarse. Non é cosmética:
dúas cousas que se tapan nunha soa categoría é un fallo que só se ve se
alguén entra nesa categoría.

---

## ADR-0139 — O rexistro do rexistro (2026-08-04)

**Contexto.** «Fontes · 36» abría a folla de atribucións, que é o mínimo
legal: quen dá cada dato. Non responde á pregunta que importa.

**Decisión.** Unha superficie que se chama **«Por que nos habías de crer»**,
con tres seccións, e **o retirado vai primeiro**. Se fose ao final sería
unha confesión escondida; arriba é o argumento.

**O que tivemos que retirar.** Cinco cousas hoxe: a fonte enteira de Zenodo
coa súa razón, o reconto da Gazeta en 22 concellos, e 127 fichas de
patrimoniogalego repartidas en tres motivos.

**Onde buscamos e non atopamos nada.** As 22 fontes seguidas concello a
concello, cunha barra e a cifra: unha fonte que cobre o doce por cento dise
que cobre o doce por cento.

**As fontes.** 55 no rexistro, 46 coa licenza comprobada, 36 en uso.

**Nada disto está escrito a man**, e é o que fai que a peza aguante. Cada
erro deixou un rastro no propio dato: un campo `retirada` no rexistro, un
`sen_reconto` nun bloque, unhas fichas `descartadas` coa razón. `rexistro.py`
recolle eses rastros. Se algún día se arranxa un, a lista baixa soa. **Unha
páxina de honestidade escrita a man envellece mal, e a que envellece mal
deixa de ser honesta sen que ninguén se decate.**

## E a porta do idioma só miraba o código

Ao poñer as fontes na pantalla apareceu que **36 dos 55 nomes levaban unha
raia longa**: «Zenodo — repositorio aberto». E `idioma.mjs` daba verde,
porque lía o código e as frases xeradas, **non o dato**.

O erro non era da norma: era do alcance. Neste sitio moito do que se le vén
do dato, e unha porta que só mira o código non protexe diso. Agora revisa
tamén os campos de prosa dos ficheiros servidos, e xa non son 4.200 cadeas
senón 5.059.

---

## ADR-0140 — Cento vinte e dous fitos, e setenta corrixidos por outra man (2026-08-04)

**Contexto.** A liña do tempo tiña nove fitos e catro eran do século XX.

**Decisión.** Once pases de investigación recolleron por período e **outros once
intentaron refutar** o que trouxeron: abrir cada fonte, comprobar que di o
que se lle atribúe, e buscar a data por separado, coa consigna de que o que
non se poida confirmar se marca para corrixir ou retirar.

**Resultado: 122 fitos, de 4340 antes de Cristo a 2026.** 116 ligados a
lugares concretos de Galicia, 40 con imaxe de licenza comprobada, **51 coa
data marcada como aproximada ou discutida** e a razón ao lado, e **178 ocos
recoñecidos**, que é o que se buscou e non se puido confirmar.

**E setenta dos 122 volveron con «corrixir».** Non un nin dous: máis da
metade. O verificador cambiou o texto de setenta afirmacións que soaban ben.
Iso é o que se estaba a pagar coa segunda tanda.

O que sae na pantalla dío todo: en 1467 lese **«Pambre non foi derrubado,
pero seguramente tampouco foi atacado»**, e debaixo por que non se pode
datar con precisión. Un fito cuxo titular é unha negación matizada é
exactamente o contrario do que produce unha máquina que quere quedar ben.

## Dous erros meus, e o segundo dá medo

**O primeiro, coñecido.** O fluxo deu unha lista enorme e a barra do tempo
seguía a amosar os nove fitos vellos: a petición de `historia.json` estaba
dentro do efecto que se dispara **ao escoller un concello**, e a barra vive
na portada. Un dato que se pide tarde é, para quen mira, un dato que non
está.

**O segundo é peor.** Tres dos once verificadores copiaron o prefixo
`[ano]` da lista que se lles deu dentro do campo do título: devolveron
«[411] Os suevos reciben Gallaecia» onde o fito se chama «Os suevos reciben
Gallaecia». Cun casamento exacto por título, iso significaba **trinta e
cinco fitos sen veredicto aplicado, e vinte e dous deles tiñan un
«corrixir»**.

E non se notaba. Un veredicto que non casa é indistinguible dun fito que
ninguén revisou: o reconto dicía 48 corrixidos en vez de 70 e todo parecía
correcto. **Verificar e despois perder a verificación é peor que non
verificar**, porque dá a confianza sen o traballo.

Agora o título normalízase antes de casar, e **un veredicto que quede sen
parella para a construción**. Non hai motivo para tolerar un veredicto
orfo: se aparece, é que algo se está a publicar sen a súa comprobación.

---

## ADR-0141 — Os fitos van ao concello, e non por parecido (2026-08-04)

**Contexto.** O corpus histórico trae **241 mencións de lugar** escritas
na investigación. Sen casalas cun concello, a historia é unha enciclopedia; con
elas é territorio, que é do que vai este sitio.

**222 das 241 casaron exacto** co nome oficial, porque se
pediu usar o nome tal e como se usa, e así se fixo. As 19 restantes
mirouse unha a unha.

**Decisión. Non se casa por subcadea. Nunca.** Ao mirar as que faltaban
apareceu que **«Alfoz» está contido en «Foz»**, que é exactamente o erro que
custou retirar unha fonte enteira hai dous días. Buscar un topónimo dentro
doutro non distingue o lugar do parecido.

Só hai tres xeitos de casar, e os tres son exactos: o nome tal cal, o nome
co artigo movido («Porto do Son» e «O Porto do Son» son a mesma cadea), e
unha **táboa de alias escrita a man despois de comprobar cada un**. Cinco
alias hoxe: Cangas, A Pastoriza, Alfoz, O Courel e Courel.

**Resultado: 233 mencións casadas en 85 concellos.** Ningunha quedou sen
casar. E **oito son doutra escala** («Galicia», «Provincia de Pontevedra»):
son lugares certos que non son concellos, e non se forzan a ningún.
Contabilízanse á parte para que non parezan un fallo de casamento cando son
outra cousa.

## E o bloque non se inventa onde non hai

Santiago ten **34 fitos entre o 385 e 1993**. A Coruña vinte, Lugo quince. A
maioría dos concellos non ten ningún, e neses **o bloque non aparece**.

Repartir a historia a partes iguais entre 313 concellos sería falso, porque
non se repartiu así. Un lugar sen fitos recollidos non é un lugar sen
historia: é un lugar do que aínda non recollemos ningún, e as dúas cousas
distínguense por non poñer nada en vez de poñer algo feble.

---

## ADR-0142 — A historia para lela, e a corrección que non era texto (2026-08-04)

**Contexto.** O corpus levaba dous días servido e da pantalla só saía **unha
liña de cada fito**, na barra do tempo. Cento vinte e dous feitos con
descrición, curiosidade, lugares, fontes e imaxes, invisibles. Un dato
servido e non amosado é traballo feito e non entregado.

**Decisión.** Unha superficie de lectura: índice de períodos, columna
estreita, a data á esquerda coma nun anal. E dúas coisas que non son
adorno.

**As 178 preguntas sen resposta van dentro, non nunha nota ao pé.** Un oco
en corpo pequeno ao final é unha nota legal; en corpo normal e no seu sitio
é unha afirmación sobre o estado do coñecemento, que é o que de verdade son.

**E as imaxes coa licenza preguntada, non crida.** A investigación propuxo 52
e cada unha viña coa súa licenza escrita. Iso non abonda: unha licenza que
dixo alguén é unha licenza sen verificar. `historia-imaxes.py` pregúntalle á
API de Commons por cada ficheiro e queda coa licenza **real**. Das 47 de
Commons, as 47 confirmaron licenza libre.

## E o erro que se viu no primeiro fito de todos

A superficie abriu e a descrición do fito máis antigo de Galicia dicía:

> «Manter o texto do fito tal cal. Deixar como única fonte o artigo de
> Trabajos de Prehistoria e mover o enlace de Dialnet ao fito 6.»

**Iso é a instrución do verificador**, non a descrición do feito. As
correccións viñan de dous xeitos e eu tratáraas como un só: **47 chegaron
como prosa** lista para poñer e **24 como orde a quen edita**. O script
metía as dúas no mesmo campo.

Non era falso: era **outra cousa que parece texto**, que é peor, porque un
erro que se le como contido non se busca.

Agora distínguense polo verbo en infinitivo co que abren. Cando é unha
instrución, **o texto queda como estaba e a petición publícase no propio
fito**, coa cor do aviso. Agochala sería quedar coa parte cómoda da
revisión: unha corrección que só ve quen edita non lle serve a quen le.

## E o heredoc comeu unha barra por terceira vez

`\b` volveu chegar ao ficheiro convertido nun retroceso (0x08), así que a
regra non casaba con nada e o reconto dicía cero instrucións. Xa pasara con
`destaques.py` e antes con `paleta.py`. **A norma queda escrita: unha
expresión regular non se escribe nunca por heredoc.**

---

## ADR-0143 — PMTiles non era a resposta, porque o problema era outro (2026-08-04)

**Contexto.** O plan de agosto dicía que a vitoria de rendemento estaba nos
**59 MB de datos servidos**, e que a solución era PMTiles: un ficheiro por
capa lido por peticións de rango.

**Antes de convertir nada, medíuse o que se descarga de verdade.**

    carga inicial     3,74 MB en 35 peticións
    abrir unha ficha  0,00 MB
    entrar en Cultura 1,13 MB nunha soa petición

**Non se descargan 59 MB. Descárganse 3,74.** Os 59 son o que hai en disco, e
case todo non se pide nunca. PMTiles ía atacar un problema que non existía, e
custaría unha dependencia máis, un paso de compilación e un aloxamento que
admita peticións de rango.

**O que a medida si atopou, e é o que se arranxou:**

**1. Unha regresión miña de hai unha hora.** `historia.json` son 549 kB e
baixaban en **todas** as visitas, incluídas as de quen nunca abre a
historia. Movérao ao arranque para arranxar que chegase tarde, e pasei de
tarde a sempre. Agora pídese ao entrar en «A Nosa Historia», que é o único
sitio onde se usa. **0,56 MB menos en cada carga.**

**2. As nove capas viñan nun paquete.** `capas.json` pesaba 1,13 MB e o 78 %
era `patrimonio`, con 14.272 puntos. Quen acendía os **87 museos (4 kB)**
baixaba os catorce mil de todos xeitos. Agora hai un ficheiro por capa e un
índice que só leva os recontos e pesa cero.

**3. E o bloque da ficha non pode depender do corpus enteiro.** «O que pasou
aquí» ábrese desde calquera categoría, así que o índice por concello sae á
parte: **60 kB fronte aos 549** do corpus.

**Resultado: a carga inicial baixa a 3,17 MB**, e acender unha capa custa o
que pesa esa capa. O que queda son maplibre e a xeometría dos 313 concellos,
que son irreducibles porque se usan sempre.

**A lección non é sobre PMTiles**, que segue sendo boa ferramenta o día que
faga falta. É que **un plan de rendemento escrito sen medir escolle o
problema polo que soa máis grande**, e o que soaba grande aquí era un número
de disco que ninguén descarga.

## E a proba de capas quedou máis esixente

Comprobaba unha lonxitude. Agora comproba que **o reconto do índice e os
puntos do ficheiro da capa son o mesmo número**, que é onde se rompería o
día que un dos dous se xerase e o outro non.

---

## ADR-0144 — O mapa deixa de parecer unha saída de GIS (2026-08-05)

**Contexto.** O mapa parecía pobre, e o diagnóstico era doado unha vez mirado:

**O mapa ocupaba o 90 % da pantalla e non estaba deseñado.** Cincuenta e
cinco capas coas cores escritas a man e sacadas de calquera exemplo:
`#e6f0e4` os parques, `#cde5f6` a auga, `#f7fafc` o fondo. Máis **dúas
liñas azuis de 24 e 8 píxeles cun desenfoque de 26 e 10** arredor de
Galicia, que era o elemento máis chamativo da páxina e non dicía nada:
facía que a beira do país parecese desenfocada.

E os lindes dos 313 concellos en azul a opacidade 0,8, que convertían o
mapa nunha rede de trescentas trece celas debuxada por riba de todo.

**Decisión. Unha lámina en grises, e a cor só para o dato.** É o que fai
quen fai isto ben, e aquí encaixa dobremente: hai nove capas de datos coa
cor xa comprobada a ΔE, e o fondo estáballes a roubar atención con verdes e
azuis que non significaban nada.

`scripts/estilo-mapa.py` recolorea as 55 capas desde unha escala declarada.
O ton é o medido no voo de 1956, onde `a* = 0,00` e `b* = 0,00`: **o país
fotografado en 1956 é neutro, así que o mapa é neutro.**

**E dise o que non se mediu.** O voo non dá tons claros: a escala medida vai
de L* 33 a L* 78 e unha lámina precisa papel arredor de L* 96. Así que **o
ton está medido e a claridade está decidida**, comprobada por contraste. Un
mapa que finxise ter medido o que non mediu sería o mesmo erro ca unha cifra
sen fonte.

---

## ADR-0145 — O rail: aparato nunha marxe, lámina ao lado (2026-08-05)

**Contexto.** Había catro grupos flotando sen relación entre si: unha
píldora de navegación arriba no centro, outra de capas arriba á dereita,
tres burbullas apiladas abaixo á esquerda e o zoom abaixo á dereita.
Dezaseis radios de 999 píxeles. Todo co mesmo peso.

Iso non é unha composición: **é o que queda cando cada peza se coloca cando
fai falta**, e lese como unha demo.

**Decisión.** A estrutura dun atlas impreso. Unha columna á esquerda coa
identidade, o reconto, as seis seccións e as portas ás superficies do
conxunto; e o mapa enteiro ao lado, sen nada por riba agás o que o mapa
precisa. Sen sombra entre as dúas: unha sombra diría que o rail está por
riba, e non está por riba, está **ao lado**.

O reconto móvese coa identidade, que é onde significa algo: é o tamaño do
arquivo, non un dato do mapa.

## Catro cousas que rompeu, e as catro colleunas unha porta

**A burbulla deslizante do nav vello seguía a debuxarse** por riba do rail,
porque borrei o marcado e non o estilo. Trinta e oito bloques de CSS
obsoleto retirados.

**O botón da historia quedou de 19 píxeles de alto**, porque borrei o seu
estilo crendo que era do cromado vello. **A porta de accesibilidade
colleuno no acto**, e o mínimo son 44.

**As probas pinchaban en coordenadas fixas** e o mapa empeza agora en
x=232, así que todas caían nun concello distinto. Movéronse.

**E en móbil os chips medían 708 píxeles de alto**, porque puxen `top` nunha
media query onde a regra de máis arriba xa fixaba `bottom`.

## E unha proba que pasaba sen mirar nada

`todas-lentes` lía o reconto de `.contador .n`, que xa non existe, e
devolvía «—» sen que nada fallase. **Unha proba que non atopa o que busca e
segue adiante non é unha proba, é un adorno.** Agora esixe que o rail dea
un número nas seis lentes.

## ADR-0146 — A cor deixa de escribirse (2026-08-05)

**Contexto.** O proxecto mide en Lab desde hai meses e comproba distancias
con CIEDE2000 baixo tres dicromacías. Pero as cores da interface escribíanse
en hexadecimal, unha a unha, no sitio onde facían falta. As dúas cousas
convivían sen tocarse: había un ficheiro de fichas de deseño **e douscentos
trinta e oito hexadecimais escritos a man ao lado**.

O ficheiro de fichas non se incumpría por mala fe. Incumpríase porque **non
custaba nada incumprilo**.

**Decisión. Tres capas, e cada unha só fala coa de arriba.**

Os **primitivos** son a rampa neutra en OKLCH, doce chanzos de L 98 % a 8 %
con croma cero, máis cinco acentos. O croma é cero porque as quince mostras
do voo americano de 1956 deron `a* = b* = 0,00`: o país fotografado é
neutro, así que a lámina é neutra. Os acentos van prefixados `c-`.

Os **papeis** son catorce nomes do que fai unha cor, non do que é:
`--fondo`, `--papel`, `--filete`, `--tinta`, `--tinta-feble`. Un compoñente
nunca toca un primitivo.

Os **compoñentes** só nomean papeis. Se un precisa unha cor que non existe
como papel, **é que falta un papel**, non que se poida escribir un
hexadecimal.

**A luz decídea a lexibilidade, non o gusto.** Ao comprobar as catorce
parellas declaradas, catro non chegaban ao contraste esixido. En vez de
retocalas a ollo, `axustar()` fai unha busca binaria que **baixa a luz ata
que a cor se lea sobre todos os seus fondos**. O ton e o croma veñen do
significado; a luz calcúlase. Así o aviso pasou de 62 % a 55 %, o verde de
55 % a 53 % e o azul claro de 72 % a 64 %, e ningunha das tres o escollín eu.
O ficheiro **non se escribe** se algunha parella non pasa.

**Por que OKLCH.** É nativo desde Chrome 111, Safari 15.4 e Firefox 113. En
sRGB a mesma diferenza numérica non é a mesma diferenza percibida, e unha
rampa que pareza de pasos iguais non o é. Adoptalo non é seguir unha moda:
é rematar o que este proxecto empezou o día que decidiu medir en Lab.

**A porta, e o seu teito.** `cor-crua.py` prohibe un hexadecimal no CSS da
aplicación e nos compoñentes. Exímense o ficheiro xerado, o estilo do mapa
(o formato de MapLibre esixe literais) e `lib/atlas.ts`, onde a cor **é** o
dato e xa está medida a ΔE.

A primeira execución atopou 238, case todas en `atlas.css`, que a refactura
vai substituír enteiro. Poñela en cero hoxe bloquearía a construción; deixala
fóra da cadea deixaría o campo libre para engadir a 239. Así que entra cun
**teito que só baixa**: se o reconto sobe, falla; se baixa, baixa o teito
soa. Cando chegue a cero, queda en cero.

**Un erro que paga a pena deixar escrito.** A primeira versión escribiu en
`packages/core/tokens.css`, que xa existía e levaba dentro as tipografías,
os espazamentos e as duracións. Sobrescribiuno, e a aplicación quedou sen
`--gal-serif` e sen `--gal-esp-*`, os dous en uso. **O que se xera e o que se
escribe a man non poden compartir ficheiro**, porque unha xeración borra o
outro. A cor vive agora en `packages/core/cor.css`.

**Consecuencias.** Dous scripts novos na cadea, que pasa a vinte e seis
pasos. Ningún cambio visible aínda: R1 monta o sistema e R2 é quen o usa.

## ADR-0148 — Os lugares que non son un máis (2026-08-05)

**Contexto.** O atlas servía oitenta mil bens catalogados e trataba a Torre
de Hércules exactamente igual ca un hórreo. Galicia non é unha chaira de
puntos equivalentes, e non había ningún sitio onde se vise.

**Decisión. Dúas cousas, e non se suman.**

**Que alguén o declarase.** Patrimonio da Humanidade, Ben de Interese
Cultural, sitio Ramsar, Lista Vermella. É un acto administrativo publicado:
ou está ou non está.

**En cantas Wikipedias ten artigo.** É un reconto de atención, non unha
medida de importancia.

Non hai puntuación de destaque porque **non hai maneira honesta de dicir
cantas Wikipedias vale un BIC**. A declaración agrupa e o reconto ordena
dentro de cada grupo. No mapa, a cor di que É o lugar e o tamaño di se ten
declaración e de que rango; a lenda do pé dío coas mesmas palabras, porque
nun mapa un punto máis grande parece máis importante e aquí só quere dicir
que está declarado.

**1.104 lugares, 661 declarados**, 834 coa súa foto de Commons e a licenza
declarada ficheiro a ficheiro. Por clase: 372 praias, 105 catedrais e
mosteiros, 59 castelos, 28 faros. Os faros figuraban na auditoría como
MISSING por «non ter descarga estruturada»: estaban en Wikidata.

**UNESCO queda fóra, e é o mesmo criterio de sempre.** As condicións do seu
servizo de sindicación din que non se pode modificar o contido e que
republicar require autorización escrita previa. Iso é un ND de feito, e este
proxecto exclúe ND (ADR-0120, escolas de indianos). Pero **o feito de que a
Muralla de Lugo sexa Patrimonio da Humanidade non é de ninguén**: a base de
datos de UNESCO si o é, o feito non. Tómase de Wikidata, CC0.

**A exclusión arqueolóxica precisou dúas redes.** §25 e ADR-0014: os
xacementos non se serven con coordenadas. O filtro contra a clase «sitio
arqueolóxico» de Wikidata sacou os cinco castros máis coñecidos de Galicia
e **deixou tres dentro**, porque ninguén os clasificara así. Unha regra de
§25 non pode depender de que un editor de Wikidata acertase, así que hai
unha segunda rede polo nome. É burda a propósito: excluír de máis custa un
punto no mapa e publicar de menos custa un xacemento. Mirando dentro do nome
levaba tamén o castelo de Castro Caldelas, que é un castelo visitable con
aparcadoiro, así que mira só polo principio.

**Tres identificadores que escribín de memoria e estaban mal.** O Ben de
Interese Cultural non é `Q1187811` senón `Q23712`; o sitio Ramsar non é
`Q1414947` senón `Q19683138`; e `Q1785071` non é «castro» senón «forte». Cos
dous primeiros mal, os 292 BIC quedaban como «declarado» a secas. Co
terceiro mal, a exclusión non collía absolutamente nada. **Preguntar custou
unha consulta.**

**Retirouse un reconto antes de publicalo.** Ía engadir un reconto de
xacementos por concello, e xa se contan tres veces (15.613 oficiais, 2.802
de patrimoniogalego). Unha cuarta cifra do mesmo, máis pequena e sen criterio
de inclusión coñecido, só pode contradicir ás outras tres.

**Consecuencias.** Unha sección nova, unha capa, unha porta de navegador que
comproba que as fotos son fotos, e catro cores máis na porta de ΔE (pasan nas
tres dicromacías).

## ADR-0149 — Unha porta que acusaba por non entender a cor (2026-08-05)

**Contexto.** Despois de converter as 238 cores escritas a man a papeis, a
porta de accesibilidade empezou a dar seis acusacións de texto ilexible a
1,08:1, que é literalmente negro sobre negro. O texto acusado lese
perfectamente.

**A causa.** O analizador de cor da porta só entendía `rgb()` e `rgba()`.
Ata onte chegaba. Hoxe os tintes son `color-mix(in oklch, …)`, que Chrome
devolve como `oklch(0.52 0.11 248 / 0.14)`.

E o modo de fallo non foi calar, foi **acusar**: ao non entender a capa,
saltábaa; ao saltalas todas, non atopaba fondo opaco; e caía no fondo por
defecto, que é case negro.

**Decisión.** Non se escribe outro analizador de cor. **Pregúntaselle ao
navegador**: píntase nun lenzo dun píxel e léese o que quedou. Vale para
`oklch()`, `color-mix()`, `lab()`, `color()` e para o que veña, e é a
conversión do propio navegador e non unha imitación.

De 25 incumprimentos pasouse a 4, e os catro eran certos: o ano dunha fila
daba 4,25:1 sobre a fila acesa (a cor era decoración, o contraste non), e
dúas ligazóns do pé eran obxectivos de catorce píxeles.

**O que isto ensina.** Unha porta que dá falsos positivos gástase soa,
porque á terceira vez xa ninguén a mira. E a que máis risco corre de
gastarse é a que segue a mirar o mundo como era antes dun cambio de sistema.

## ADR-0150 — As probas deixan de pinchar en coordenadas (2026-08-05)

`detalle-test` escollía concello premendo oito puntos fixos da pantalla, e
xa levaba un comentario dicindo que se axustaran «para o rail». O rail
desapareceu na refactura do armazón, o mapa pasou a ocupar de bordo a bordo,
e os oito puntos caeron noutros concellos: a proba acabou en Guntín, que non
ten bloque do DOG, e acusou de rotas tres cousas que funcionan.

**Unhas coordenadas non son unha proba: son unha aposta a que a composición
non cambie.** E a composición cambia, que é exactamente para o que está o
deseño. Agora búscase polo nome, que comproba sempre o mesmo concello.

## ADR-0151 — Un título non é un lugar (2026-08-05)

**Contexto.** Na pantalla víanse cousas así:

    Quiroga (Lugo)        «La Coruña. Santa Cruz. Castillo de Quiroga»
    Laxe (A Coruña)       «Vigo. Continental Hôtel, Mercado de la Laje»
    As Pontes (A Coruña)  «Grandes festas en Codesido, Vilalba»

Un castelo de Santa Cruz na ficha dun concello de Lugo a douscentos
quilómetros. Un mercado de Vigo na ficha da Laxe.

**A causa, e non é un descoido de código.** `europeana.py` pide as pezas
así:

    query = f'title:"{nome}" AND {FONDOS}'

É dicir: **búscase o nome do concello dentro do título**. Un castelo que se
chama Quiroga casa con Quiroga. Un mercado da Laxe que está en Vigo casa
con Laxe.

**E había un filtro que non filtraba isto.** `auditar-relevancia.py`
retiraba as pezas cuxo custodio non fose unha institución española, coa
razón de que «Lugo» tamén é unha vila de Italia. Esa proba pregunta **de que
país** é a peza. O que hai que saber é **de que concello**. O castelo de
Quiroga custódiao Galiciana, que é galega, así que pasaba.

**A medida.** Das 544 pezas servidas: **136 nomeaban outro concello ou outra
provincia (25 %) e 128 non nomeaban o seu (23 %)**. Case a metade estaba
mal ou non se podía comprobar.

**Isto xa pasara.** ADR-0126 retirou o bloque de investigación publicada
porque o 84 % das coincidencias non nomeaba nin Galicia nin o concello, e o
diagnóstico foi literalmente «place-as-text false positives». A lección non
chegou ao bloque de ao lado, que usaba o mesmo método.

**Decisión.** Unha peza queda se o seu título **nomea o seu concello como
palabra enteira e non nomea ningún outro concello galego nin outra
provincia**. Non é unha heurística fina: é o que faría calquera lendo o
título, e é comprobable liña a liña.

Quedan **261 das 544**, e as 261 nomean o seu concello e ningún outro.
Pérdense 283, e a perda é o prezo de que o que quede sexa certo.

A comprobación non vai só no filtro: vai como **porta** en
`auditar-retratos.py`, dentro da cadea, para que non poida volver.

**O que non se toca porque estaba ben.** Comprobeinas unha a unha:

- «12 das 104 aldeas de Quiroga xa non teñen a ninguén, unha chámase
  Carballedo» vén do nomenclátor do IDEG sobre INE de 2024. Certo.
- «Froila Bermúdez naceu aquí no ano 1045» en Laxe: naceu en Traba, que é
  parroquia de Laxe. Certo.
- «Gómes de Riobóo Vilardefrancos naceu aquí no ano 1430»: naceu en Riobó,
  que está en Cabana de Bergantiños, que é a ficha na que sae. Certo.

## ADR-0152 — «Descoñecido» non é un nome (2026-08-05)

Na ficha líase:

    Aquí gravouse «Aquí vimos los dos reyes» en 1980,
    contado por Descoñecido.

Descoñecido non contou nada. É o que o arquivo escribe cando non sabe quen
falaba.

**Por que se colou.** O código pregunta se o campo está baleiro, e o campo
non está baleiro: ten dentro a palabra que significa baleiro.

    quen = p.get("inf")
    ... f", contado por {quen}." if quen else "."

`"Descoñecido"` é verdadeiro en Python. Así que se imprime.

**Decisión.** Non se arranxa a frase: arránxase o dato. `sen-valor.py`
percorre todo o servido e converte en ausencia de verdade os valores que
significaban ausencia. Atopou **162 en 20 ficheiros**: 109 informantes de
gravacións, 18 tipoloxías de patrimonio que eran un guión, dous autores e
unha data que dicía «unknown».

Arranxar a frase deixaría o dato mentindo para a seguinte frase que o lea, e
había cinco frases distintas a piques de lelo.

**Non se borrou ningún dato: non había dato.** O que se borrou foi a
aparencia de que o había.

## ADR-0153 — De onde vén, e a porta que o esixe (2026-08-05)

**Contexto.** Este proxecto leva escrito desde o primeiro día que **unha
fonte é sempre alcanzable desde unha afirmación**. Cumpríase a medias.

Había unha folla con 36 fontes verificadas e 46 pezas que as citan, e
**ningún dos vinte e oito bloques da ficha dun concello dicía cal era a
súa**. Para saber de onde saía «1.581 bens catalogados» había que ir a
outra pantalla e adiviñalo. A promesa estaba escrita, o material estaba
recollido, e o camiño entre os dous non existía.

**Decisión.** Cada bloque declara a súa peza e ensina un «de onde vén» que
abre un caixón de 380 px por riba do dossier. Por riba e non no seu sitio:
quen pregunta de onde vén unha cifra non quere perder a cifra de vista.

O caixón dá, por fonte: a clase de evidencia, o nome, a autoridade, a
licenza, como se cita, o aviso se o ten, e dúas ligazóns —á fonte orixinal
e aos seus termos de uso—.

**A clase de evidencia leva cor E trazo.** Oficial continuo, documental
continuo fino, satelital punteado, académica continua, oral a guións, lenda
a guións longos. Os tokens estaban en `tokens.css` desde hai meses e non se
usaban en ningures. O trazo é o que sobrevive en branco e negro e sen
distinguir cores, así que é el o que leva a información.

**A porta é o que fai que isto non sexa un botón.** `evidencia.py` le o
código da tarxeta e a táboa `OUTRAS`, e comproba tres cousas: que cada
bloque declara peza, que esa peza existe na folla, e que resolve a algunha
fonte de verdade. Unha peza inventada é peor ca ningunha, porque o caixón
ábrese baleiro e parece que a fonte non existe.

Compróbase **no código e non na pantalla**: un bloque que hoxe non sae en
ningunha ficha tamén ten que declarar de onde vén, e o día que saia xa
estará ben.

E `evidencia-test.mjs` comproba o outro lado, premendo: que o botón se
pinta, que abre, que o que sae ten nome e ligazón, e que a clase leva trazo
e non só cor. As dúas fan falta: un bloque pode declarar a peza perfecta e
non pintar o botón, e daquela a fonte segue sen ser alcanzable.
