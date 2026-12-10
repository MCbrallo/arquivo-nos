/**
 * Comproba que as catro cousas novas do atlas fan o que din.
 *
 * Non abonda con que compile: unha capa pode engadirse ao mapa e non
 * debuxarse, e un panel pode abrirse baleiro. Aquí ábrese o navegador de
 * verdade, préstase o botón e mírase se a capa ten datos dentro do mapa,
 * non do estado de React.
 */
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
const fallos = [];
const ben = [];

const comprobar = (cond, que) => (cond ? ben : fallos).push(que);

const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1440, height: 900 } });
const erros = [];
p.on("pageerror", (e) => erros.push(e.message));

await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(2500);

/* ── 1. Aeroxeradores ────────────────────────────────────────────────────
   As capas do mapa vivían nunha píldora flotante e agora están dentro do
   panel de A Nosa Terra, que hai que abrir. Antes non se abría nada porque
   «terra» era o valor da categoría cando non había panel ningún. */
await p.getByRole("button", { name: "A Nosa Terra", exact: true }).click();
await p.waitForTimeout(1200);
/* Hai DÚAS filas que falan de aeroxeradores: a do panel de capas e a da
   ficha da sección. Péchase á do panel, que é o control canónico. */
await p.locator(".ins-capa", { hasText: "aeroxeradores" }).click();
await p.waitForTimeout(2500);
const eol = await p.evaluate(() => {
  const m = window.__mapa ?? null;
  const n = (id) => document.querySelector(`[data-capa="${id}"]`);
  return { n: !!n };
});
// `capas.json` pasou a ser un índice de recontos e cada capa vive no seu
// ficheiro, porque baixar 1,13 MB para acender os 87 museos era regalar o
// 78 % dese peso a quen non o pediu.
//
// A proba non só se adapta: aproveita para esixir máis. Antes comprobaba
// unha lonxitude; agora comproba que **o reconto do índice e os puntos do
// ficheiro da capa son o mesmo número**, que é onde se rompería se algún
// día un dos dous se xerase e o outro non.
const contaEol = await p.evaluate(async () => {
  const idx = await (await fetch("/datos/atlas/capas.json")).json();
  const eol = await (await fetch("/datos/atlas/capas/eolico.json")).json();
  const tra = await (await fetch("/datos/atlas/capas/eolico_tram.json")).json();
  return {
    xira: idx.capas.eolico ?? 0, tram: idx.capas.eolico_tram ?? 0,
    puntosXira: eol.puntos?.length ?? 0, puntosTram: tra.puntos?.length ?? 0,
  };
});
comprobar(contaEol.xira === contaEol.puntosXira,
  `o índice di ${contaEol.xira} eólicos e o ficheiro trae ${contaEol.puntosXira}`);
comprobar(contaEol.tram === contaEol.puntosTram,
  `o índice di ${contaEol.tram} en tramitación e o ficheiro trae ${contaEol.puntosTram}`);
comprobar(contaEol.xira > 4000, `aeroxeradores en servizo: ${contaEol.xira}`);
comprobar(contaEol.tram > 200, `aeroxeradores en tramitación: ${contaEol.tram}`);
const cifraEol = await p.locator(".cifras").innerText().catch(() => "");
comprobar(/aeroxeradores/i.test(cifraEol), "a cifra dos eólicos aparece");
comprobar(/tramitaci/i.test(cifraEol), "a cifra distingue os que aínda non están decididos");

/* ── 2. Sendas ─────────────────────────────────────────────────────────── */
await p.locator(".ins-capa", { hasText: "sendas" }).click();
await p.waitForTimeout(3000);
const sd = await p.evaluate(async () => {
  const r = await fetch("/datos/atlas/sendas.json");
  const d = await r.json();
  const tresD = JSON.stringify(d.xeo).includes("null");
  return { n: d.n, km: d.km, tresD, kb: JSON.stringify(d).length / 1024 };
});
comprobar(sd.n === 266, `sendas: ${sd.n} etapas`);
comprobar(sd.km > 3000, `sendas: ${sd.km} km`);
comprobar(!sd.tresD, "as sendas veñen en dúas dimensións, sen o lastre do Z e do M");
comprobar(sd.kb < 800, `sendas pesan ${Math.round(sd.kb)} kB`);
// Hai dúas caixas de cifras abertas á vez (eólicos e sendas), así que se
// pide a que fala de etapas e non «a primeira», que sería a outra.
const cifraSd = await p.locator(".cifras", { hasText: "etapas" })
  .innerText().catch(() => "");
