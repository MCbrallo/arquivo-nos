/** Mirar Os Destacados, e comprobar que as fotos cargan de verdade.
 *
 * A comprobación importa: este proxecto xa serviu 1.816 imaxes que amosaban
 * un cadrado gris porque a URL levaba dous signos de interrogación. Que a
 * etiqueta `img` estea no HTML non quere dicir que se vexa nada.
 */
import { chromium } from "playwright";
const BASE = process.env.BASE || "http://localhost:5000";
const SAIDA = process.env.SAIDA || ".";
const nav = await chromium.launch();
const p = await nav.newPage({ viewport: { width: 1440, height: 900 } });
const erros = [];
p.on("console", (m) => { if (m.type() === "error") erros.push(m.text().slice(0, 90)); });
await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(2500);
await p.getByRole("button", { name: "Os Destacados", exact: true }).click();
await p.waitForTimeout(4000);
await p.screenshot({ path: `${SAIDA}/destacados.png` });

const d = await p.evaluate(() => {
  const imgs = [...document.querySelectorAll(".dest img")];
  return {
    filas: document.querySelectorAll(".dest").length,
    grupos: [...document.querySelectorAll(".dest-grupo > .micro")].map((e) => e.textContent),
    imaxes: imgs.length,
    cargadas: imgs.filter((i) => i.complete && i.naturalWidth > 8).length,
    rotas: imgs.filter((i) => i.complete && i.naturalWidth <= 8)
      .slice(0, 3).map((i) => i.src.slice(-70)),
    conta: document.querySelector(".ins-conta")?.textContent,
    capas: document.querySelectorAll(".ins-capa").length,
  };
});
console.log(`  filas: ${d.filas} · imaxes ${d.cargadas}/${d.imaxes} cargadas`);
if (d.rotas.length) console.log("  rotas:", d.rotas);
console.log("  grupos:");
for (const g of d.grupos) console.log(`      ${g}`);
console.log(`  contador: ${d.conta}`);
console.log(`  capas no panel: ${d.capas}`);
console.log(erros.length ? `  x erros de consola: ${erros.slice(0, 3)}`
  : "  ok sen erros de consola");

// As que non cargaron por estar fóra da pantalla non contan: levan
// `loading="lazy"` a propósito. O que non pode haber é unha imaxe que o
// navegador dea por rematada e mida oito píxeles, que é o cadrado gris.
const mal = d.rotas.length > 0;
if (mal) console.log("  x hai imaxes que cargaron e non son imaxes");
else console.log(`  ok as ${d.cargadas} imaxes visibles son imaxes de verdade`);
await nav.close();
process.exit(mal || erros.length || d.filas < 40 ? 1 : 0);
