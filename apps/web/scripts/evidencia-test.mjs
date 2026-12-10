/**
 * De calquera afirmación á súa fonte nun clic, e compróbase premendo.
 *
 * `scripts/evidencia.py` xa comproba que cada bloque declara unha peza que
 * resolve a unha fonte. Iso é o código. Isto é a pantalla: que o botón
 * existe, que abre, que o que sae ten nome, autoridade e ligazón, e que a
 * ligazón vai fóra e non a ningures.
 *
 * As dúas fan falta. Un bloque pode declarar a peza perfecta e non pintar o
 * botón, e daquela a fonte segue sen ser alcanzable.
 */
import { chromium } from "playwright";
const BASE = process.env.BASE || "http://localhost:5000";
const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1440, height: 900 } });
const erros = [];
p.on("console", (m) => { if (m.type() === "error") erros.push(m.text().slice(0, 90)); });
await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(2500);
await p.keyboard.press("Control+k");
await p.waitForTimeout(400);
await p.keyboard.type("Lugo");
await p.waitForTimeout(900);
await p.keyboard.press("Enter");
await p.waitForTimeout(3200);

const mal = [];
const botons = await p.locator(".de-onde").count();
console.log(`  ${botons} bloques ensinan «de onde vén»`);
if (botons < 8) mal.push(`só ${botons} botóns, esperábanse polo menos 8`);

await p.locator(".de-onde").first().click();
await p.waitForTimeout(700);

const d = await p.evaluate(() => {
  const c = document.querySelector(".ins-evidencia");
  const abierto = c?.classList.contains("aberto");
  const trazo = document.querySelector(".ev-trazo");
  const est = trazo ? getComputedStyle(trazo) : null;
  return {
    aberto: !!abierto,
    fontes: document.querySelectorAll(".ev").length,
    nome: document.querySelector(".ev h4")?.textContent,
    clase: document.querySelector(".ev-clase span")?.textContent,
    trazo: est ? `${est.borderTopStyle} ${est.borderTopWidth} ${est.borderTopColor}` : null,
    ligazon: document.querySelector(".ev-ligazons a")?.getAttribute("href"),
    licenza: [...document.querySelectorAll(".ev-datos dd")].map((e) => e.textContent)[0],
    nota: document.querySelector(".ev-nota")?.textContent?.trim().slice(0, 60),
  };
});

console.log(`  aberto: ${d.aberto} · ${d.fontes} fonte(s)`);
console.log(`  «${d.nome}»`);
console.log(`  clase: ${d.clase}  ·  trazo: ${d.trazo}`);
console.log(`  licenza: ${d.licenza}`);
console.log(`  ligazón: ${d.ligazon}`);

if (!d.aberto) mal.push("o caixón non se abriu");
if (!d.fontes) mal.push("abriuse baleiro");
if (!d.nome) mal.push("a fonte non ten nome");
if (!d.clase) mal.push("non se di a clase de evidencia");
// O trazo é o que sobrevive sen cor: se non hai bordo, a clase só é cor.
if (!d.trazo || d.trazo.startsWith("none")) mal.push("a clase non leva trazo, só cor");
if (!/^https?:\/\//.test(d.ligazon || "")) mal.push("a ligazón non vai á fonte orixinal");
if (!/alcanzable/.test(d.nota || "")) mal.push("falta a nota de honestidade");
if (erros.length) mal.push(`consola: ${erros[0]}`);

console.log(mal.length ? `\n  x ${mal.join(" · ")}`
  : "\n  ok de afirmación a fonte nun clic, coa clase en cor e trazo");
await nav.close();
process.exit(mal.length ? 1 : 0);
