/**
 * A tarxeta que se ve cando alguén pega a ligazón nun chat ou nunha rede.
 *
 * ## Por que se debuxa e non se captura
 *
 * Unha captura do atlas reducida a 1200 por 630 e vista nunha lista de
 * conversas é unha mancha gris. O mapa está feito para explorarse: ten
 * paneis, escala, lentes e letra pequena, e nada diso sobrevive ao tamaño
 * dun selo. Así que a tarxeta se debuxa coas mesmas pezas ca o sitio.
 *
 * ## Por que é un ficheiro e non unha ruta de Next
 *
 * A primeira versión era `app/opengraph-image.tsx` con `next/og`. Non
 * constrúe en Windows: `@vercel/og` fai `join(import.meta.url, "..")` para
 * atopar os seus wasm, e `path.join` sobre un `file:///C:/...` devolve
 * `file:\C:\...`, que xa non é un URL. A construción morre no prerender.
 *
 * Pero aínda que construíse, seguiría sendo peor. Debuxando aquí:
 *
 *   · úsase a xeometría REAL dos 313 concellos, non unha silueta pegada
 *   · úsanse as fontes da casa, que satori non sabe cargar dun `.otf` local
 *   · o resultado é un ficheiro que se pode abrir e mirar antes de subilo
 *   · e non hai nada que se poida romper no servidor
 *
 * ## As cifras non se escriben
 *
 * Lense de `cifras.json`, coma todo o demais. Se mañá hai outro concello,
 * a tarxeta entérase soa. A regra da casa non ten excepción por ser unha
 * imaxe.
 *
 *     node scripts/tarxeta-social.mjs
 *
 * Deixa `apps/web/public/social/tarxeta.png`, que se comparte co repo:
 * unha imaxe social que só existe despois de construír non se ve nas dúas
 * primeiras semanas, que son as que importan.
 */

