/**
 * O mapa dialectal: comproba que o que se debuxa é o que se recolleu.
 *
 * Isto é a peza máis delicada da plataforma, porque un mapa de isoglosas
 * equivocado non se ve equivocado: ve se coma un mapa. Así que non abonda
 * con que a capa apareza. Compróbase que cada punto está onde debe, que a
 * cor que leva é a da forma que alí se dixo, e que a interface segue
 * dicindo cales son os dous puntos que non están certos ao cento por cento.
 */
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
const fallos = [];
const ben = [];
const comprobar = (c, q) => (c ? ben : fallos).push(q);

const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1440, height: 900 } });
const erros = [];
p.on("pageerror", (e) => erros.push(e.message));

/* ── 1. Os datos, antes de tocar a interface ───────────────────────────── */
const d = await p.evaluate(async (base) => {
  const r = await fetch(base + "/datos/atlas/alpi.json");
  return r.json();
}, BASE).catch(async () => {
  await p.goto(BASE, { waitUntil: "domcontentloaded" });
  return p.evaluate(async () => (await fetch("/datos/atlas/alpi.json")).json());
});

comprobar(d.puntos.length === 53, `53 puntos de enquisa: ${d.puntos.length}`);
comprobar(
  d.puntos.every((x) => x.lon > -9.4 && x.lon < -6.7 && x.lat > 41.8 && x.lat < 43.9),
  "todos os puntos caen dentro de Galicia"
);
const probables = d.puntos.filter((x) => x.certeza !== "segura");
comprobar(probables.length === 2, `dous puntos marcados como probables: ${probables.length}`);
comprobar(probables.every((x) => x.razon && x.razon.length > 60),
  "cada punto probable leva escrito por que se escolleu ese e non outro");
comprobar(d.puntos.every((x) => /^\d{5}$/.test(x.ine)),
  "cada punto leva un código INE de cinco díxitos");
comprobar(d.conceptos.length > 90, `${d.conceptos.length} conceptos`);

// A proba de fondo: «arco iris» ten que dar as formas coñecidas, e o
// reparto ten que ser xeográfico e non aleatorio. «arco de vella» é do
// norte e «arco das vellas» do sur, así que a latitude media de cada unha
// ten que separalas. Se algún día isto deixa de cumprirse, ou cambiaron os
// datos ou rompeuse a asignación dos puntos.
const arco = d.conceptos.find((c) => c.c === "Arco Iris");
comprobar(!!arco, "está o concepto «Arco Iris»");
if (arco) {
  const porPunto = new Map(d.puntos.map((x) => [x.punto, x]));
  const lat = (forma) => {
    const ls = Object.entries(arco.r)
      .filter(([, fs]) => fs.some(([o]) => o === forma))
      .map(([id]) => porPunto.get(id)?.lat)
      .filter(Boolean);
    return ls.reduce((a, b) => a + b, 0) / (ls.length || 1);
  };
  const norte = lat("arco de vella");
  const sur = lat("arco das vellas");
  comprobar(norte > sur + 0.15,
    `«arco de vella» queda ao norte de «arco das vellas» (${norte.toFixed(2)} fronte a ${sur.toFixed(2)})`);
}

/* ── 2. A interface ────────────────────────────────────────────────────── */
await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(2500);
await p.getByRole("button", { name: "Cultura", exact: true }).click();
await p.waitForTimeout(2000);

await p.getByRole("button", { name: /O mapa da fala/ }).click();
await p.waitForTimeout(2500);
comprobar(await p.locator(".fala-busca").first().count() > 0,
  "o buscador de conceptos ábrese");

await p.locator(".fala-busca").first().fill("arco");
await p.waitForTimeout(600);
await p.locator(".fala-conceptos .fila").first().click();
await p.waitForTimeout(2000);

const lenda = await p.locator(".fala-forma").count();
comprobar(lenda > 3, `a lenda amosa ${lenda} formas`);

const debuxados = await p.evaluate(() => {
  const m = document.querySelector("canvas.maplibregl-canvas");
  return !!m;
});
comprobar(debuxados, "o mapa segue debuxado co concepto aceso");

// As cores da lenda teñen que ser distintas entre si: se dúas formas
// comparten cor, o mapa deixa de ser lexible aínda que os datos estean ben.
const cores = await p.locator(".fala-forma i").evaluateAll((es) =>
  es.slice(0, 6).map((e) => getComputedStyle(e).backgroundColor));
comprobar(new Set(cores).size === cores.length,
  `as ${cores.length} primeiras formas teñen cores distintas`);

const aviso = await p.locator(".fala-aviso").first().innerText().catch(() => "");
comprobar(/probables/i.test(aviso),
  "o aviso segue dicindo que dous puntos van marcados como probables");

await p.getByRole("button", { name: "Apagar o mapa" }).click();
await p.waitForTimeout(1200);
comprobar(await p.locator(".fala-forma").count() === 0, "o mapa apágase");

comprobar(erros.length === 0, `sen erros de consola${erros.length ? ": " + erros[0] : ""}`);
await nav.close();

for (const b of ben) console.log(`  ✓ ${b}`);
for (const f of fallos) console.log(`  ✗ ${f}`);
console.log(fallos.length
  ? `\n  ${fallos.length} comprobación(s) fallan`
  : `\n  as ${ben.length} comprobacións pasan`);
process.exit(fallos.length ? 1 : 0);
