/**
 * Percorre as seis categorías do atlas e escoita se algo rompe.
 *
 * É a porta máis barata que hai: abre cada categoría, comproba que o mapa
 * segue debuxado e que o panel abriu, e recolle todo erro de consola e
 * toda resposta 400 ou peor. Non xulga o aspecto; só di se algo se rompeu
 * ao pasar por alí.
 *
 * Antes navegaba a `/?l=<lente>` cos nomes da interface vella. Esa URL xa
 * non selecciona nada: cargaba seis veces a mesma pantalla inicial e nunca
 * chegaba a abrir un panel, así que non podía ver romper case nada.
 */
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
const CATEGORIAS = [
  ["terra", "A Nosa Terra"],
  ["historia", "A Nosa Historia"],
  ["cultura", "Cultura"],
  ["gastro", "Gastronomía"],
  ["lendas", "Lendas"],
  ["xente", "A Nosa Xente"],
];

const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
const erros = new Map();
p.on("pageerror", (e) => erros.set("JS: " + e.message.slice(0, 70), 1));
p.on("console", (m) => {
  if (m.type() === "error") erros.set(m.text().slice(0, 70), 1);
});
p.on("response", (r) => {
  if (r.status() >= 400 && !r.url().includes("wikimedia")) {
    erros.set("HTTP " + r.status() + " " + new URL(r.url()).pathname.slice(0, 45), 1);
  }
});

await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(3000);

for (const [id, etiqueta] of CATEGORIAS) {
  // Agora terra tamén ten panel, así que tamén se preme. Antes era o valor
  // que a categoría tomaba cando NON había panel, e por iso as súas sete
  // capas acabaran flotando por fóra de calquera panel.
  await p.getByRole("button", { name: etiqueta, exact: true }).click();
  await p.waitForTimeout(3500);
  const canvas = await p.evaluate(() => !!document.querySelector("canvas"));
  const panel = await p.locator(".ins-dossier.aberto .panel").count();
  // O reconto vive no pé desde a refactura do armazón. Este selector xa
  // apuntou dúas veces a un sitio que xa non existía e devolveu «—» sen que
  // nada fallase: unha proba que non atopa o que busca e segue adiante non
  // é unha proba, é un adorno. Por iso esixe un díxito.
  // O reconto vive no contador da marca desde a pantalla insignia. Este
  // selector xa cambiou tres veces: cada vez que se moveu, devolveu cadea
  // baleira sen que nada fallase, ata que se lle esixiu un díxito.
  const conta = await p.locator(".ins-conta b").innerText().catch(() => "");
  if (!/\d/.test(conta)) erros.set(`o contador non dá cifra en ${id}`, 1);
  console.log(
    `  ${id.padEnd(9)} canvas:${canvas ? "si" : "NON"} ` +
      `panel:${panel ? "aberto" : "PECHADO"} ` +
      `contador:${conta}`
  );
  if (!canvas) erros.set(`o mapa desapareceu en ${id}`, 1);
  if (!panel) erros.set(`o panel non abriu en ${id}`, 1);
}

console.log("\nincidencias:", erros.size ? [...erros.keys()] : "ningunha");
await b.close();
process.exit(erros.size ? 1 : 0);