import { readFileSync, writeFileSync, mkdirSync, statSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(AQUI, "..");
const WEB = join(RAIZ, "apps", "web");
const DATOS = join(WEB, "public", "datos");
const SAIDA = join(WEB, "public", "social", "tarxeta.png");

/* Playwright vive en `apps/web`, non na raíz. */
const esixir = createRequire(pathToFileURL(join(WEB, "package.json")));

/* ── as cores, as mesmas de `packages/core` ─────────────────────────────
   Escríbense aquí porque isto renderiza un HTML solto sen a folla de
   estilos da aplicación. Se algunha muda alá e non aquí, a porta
   `social.py` avísao: le os dous sitios e compáraos. */
const COR = {
  fondo: "#f5f8f8",        // --bg claro
  tinta: "#12161a",        // --ink
  branda: "#5a656e",       // --ink-soft
  fío: "#d3dbdc",          // --hair
  terra: "#ccd7c2",        // --map-land tirado ao verde da lente terra
  verde: "#677a50",        // --lente-terra-forte, o verde do NÓS
  // as tres tintas da voz da casa, de `atlas.css`
  casa1: "#0d0d0d",        // --tinta
  casa2: "#2d6da5",        // --profundo (--c-azul)
  casa3: "#4d4d4d",        // --gal-medido-lousa
};

const ler = (r) => readFileSync(r, "utf-8");
/* A mesma regra que `lib/frases.js`, escrita a man e non deixada ao ICU:
   Node e Chrome non formatan igual o gl-ES nos números de catro cifras,
   así que a mesma cantidade saía «3.785» na tarxeta e «3785» na
   pantalla. Aquí sempre leva punto, que é o que pide `glMil` para unha
   cantidade pegada a unha palabra. */
const gal = (n) => {
  if (Math.abs(Number(n)) < 1000) return String(n);
  return String(n).replace(/\B(?=(\d{3})+$)/g, ".");
};

/* ── 1. a xeometría ────────────────────────────────────────────────────
   Os 313 concellos, debuxados. Non é un adorno: é literalmente o que se
   abre ao premer na ligazón. */
function debuxarGalicia(ancho, alto) {
  const cc = JSON.parse(ler(join(DATOS, "concellos.geojson")));
  const aneis = [];
  for (const ft of cc.features) {
    const x = ft.geometry;
    if (!x) continue;
    const partes = x.type === "Polygon" ? [x.coordinates]
      : x.type === "MultiPolygon" ? x.coordinates : [];
    for (const p of partes) for (const anel of p) aneis.push(anel);
  }

  /* Proxección: equirectangular co paralelo medio de Galicia. A 42,8 graos
     un grao de lonxitude mide 0,73 dun de latitude; sen esa corrección o
     país sae gordo e non se recoñece. */
  let xn = 1e9, xx = -1e9, yn = 1e9, yx = -1e9;
  for (const a of aneis) for (const [lon, lat] of a) {
    if (lon < xn) xn = lon; if (lon > xx) xx = lon;
    if (lat < yn) yn = lat; if (lat > yx) yx = lat;
  }
  const k = Math.cos(((yn + yx) / 2) * Math.PI / 180);
  const anchoº = (xx - xn) * k, altoº = yx - yn;
  const escala = Math.min(ancho / anchoº, alto / altoº);
  const dx = (ancho - anchoº * escala) / 2;
  const dy = (alto - altoº * escala) / 2;
  const px = (lon) => ((lon - xn) * k * escala + dx);
  const py = (lat) => ((yx - lat) * escala + dy);

  /* Ao tamaño dunha miniatura, un vértice cada catro metros non se ve e
     custa medio mega de HTML. Tíranse os que caen a menos de medio píxel
     do anterior: o debuxo é o mesmo e o ficheiro baixa dez veces. */
  const camiños = [];
  for (const anel of aneis) {
    let d = "", ux = null, uy = null, n = 0;
    for (const [lon, lat] of anel) {
      const X = px(lon), Y = py(lat);
      if (ux !== null && Math.abs(X - ux) < 0.5 && Math.abs(Y - uy) < 0.5) continue;
      d += `${n++ === 0 ? "M" : "L"}${X.toFixed(1)} ${Y.toFixed(1)}`;
      ux = X; uy = Y;
    }
    if (n > 2) camiños.push(d + "Z");
  }
  return camiños;
}

/* ── 2. a páxina ───────────────────────────────────────────────────────
   As cifras, do dato. As tres escóllense porque contan a escala sen ter
   que explicala: un país, as súas parroquias e o nome de cada cousa. */
function paxina() {
  const c = JSON.parse(ler(join(DATOS, "cifras.json")));
  const camiños = debuxarGalicia(432, 444);
  /* Todo vai dentro do HTML en base64. A páxina píntase con `setContent`,
     que a serve como `about:blank`: dende alí un `file:///` non é un
     recurso do mesmo sitio e o navegador nin o pide. Metelo dentro non é
     unha optimización, é a única maneira de que cargue. */
  const dentro = (r, mime) =>
    `data:${mime};base64,${readFileSync(r).toString("base64")}`;
  const tipo = (n) => dentro(join(WEB, "public", "tipos",
    `GaliciaFutura-0${n}-Regular.otf`), "font/otf");
  const logo = dentro(join(WEB, "public", "simbolos", "logo.svg"),
    "image/svg+xml");
  /* A serifa da casa é Redaction, a letra que Titus Kaphar e Reginald
     Dwayne Betts debuxaron para os expedientes tachados. Cárgase do mesmo
     paquete que carga a aplicación, e non se pon Georgia de reserva: unha
     tarxeta coa letra doutro non é a tarxeta deste sitio, e é mellor que
     falle aquí a que saia publicada así. */
  const serifa = (peso) => dentro(join(WEB, "node_modules", "@fontsource",
    "redaction", "files", `redaction-latin-${peso}-normal.woff2`), "font/woff2");

  /* A voz da casa: tres ficheiros superpostos, cada un cun terzo do
     debuxo de cada letra. Só ten minúsculas, así que o texto vai en
     minúscula, coma en `components/Casa.tsx`. */
  const casa = (t) => {
    const b = String(t).toLowerCase();
    return `<span class="casa"><i class="c1">${b}</i>`
      + `<i class="c2">${b}</i><i class="c3">${b}</i></span>`;
  };

  /* As tres cifras van en serifa e non na voz da casa. Probouse coa voz da
     casa e non se podía ler: a fonte de Costa é modular e o seu 7 confúndese
     cun 9 ao tamaño que queda nunha lista de conversas. Un número que se le
     mal nunha tarxeta é peor ca non poñelo. A voz da casa quédase para o
     enderezo, que non ten cifras. */
  const cifras = [
    [gal(c.concellos), "concellos"],
    [gal(c.parroquias), "parroquias"],
    [gal(c.toponimos), "topónimos"],
  ];

  return `<meta charset="utf-8">
<style>
  @font-face { font-family: casa1; src: url("${tipo(1)}") format("opentype"); }
  @font-face { font-family: casa2; src: url("${tipo(2)}") format("opentype"); }
  @font-face { font-family: casa3; src: url("${tipo(3)}") format("opentype"); }
  @font-face { font-family: Redaction; font-weight: 400;
               src: url("${serifa(400)}") format("woff2"); }
  @font-face { font-family: Redaction; font-weight: 700;
               src: url("${serifa(700)}") format("woff2"); }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { width: 1200px; height: 630px; background: ${COR.fondo};
         overflow: hidden; position: relative;
         font-family: Redaction, Georgia, serif;
         -webkit-font-smoothing: antialiased; }

  /* A franxa verde do bordo: o único adorno. Serve para que a tarxeta se
     recoñeza nunha lista de conversas antes de lerse. */
  .franxa { position: absolute; inset: 0 0 auto 0; height: 8px;
            background: ${COR.verde}; }

  /* Galicia sentada na metade dereita, enteira. Non se corta: a silueta é
     o que fai que alguén recoñeza de que vai isto antes de ler nada, e
     unha Galicia cortada polo bordo dun chat non a recoñece ninguén. */
  .mapa { position: absolute; right: 92px; top: 42px; overflow: visible; }
  /* A sombra vai no grupo das manchas e non no SVG enteiro: se fose no
     SVG, as raias brancas dos lindes tamén a proxectarían e o país
     ensuciaríase por dentro. E overflow visible porque, sen el, o
     navegador recorta a rexión do filtro no bordo do SVG e queda un
     rectángulo pálido arredor de Galicia que se ve perfectamente. */
  .mapa .terra { filter: drop-shadow(0 16px 34px rgba(30,50,40,.20)); }

  .texto { position: absolute; left: 72px; top: 64px; width: 590px;
           height: 368px; display: flex; flex-direction: column;
           justify-content: space-between; }

  .marca { display: flex; align-items: center; gap: 17px; }
  .marca img { width: 78px; height: 84px; object-fit: contain; }
  .rotulo { font-size: 29px; letter-spacing: .105em; color: ${COR.tinta};
            line-height: 1; }
  .rotulo b { color: ${COR.verde}; font-weight: 600; }
  .sub { margin-top: 10px; font-size: 15px; letter-spacing: .015em;
         color: ${COR.branda}; font-family: system-ui, "Segoe UI", sans-serif; }

  h1 { font-size: 55px; line-height: 1.1; font-weight: 400;
       color: ${COR.tinta}; letter-spacing: -.016em; }
  h1 em { font-style: normal; color: ${COR.verde}; }
  .clara { margin-top: 19px; font-size: 20px; line-height: 1.52;
           color: ${COR.branda}; max-width: 570px;
           font-family: system-ui, "Segoe UI", sans-serif; }

  /* O pé colle o ancho enteiro, mapa incluído: é a liña de base da tarxeta
     e é o que sostén a composición. Se só chegase ata a metade, a parte de
     abaixo á dereita quedaría flotando. */
  .pe { position: absolute; left: 72px; right: 72px; bottom: 46px;
        border-top: 1px solid ${COR.fío}; padding-top: 22px;
        display: flex; align-items: flex-end; gap: 26px; }
  .cifra { display: flex; align-items: baseline; gap: 9px; }
  .cifra b { font-weight: 400; font-size: 27px; color: ${COR.tinta};
             letter-spacing: .005em; }
  .cifra span { font-size: 13px; letter-spacing: .13em; text-transform: uppercase;
                color: ${COR.branda};
                font-family: system-ui, "Segoe UI", sans-serif; }
  .punto { width: 4px; height: 4px; border-radius: 4px; background: ${COR.fío};
           margin-bottom: 13px; }
  .sitio { margin-left: auto; }

  /* ## A voz da casa, medida e non suposta

     atlas.css coloca esta letra cunha constante escrita a man: «coa altura
     de liña a un, a liña de base cae a 0,900 em do alto da caixa». Ese 0,900
     sae de dividir o ascendente polo em no ficheiro da fonte. Non é o que
     fai o motor: medido no propio navegador, a tinta desta letra vai de
     0,365 a 0,595 em, non a 0,900. Coa constante suposta o enderezo saía
     vintetrés píxeles por riba das cifras, e víase.

     Así que aquí non se supón nada. O guión de abaixo mide, no propio
     navegador e coa fonte xa cargada, onde cae a liña de base e canto sobe
     a tinta por riba dela, e escribe as dúas proporcións en --casa-r e
     --casa-base. Todo o demais sae delas. Se algún día muda a fonte ou o
     motor, isto entérase; unha constante escrita a man, non. */
  .casa { display: inline-grid; line-height: 1; font-weight: 400;
          font-size: calc(var(--alto) / var(--casa-r));
          height: var(--alto); }
  .casa i { grid-area: 1 / 1; font-style: normal; letter-spacing: 0;
            white-space: pre;
            /* subir a tinta ata que o seu alto coincida co da caixa: así a
               aresta de abaixo da caixa É a liña de base. */
            transform: translateY(calc(var(--alto)
              - var(--casa-base) * var(--alto) / var(--casa-r))); }
  .casa .c1 { font-family: casa1; color: ${COR.casa1}; }
  .casa .c2 { font-family: casa2; color: ${COR.casa2}; }
  .casa .c3 { font-family: casa3; color: ${COR.casa3}; }
  /* En bloque e non en liña: en liña, o navegador coloca a caixa pola liña
     de base do texto que a contén, que é a que acabamos de mover. */
  .sitio .casa { --alto: 17px; display: grid; }
</style>

<div class="franxa"></div>

<svg class="mapa" width="432" height="444" viewBox="0 0 432 444">
  <g class="terra" fill="${COR.terra}">
    ${camiños.map((d) => `<path d="${d}"/>`).join("")}
  </g>
  <g fill="none" stroke="${COR.fondo}" stroke-width="1" stroke-linejoin="round">
    ${camiños.map((d) => `<path d="${d}"/>`).join("")}
  </g>
</svg>

<div class="texto">
  <div class="marca">
    <img src="${logo}" alt="">
    <div>
      <div class="rotulo">ARQUIVO <b>NÓS</b></div>
      <div class="sub">Galicia, lugar por lugar</div>
    </div>
  </div>

  <div>
    <h1>A memoria<br><em>do noso país</em></h1>
    <p class="clara">Un atlas de Galicia lugar por lugar: territorio,
      patrimonio, historia e fala, cada dato coa fonte da que sae.</p>
  </div>
</div>

<div class="pe">
  ${cifras.map(([n, q], i) => (i ? `<div class="punto"></div>` : "")
    + `<div class="cifra"><b>${n}</b><span>${q}</span></div>`).join("")}
  <div class="sitio">${casa("arquivonos.com")}</div>
</div>

<script>
/* Medir en vez de supoñer. Dúas medidas, as dúas co navegador que vai
   pintar isto e coa fonte xa cargada:

   1. onde cae a liña de base dentro dunha caixa de altura de liña un. O
      truco é un inline-block baleiro de alto cero: por regra, a súa
      aresta de abaixo pousa xusto na liña de base.
   2. canto sobe a tinta por riba dela, que o dá o lenzo.

   Con esas dúas, a CSS de arriba coloca a letra soa. */
window.medido = (async () => {
  await document.fonts.ready;

  const probeta = document.createElement("div");
  /* A altura de liña vai DESPOIS do atallo font, que a reinicia a normal.
     Coa orde ao revés a probeta medía nunha caixa de 1,2 em e devolvía
     unha liña de base que non era a desta. */
  probeta.style.cssText = "position:absolute;left:-4000px;top:0;"
    + "font:100px casa1;line-height:1;white-space:pre";
  probeta.innerHTML = "arquivonos.com"
    + '<span id="ras" style="display:inline-block;width:0;height:0"></span>';
  document.body.appendChild(probeta);
  const base = document.getElementById("ras").getBoundingClientRect().top
    - probeta.getBoundingClientRect().top;
  probeta.remove();

  /* O alto real da letra mídese pintándoa e mirando que píxeles se
     manchan. Non vale preguntarllo á fonte: measureText devolve 0,380 em
     para casa1, e o debuxo que se ve mide 0,230. A diferenza é o oco que
     as tres capas deixan por riba, que existe na caixa do glifo e non na
     tinta. Aquí importa a tinta, que é o que se ve. */
  const lenzo = document.createElement("canvas");
  lenzo.width = 900; lenzo.height = 300;
  const cx = lenzo.getContext("2d");
  cx.fillStyle = "#fff"; cx.fillRect(0, 0, 900, 300);
  cx.fillStyle = "#000"; cx.textBaseline = "alphabetic";
  for (const f of ["casa1", "casa2", "casa3"]) {
    cx.font = "100px " + f;
    cx.fillText("arquivonos.com", 10, 200);
  }
  const px = cx.getImageData(0, 0, 900, 300).data;
  let alto = 1e9, baixo = -1;
  for (let y = 0; y < 300; y++) {
    for (let x = 0; x < 900; x++) {
      if (px[(y * 900 + x) * 4] < 200) {
        if (y < alto) alto = y;
        if (y > baixo) baixo = y;
        break;
      }
    }
  }
  /* Debuxouse coa liña de base en 200, así que estas dúas son a distancia
     da tinta a ela. E son as dúas NEGATIVAS: esta letra non pousa na liña
     de base, flota vinte e un centésimos de em por riba. Supoñer que a
     tinta acaba na liña de base era o outro erro, e o que deixaba o
     enderezo once píxeles alto. */
  const tinta = (baixo - alto + 1) / 100;   // o alto da letra, en em
  const pouso = (baixo + 1 - 200) / 100;    // onde acaba a tinta, en em

  const raiz = document.documentElement.style;
  raiz.setProperty("--casa-r", String(tinta));
  raiz.setProperty("--casa-base", String(base / 100 + pouso));

  /* E o pé: as cifras van en serifa, que si deixa sitio para os rabos por
     debaixo da liña de base. Ese oco mídese tamén e báixase o enderezo o
     mesmo, para que as dúas liñas de base coincidan de verdade. */
  const cifra = document.querySelector(".cifra b");
  const r = document.createElement("span");
  r.style.cssText = "display:inline-block;width:0;height:0";
  cifra.appendChild(r);
  const oco = cifra.getBoundingClientRect().bottom
    - r.getBoundingClientRect().top;
  r.remove();
  const sitio = document.querySelector(".sitio");
  sitio.style.marginBottom = oco + "px";

  /* E comprobar que saíu. Despois de mover a caixa, a súa aresta de abaixo
     é onde acaba a tinta do enderezo; a liña de base das cifras xa se
     mediu. Se as dúas non coinciden, algo do de arriba deixou de ser
     certo e é mellor sabelo aquí ca velo publicado. */
  cifra.appendChild(r);
  const liñaCifras = r.getBoundingClientRect().top;
  r.remove();
  const desvío = sitio.querySelector(".casa").getBoundingClientRect().bottom
    - liñaCifras;
  return { base: base / 100, pouso, r: tinta, oco, desvío };
})();
</script>`;
}

/* ── 3. o revelado ─────────────────────────────────────────────────────── */
async function main() {
  const { chromium } = esixir("playwright");
  const navegador = await chromium.launch();
  const folla = await navegador.newPage({
    viewport: { width: 1200, height: 630 },
    // A dous, o texto e as raias saen limpas nas pantallas boas e as
    // redes redúcena elas mesmas. A un, a costa vese serrada.
    deviceScaleFactor: 2,
  });
  await folla.setContent(paxina(), { waitUntil: "networkidle" });
  await folla.evaluate(() => document.fonts.ready);
  const medido = await folla.evaluate(() => window.medido);
  console.log(`  a voz da casa, medida: letra de ${medido.r.toFixed(3)} em, `
    + `liña de base a ${medido.base.toFixed(3)} em do alto da caixa, `
    + `tinta ${(-medido.pouso).toFixed(3)} em por riba dela`);
  if (Math.abs(medido.desvío) > 1) {
    console.log(`  x o enderezo queda a ${medido.desvío.toFixed(1)} px da liña `
      + `de base das cifras. Xuntos ou nada: así vese torto.`);
    await navegador.close();
    return 1;
  }

  /* Que as tres capas da casa cargasen de verdade. Se algunha falla, o
     rótulo sae partido e ninguén o nota ata velo publicado. */
  const fontes = await folla.evaluate(async () => Promise.all([1, 2, 3]
    .map((n) => document.fonts.load(`16px casa${n}`, "arquivonos")
      .then((f) => f.length > 0))));
  if (fontes.some((x) => !x)) {
    console.log(`  x as fontes da casa non cargaron: ${JSON.stringify(fontes)}`);
    await navegador.close();
    return 1;
  }
  /* E que a serifa sexa unha serifa de verdade. O sitio en vivo pide
     Georgia; nun servidor sen ela sairía outra letra e a tarxeta non
     coincidiría co que ve quen preme. */
  const serifa = await folla.evaluate(() =>
    document.fonts.load("16px Redaction", "ARQUIVO NÓS").then((f) => f.length > 0));
  if (!serifa) {
    console.log("  x Redaction non cargou: a tarxeta sairía coa letra doutro");
    await navegador.close();
    return 1;
  }

  if (process.env.MEDIR) {
    console.log(JSON.stringify(await folla.evaluate(() => {
      const r = (q) => { const e = document.querySelector(q);
        const b = e.getBoundingClientRect();
        return { q, top: +b.top.toFixed(1), bottom: +b.bottom.toFixed(1),
                 alto: +b.height.toFixed(1),
                 display: getComputedStyle(e).display }; };
      return [".pe", ".cifra", ".sitio", ".sitio .casa", ".sitio .casa .c1"].map(r);
    }), null, 1));
  }

  mkdirSync(dirname(SAIDA), { recursive: true });
  await folla.screenshot({ path: SAIDA, type: "png" });
  await navegador.close();

  /* O que se debuxou, escrito ao lado. Unha imaxe non se pode ler: se
     mañá hai outro concello e ninguén volve correr isto, a tarxeta segue
     dicindo trescentos trece e nada avisa. Con este ficheiro, a porta
     `social.py` compárao coas cifras de hoxe e avisa. */
  const c = JSON.parse(ler(join(DATOS, "cifras.json")));
  writeFileSync(SAIDA.replace(/[.]png$/, ".json"), JSON.stringify({
    debuxada_con: {
      concellos: c.concellos, parroquias: c.parroquias,
      toponimos: c.toponimos,
    },
    medidas: { ancho: 1200, alto: 630, escala: 2 },
  }, null, 2) + "\n", "utf-8");

  const kb = Math.round(statSync(SAIDA).size / 1024);
  console.log(`  ✓ ${SAIDA.replace(RAIZ + "\\", "").replace(/\\/g, "/")}`
    + `  1200x630 a 2x  ${kb} KB`);
  /* WhatsApp deixa de amosar a vista previa por riba do mega. Ninguén o
     documenta e cando pasa non hai erro: simplemente non se ve nada. */
  if (kb > 900) {
    console.log(`  x ${kb} KB é demasiado: por riba de 900 hai clientes que `
      + `non amosan a vista previa`);
    return 1;
  }
  return 0;
}

process.exit(await main());
