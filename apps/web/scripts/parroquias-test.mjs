/**
 * A ficha parroquial: comproba que se ve, e que non se pisa.
 *
 * A parroquia é a unidade coa que a xente de aquí di de onde é, así que
 * esta lista é a parte da tarxeta que máis se vai ler. Os 3.785 dossiers
 * levaban meses xerándose sen que ninguén os vise.
 *
 * A comprobación do solapamento non é decorativa: a primeira versión usaba
 * a clase `.cifras`, que xa existía como caixa flotante en `position:
 * absolute`, e as filas debuxábanse unhas enriba doutras. Foi a segunda
 * colisión de nome despois de `.conta`, así que queda medida.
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

await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
await p.waitForTimeout(4000);

// Ábrese unha tarxeta premendo no mapa, que é como o fai a xente. Próbanse
// varios puntos porque nin todos caen dentro nin todos caen en terra.
let aberta = false;
for (const [x, y] of [[620, 420], [700, 500], [560, 480], [660, 620]]) {
  await p.mouse.click(x, y);
  await p.waitForTimeout(2600);
  if (await p.locator(".parroquia").count()) { aberta = true; break; }
}
comprobar(aberta, "premer no mapa abre a tarxeta dun concello coas súas parroquias");

const n = await p.locator(".parroquia").count();
comprobar(n > 0, `${n} parroquias na tarxeta`);

const resumo = await p.locator(".parroquia .resumo").first().innerText().catch(() => "");
comprobar(/aldea/.test(resumo), `cada parroquia di canto ten: «${resumo}»`);
comprobar(!/\b1 (aldeas|bens)\b/.test(resumo),
  "os plurais están ben escritos (un ben, non «1 bens»)");

// O fallo que houbo: filas en position absolute pisándose entre si.
const disposicion = await p.evaluate(() => {
  const bs = [...document.querySelectorAll(".parroquia > button")];
  const r = bs.map((e) => e.getBoundingClientRect());
  let solapan = 0;
  for (let i = 1; i < r.length; i++) if (r[i].top < r[i - 1].bottom - 1) solapan++;
  const absolutas = bs.filter((e) =>
    [...e.children].some((c) => getComputedStyle(c).position === "absolute")).length;
  return { solapan, absolutas, altura: Math.round(r[0]?.height ?? 0) };
});
comprobar(disposicion.solapan === 0,
  `ningunha fila pisa a seguinte (${disposicion.solapan} solapamentos)`);
comprobar(disposicion.absolutas === 0,
  "ningún anaco da fila quedou en position absolute por colisión de clase");
comprobar(disposicion.altura >= 40,
  `a fila ten alto para as súas dúas liñas (${disposicion.altura} px)`);

await p.locator(".parroquia > button").first().click();
await p.waitForTimeout(900);
const aldeas = await p.locator(".parroquia.aberta .aldeas").innerText().catch(() => "");
comprobar(aldeas.length > 10, `ao abrir amosa as aldeas: «${aldeas.slice(0, 60)}…»`);
comprobar(
  await p.locator(".parroquia.aberta").getAttribute("class").then((c) => c.includes("aberta")),
  "a parroquia aberta márcase"
);
const expandido = await p.locator(".parroquia > button[aria-expanded='true']").count();
comprobar(expandido === 1, "o estado de aberta dise tamén con aria-expanded");

await p.locator(".parroquia > button").first().click();
await p.waitForTimeout(700);
comprobar(await p.locator(".parroquia .aldeas").count() === 0, "e péchase");

comprobar(erros.length === 0, `sen erros de consola${erros.length ? ": " + erros[0] : ""}`);
await nav.close();

for (const b of ben) console.log(`  ✓ ${b}`);
for (const f of fallos) console.log(`  ✗ ${f}`);
console.log(fallos.length
  ? `\n  ${fallos.length} comprobación(s) fallan`
  : `\n  as ${ben.length} comprobacións pasan`);
process.exit(fallos.length ? 1 : 0);