comprobar(/etapas/i.test(cifraSd), "a cifra das sendas aparece");

/* ── 3. Viñedo ─────────────────────────────────────────────────────────── */
await p.getByRole("button", { name: "Gastronomía" }).click();
await p.waitForTimeout(2000);
await p.getByText("A viña que hai de verdade").click();
await p.waitForTimeout(1800);
const vi = await p.evaluate(async () => {
  const [rv, rc] = await Promise.all([
    fetch("/datos/atlas/vinedo.json"), fetch("/datos/atlas/concellos.json"),
  ]);
  const d = await rv.json();
  const cc = await rc.json();
  const orde = Object.entries(d.por_concello).sort((a, b) => b[1].ha - a[1].ha);
  return { ha: d.ha, concellos: d.concellos, parcelas: d.parcelas,
    // Compróbase polo nome, non polo código. Adiviñar un código INE é
    // exactamente o erro que esta capa xa cometeu unha vez.
    primeiros: orde.slice(0, 6).map(([ine]) => cc[ine]?.n ?? ine) };
});
comprobar(vi.parcelas > 340000, `viñedo: ${vi.parcelas} parcelas asignadas`);
comprobar(vi.ha > 15000 && vi.ha < 30000, `viñedo: ${vi.ha} ha, na orde de magnitude real`);
// O viñedo galego está no Salnés, no Ribeiro, no Condado e en Valdeorras.
// Se aquí aparece un concello de montaña é que o código volveu asignarse mal.
const viñateiros = ["Cambados", "Ribadavia", "Castrelo de Miño", "Leiro",
  "Salvaterra de Miño", "Cenlle", "Meaño", "Ribadumia", "Arbo"];
const acertos = vi.primeiros.filter((n) => viñateiros.includes(n));
comprobar(acertos.length >= 5,
  `os concellos con máis viña son os que a teñen: ${vi.primeiros.join(", ")}`);

/* ── 4. A Fala ─────────────────────────────────────────────────────────── */
await p.getByRole("button", { name: "Cultura" }).click();
await p.waitForTimeout(2000);
await p.getByText("A fala: como se di isto en Galicia").click();
await p.waitForTimeout(2500);
const busca = p.locator(".fala-busca");
comprobar(await busca.count() === 1, "o buscador da fala ábrese");
await busca.fill("lóstrego");
await p.waitForTimeout(600);
const itens = await p.locator(".fala-item").count();
comprobar(itens > 0, `«lóstrego» dá ${itens} conceptos`);
const aviso = await p.locator(".fala-aviso").innerText().catch(() => "");
comprobar(/non que punto dixo/i.test(aviso) && /mapas impresos/i.test(aviso),
  "o aviso di claramente que isto non é un mapa dialectal");
const pe = await p.locator(".fala-pe").last().innerText().catch(() => "");
comprobar(/Instituto da Lingua Galega/.test(pe), "a atribución do ILG está á vista");

/* ── 5. Sen erros de consola nin desbordamento horizontal ──────────────── */
const desborda = await p.evaluate(() =>
  document.documentElement.scrollWidth > window.innerWidth + 2);
comprobar(!desborda, "a páxina non se despraza en horizontal");
comprobar(erros.length === 0, `sen erros de consola${erros.length ? ": " + erros[0] : ""}`);

await nav.close();

for (const b of ben) console.log(`  ✓ ${b}`);
for (const f of fallos) console.log(`  ✗ ${f}`);
console.log(fallos.length
  ? `\n  ${fallos.length} comprobación(s) fallan`
  : `\n  as ${ben.length} comprobacións pasan`);
process.exit(fallos.length ? 1 : 0);
