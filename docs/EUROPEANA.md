# Europeana: como dar de alta a clave e que desbloquea exactamente

Todo o que aquí se afirma sobre cantidades está medido hoxe contra a API real
(29 de xullo de 2026). O único que **non** puiden comprobar é a páxina de
alta: `pro.europeana.eu` devólveme HTTP 403, probablemente por protección
antibot. Desde un navegador normal ábrese sen problema.

---

## 1. Por que isto importa máis que calquera outra alta

Galiciana —a biblioteca dixital de Galicia— **veta o raspado
automático** no seu `robots.txt`.
Non se raspa, e non hai matiz posible.

Pero Galiciana **si publica en Europeana**, e Europeana ten unha API pensada
para ser consultada. É a mesma xogada que xa se fixo con Hispana: acceso
legal, pola porta, ao que non se pode coller pola rendija.

E é bastante máis do que temos:

| | rexistros |
|---|---|
| Galiciana: Digital Library of Galicia | **336.061** |
| Galiciana. Arquivo Dixital de Galicia | **234.326** |
| **Total de Galiciana en Europeana** | **570.387** |
| Biblioteca Virtual de Prensa Histórica | 46.145 |
| Repositorio Minerva (USC) | 352 |
| Museo de Belas Artes da Coruña | 205 |
| Biblioteca Nacional de España | 997 |

Fronte aos **343.159** que temos hoxe por Hispana. E o *Arquivo Dixital de
Galicia* é unha colección distinta da biblioteca: 234.326 rexistros que agora
mesmo non entran por ningunha vía.

---

## 2. O matiz que hai que ter claro antes de ilusionarse

Non todo o que hai en Galicia é reutilizable. Repartición real dos 570.387:

| Dereitos | Rexistros | Podemos? |
|---|---|---|
| **Public Domain Mark 1.0** | **257.197** | **Si, todo** |
| CC BY-NC-ND 4.0 | 298.507 | **Non.** O «non comercial» é o mesmo motivo polo que se rexeitou Open-Meteo e a capa da Xunta (ADR-0043, ADR-0045). Ser coherente custa aquí 298.507 rexistros. |
| In Copyright | 14.683 | Non |

**Onde está entón o valor?** En dúas cousas:

1. **Os 257.197 en dominio público** son aproveitables enteiros: portadas,
   fotografías, mapas, prensa. Son máis do que temos hoxe de calquera fonte
   histórica.
2. **Os metadatos de Europeana son CC0**, e citar unha peza e ligar a ela non
   depende dos dereitos da peza. Igual ca con Zenodo (ADR-0048), pódense
   indexar os 570.387 como **referencias** —título, data, institución,
   ligazón— sen reproducir ningunha imaxe con dereitos.

Así que a clave desbloquea: **570.387 referencias** e **257.197 obxectos
utilizables**.

---

## 3. Estado: RESOLTO o 2026-07-30

Europeana contestou que **primeiro hai que usar unha clave PERSOAL**: só
conceden a de proxecto cando ven actividade rexistrada. Non é un rexeitamento,
é a orde correcta, e ademais a persoal abonda de sobra: a súa cabeceira
declara `ratelimit-policy: "personal";q=100000;w=3600`, cen mil peticións por
hora, e este conector fai **313**.

**A clave vive en `EUROPEANA_KEY`, nunca no repositorio.** Para executalo:

```bash
EUROPEANA_KEY=<a-túa-clave> arquivo-nos memoria europeana
```

Cando o proxecto leve tempo funcionando, pedir a de proxecto será trámite:
xa haberá o uso rexistrado que botaban en falta.

---

## 3-bis. Como se dá de alta (por se fai falla outra)

1. Vai a **<https://pro.europeana.eu/page/get-api>**.
2. Cubre o formulario. Piden nome, correo e unha descrición do proxecto.
   Serve algo así:

   > Arquivo Nós, plataforma aberta de memoria territorial de Galicia.
   > Indexamos metadatos por concello para que calquera poida ver que fondos
   > documentais existen sobre o seu lugar, ligando sempre á peza orixinal na
   > institución que a custodia. Non se reproducen obxectos con dereitos.

3. A clave chega por correo. É gratuíta e inmediata.
4. Pásama e engádoa como variable de contorno (**nunca no repositorio**:
   xa houbo unha filtración de chave nun proxecto anterior).

Non fai falla pedir permiso a ninguén máis: a clave dá acceso ao que as
institucións xa decidiron publicar alí.

---

## 4. Que farei eu coa clave

Un conector `europeana.py` co mesmo criterio que os demais:

- Consulta por concello **acoutada a España** (`COUNTRY:Spain`), porque
  «Galicia» sen acoutar trae a Galitzia polaca e ucraína — o mesmo problema
  que xa apareceu en OpenAlex e en Internet Archive.
- Reparte por concello coa mesma cautela ca os mapas antigos e Zenodo:
  descartando os nomes ambiguos medindo, non a ollo.
- Guarda o campo de **dereitos peza a peza**, e a ficha amosa distinto o que
  se pode ver aquí do que só se pode consultar na institución. Un fondo
  NC-ND non se agocha: dise que existe e onde está.
- Non baixa ningún obxecto: só metadatos e ligazóns.

Estimación honesta: a colleita son ~570.000 rexistros en páxinas de 100, é
dicir unhas 5.700 peticións. Cun ritmo educado, unhas dúas horas. O conector
será reanudable, coma o de Hispana e o de GBIF, e o manifesto dirá se quedou
completa.

---

## 5. O que NON resolve

Europeana non trae:

- o **arquivo oral** do Museo do Pobo Galego (APOI): non está aí;
- o inventario cidadán de **patrimoniogalego.net**;
- **Nomes e Voces** nin as fichas da CRMH;
- as zonas de produción das **denominacións de orixe**.

Iso segue dependendo de correos.
