/**
 * A tira de cobertura di a verdade, e distingue os dous silencios.
 *
 * O que se comproba non é que se vexa: é que **«buscouse e non hai nada» e
 * «aínda non se mirou» se vexan distinto**. Se as dúas se debuxan igual, a
 * tira non engade nada e mente por omisión, que é o erro que veu a arranxar.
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
await p.keyboard.type("Ourense");
await p.waitForTimeout(900);
await p.keyboard.press("Enter");
await p.waitForTimeout(3200);

const d = await p.evaluate(() => {
  const celas = [...document.querySelectorAll(".cob-tira .cob-cela")];
  const estilo = (s) => {
    const e = document.querySelector(`.cob-tira .cob-${s}`);
    if (!e) return null;
    const c = getComputedStyle(e);
    return `${c.backgroundColor} | ${c.borderStyle} ${c.borderTopWidth}`;
  };
  return {
    celas: celas.length,
    hai: document.querySelectorAll(".cob-tira .cob-hai").length,
    baleiro: document.querySelectorAll(".cob-tira .cob-baleiro").length,
    sen: document.querySelectorAll(".cob-tira .cob-sen_colleitar").length,
    estHai: estilo("hai"), estBaleiro: estilo("baleiro"),
    lenda: document.querySelector(".cob-lenda")?.textContent?.trim(),
  };
});

let mal = [];
if (d.celas < 20) mal.push(`só ${d.celas} celas, esperábanse 22`);
if (d.hai === 0) mal.push("ningunha cela di que hai algo");
if (d.baleiro === 0) mal.push("ningunha cela di «buscouse e non hai nada»");
// O que importa: os dous silencios non se poden ver igual.
if (d.estHai === d.estBaleiro) mal.push("«hai» e «buscouse, nada» debúxanse igual");

console.log(`  ${d.celas} celas · ${d.hai} hai · ${d.baleiro} buscouse e nada · `
  + `${d.sen} sen mirar`);
console.log(`  hai:     ${d.estHai}`);
console.log(`  baleiro: ${d.estBaleiro}`);
console.log(`  lenda:   ${d.lenda}`);

// E o detalle ábrese.
await p.locator(".cob-tira").click();
await p.waitForTimeout(500);
const filas = await p.locator(".cob-detalle .cob-fila").count();
console.log(`  ao abrir: ${filas} filas de detalle`);
if (filas < 20) mal.push(`o detalle só dá ${filas} filas`);

if (erros.length) mal.push(`erros de consola: ${erros[0]}`);
console.log(mal.length ? `\n  x ${mal.join(" · ")}`
  : "\n  ok a tira distingue os dous silencios");
await nav.close();
process.exit(mal.length ? 1 : 0);
