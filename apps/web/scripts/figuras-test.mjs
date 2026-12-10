/**
 * As figuras da tarxeta: que estean, e que non contradigan o dato.
 *
 * Unha gráfica é máis convincente ca unha cifra, e por iso é máis perigosa:
 * ninguén comproba unha curva. Así que se comproba aquí que o que se debuxa
 * é o que hai, que a cifra do encabezado e a frase de abaixo din o mesmo, e
 * que a poboación que se amosa é a última que se sabe e non a do último
 * censo.
 */
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
const fallos = [];
const ben = [];
const comprobar = (c, q) => (c ? ben : fallos).push(q);

const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1600, height: 1000 } });
const erros = [];
p.on("pageerror", (e) => erros.push(e.message));

await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(4500);

/* ── 1. Os datos ───────────────────────────────────────────────────────── */
const d = await p.evaluate(async () =>
  (await fetch("/datos/figuras/15060.json")).json());

const ultimoPadron = d.poboacion?.padron?.at(-1)?.[0];
comprobar(ultimoPadron >= 2025,
  `o padrón chega a ${ultimoPadron}, non se queda no último censo`);
comprobar(d.poboacion?.censos?.at(0)?.[0] === 1842,
  "a serie censal empeza en 1842");
comprobar(Array.isArray(d.poboacion?.idx_galicia) && d.poboacion.idx_galicia.length > 10,
  "hai serie de Galicia para poder comparar");
comprobar(d.poboacion?.idx?.[0]?.[1] != null,
  "e a do concello, no mesmo índice");

// A trampa que xa se cometeu: dous números distintos do mesmo na tarxeta.
if (d.patrimonio_situado != null) {
  comprobar(d.patrimonio_situado > 0, `${d.patrimonio_situado} bens situables`);
}
if (d.patrimonio_tipos) {
  comprobar(d.patrimonio_tipos.de <= d.patrimonio_tipos.sobre,
    "os clasificados nunca superan o total");
}
if (d.clima) {
  comprobar(d.clima.serie.length > 20,
    `a serie do clima ten ${d.clima.serie.length} anos`);
}

/* ── 2. A tarxeta ──────────────────────────────────────────────────────── */
let aberto = false;
for (const [x, y] of [[700, 470], [780, 560], [640, 530], [820, 600]]) {
  await p.mouse.click(x, y);
  await p.waitForTimeout(2500);
  if (await p.locator(".bloque").count()) { aberto = true; break; }
}
comprobar(aberto, "a tarxeta abre con bloques");
const nome = await p.locator(".ins-dossier h2").innerText();
console.log(`  · probado en ${nome}`);

const bloques = await p.locator(".bloque").count();
comprobar(bloques >= 6, `${bloques} bloques na tarxeta`);
comprobar(await p.locator(".fig svg").count() >= 2,
  `${await p.locator(".fig svg").count()} figuras en SVG`);
comprobar(await p.locator(".barras-nome").count() >= 1, "hai barras con nome");

// Toda figura ten que poder lerse en voz alta.
const senNome = await p.locator(".fig svg, .barras-ano").evaluateAll((es) =>
  es.filter((e) => !e.getAttribute("aria-label")).length);
comprobar(senNome === 0, `todas as figuras teñen texto alternativo (${senNome} sen el)`);

// A cifra grande ten que ser a do padrón, non a do censo.
const anoGran = await p.locator(".pobo .que").innerText();
comprobar(/20(2[3-9]|[3-9]\d)/.test(anoGran),
  `a cifra de portada é recente: «${anoGran.replace(/\n/g, " ")}»`);

// E o encabezado dun bloque non pode dicir un número e a frase outro.
const coherente = await p.evaluate(() => {
  for (const b of document.querySelectorAll(".bloque")) {
    const c = b.querySelector(".bloque-cifra")?.textContent?.replace(/\D/g, "");
    const f = b.querySelector(".bloque-frase")?.textContent ?? "";
    if (!c) continue;
    const primeiro = (f.match(/[\d.]+/) || [])[0]?.replace(/\D/g, "");
    // Se a frase empeza cun número distinto do do encabezado, ten que
    // explicar a diferenza; se non, a tarxeta contradise soa.
    if (primeiro && primeiro !== c && !/dos que|de \d/.test(f)) {
      return b.querySelector(".micro")?.textContent + ": " + c + " fronte a " + primeiro;
    }
  }
  return null;
});
comprobar(coherente === null,
  coherente ? `un bloque contradise: ${coherente}` : "ningún bloque se contradí a si mesmo");

// Os séculos, en romanos.
const fr = (await p.locator(".bloque-frase").allInnerTexts()).join(" ");
comprobar(!/século \d/.test(fr), "os séculos escríbense en romanos");

comprobar(erros.length === 0, `sen erros de consola${erros.length ? ": " + erros[0] : ""}`);
await nav.close();

for (const b of ben) console.log(`  ✓ ${b}`);
for (const f of fallos) console.log(`  ✗ ${f}`);
console.log(fallos.length
  ? `\n  ${fallos.length} comprobación(s) fallan`
  : `\n  as ${ben.length} comprobacións pasan`);
process.exit(fallos.length ? 1 : 0);
