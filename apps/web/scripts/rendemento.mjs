/**
 * Sonda de rendemento (§24).
 *
 * A regra é literal: "nunca descargar datasets completos ao
 * navegador". `public/datos/` pesa 165 MB. A pregunta que este guión
 * responde é canto diso chega de verdade ao usuario ao abrir cada lente,
 * e canto tarda o mapa en estar quieto.
 *
 * Mídese o que se transfire, non o que se declara: cada resposta pésase
 * co seu corpo real, e sepáranse os datos propios (/datos/) das teselas
 * (que van á rede allea e non contan como descarga de dataset).
 *
 * Uso:  node scripts/rendemento.mjs
 */

import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
/* As seis categorías do atlas. Antes eran os nomes das lentes vellas e a
   porta ía a `/?l=<lente>`, unha URL que xa non selecciona nada: medía seis
   veces a mesma carga inicial. Agora a primeira medida é a carga en frío e
   as outras cinco miden o que custa abrir cada categoría, que é o que
   importa cando o que se garda son ficheiros de medio mega. */
const CATEGORIAS = [
  ["terra", "A Nosa Terra"],
  ["historia", "A Nosa Historia"],
  ["cultura", "Cultura"],
  ["gastro", "Gastronomía"],
  ["lendas", "Lendas"],
  ["xente", "A Nosa Xente"],
];

// Dous teitos, non un, porque son dúas cousas distintas. A primeira carga
// págaa todo o mundo sen pedila; o que engade unha lente págao quen a abre
// a propósito. Un só número mesturaba as dúas e daba por fallo o que non o é.
/** Teito da carga común a todas as lentes, en bytes TRANSFERIDOS. */
const TEITO_BASE_KB = 700;
/** Teito do que engade abrir unha lente concreta, por riba da base. */
const TEITO_LENTE_KB = 700;
/** Ningunha resposta soa debería ser un dataset enteiro, xa comprimida. */
const TEITO_RESPOSTA_KB = 700;

const kb = (b) => Math.round(b / 1024);
const navegador = await chromium.launch();
let fallos = 0;
let base = null;

for (const [lente, etiqueta] of CATEGORIAS) {
  const contexto = await navegador.newContext({ viewport: { width: 1440, height: 900 } });
  const paxina = await contexto.newPage();

  const t0 = Date.now();
  await paxina.goto(BASE, { waitUntil: "domcontentloaded" });
  // Agarda ao sinal do propio atlas, non ao lenzo nin á rede. O lenzo de
  // MapLibre existe antes de que se dispare o seu `load`, que é onde se
  // piden os concellos, as etiquetas e os camiños: medindo contra o lenzo,
  // a carga base daba 105 kB e seis peticións cando a real son 406 kB e
  // nove. Optimizar contra a cifra equivocada leva a decisións erradas, e
  // aquí a cifra equivocada era a metade da verdadeira.
  await paxina.waitForFunction(() => window.__atlasListo === true,
    { timeout: 40000 });
  await paxina.waitForLoadState("networkidle", { timeout: 40000 }).catch(() => {});
  if (lente !== "terra") {
    /* A lista de lentes vive detrás das tres raias desde a ronda doce, e
       esta sonda seguía a premer o botón como se estivese sempre á vista.
       Levaba caendo con TimeoutError, igual ca a de accesibilidade: dúas
       probas apagadas polo mesmo motivo e ningunha o dicía. */
    if (!(await paxina.locator(".ins-lentes").count())) {
      await paxina.locator(".ins-lente-actual").click();
      await paxina.waitForTimeout(600);
    }
    await paxina.getByRole("button", { name: etiqueta, exact: true }).click();
    await paxina.waitForLoadState("networkidle", { timeout: 40000 }).catch(() => {});
    await paxina.waitForTimeout(1200);
  }
  const ms = Date.now() - t0;

  // O peso mídese coa Resource Timing API, non co corpo da resposta: o
  // corpo vén xa descomprimido e daba 4,4 MB onde a rede movía 1,2 MB.
  // Optimizar contra a cifra equivocada leva a decisións equivocadas.
  const recursos = await paxina.evaluate(() =>
    performance.getEntriesByType("resource").map((e) => ({
      url: e.name,
      bytes: e.transferSize,
      cru: e.decodedBodySize,
      tipo: e.initiatorType,
    }))
  );
  const propios = recursos.filter((r) => r.url.includes("/datos/"));
  const teselas = recursos.filter((r) => /\/api\/tesela|gibs|tile/i.test(r.url));
  const codigo = recursos.filter((r) => r.tipo === "script" || r.tipo === "link");
  const datosKb = kb(propios.reduce((a, r) => a + r.bytes, 0));
  const cruKb = kb(propios.reduce((a, r) => a + r.cru, 0));
  const maior = [...propios].sort((a, b) => b.bytes - a.bytes)[0];

  // TERRA é a lente por defecto: o que carga ela é a base que paga todo o
  // mundo. O resto compárase contra esa base.
  if (lente === "terra") base = datosKb;
  const extra = base === null ? 0 : datosKb - base;
  const excede =
    lente === "terra" ? datosKb > TEITO_BASE_KB : extra > TEITO_LENTE_KB;
  const gordo = maior && kb(maior.bytes) > TEITO_RESPOSTA_KB;
  if (excede || gordo) fallos++;

  console.log(
    `  ${lente.padEnd(8)} datos:${String(datosKb).padStart(4)} kB transferidos (${cruKb} kB sen comprimir) en ${String(propios.length).padStart(3)} peticións · ` +
      `código:${String(kb(codigo.reduce((a, r) => a + r.bytes, 0))).padStart(4)} kB · ` +
      `teselas:${String(teselas.length).padStart(3)} · mapa listo en ${(ms / 1000).toFixed(1)} s` +
      (lente === "terra" ? "   ← base" : `   (+${extra} kB sobre a base)`) +
      (excede ? "   ✗ EXCEDE" : "")
  );
  if (maior) {
    console.log(
      `           maior resposta: ${kb(maior.bytes)} kB  ${maior.url.split("/datos/")[1] ?? maior.url}` +
        (gordo ? "   ✗ DATASET ENTEIRO" : "")
    );
  }

  await contexto.close();
}

// Comprobación explícita: os índices pesados NON poden vir na primeira carga.
const contexto = await navegador.newContext({ viewport: { width: 1440, height: 900 } });
const paxina = await contexto.newPage();
const pedidos = [];
paxina.on("request", (r) => pedidos.push(r.url()));
await paxina.goto(`${BASE}/?l=terra`, { waitUntil: "networkidle" });
await paxina.waitForTimeout(3000);

const preguizosos = [
  ["entidades-indice.json", "índice de 36.190 entidades (2,2 MB)"],
  ["toponimia/", "microtoponimia por concello"],
  ["patrimonio/", "patrimonio por concello"],
  ["persoas/", "persoas por concello"],
];
console.log("\n  Carga preguiceira (o que NON debe vir sen pedilo):");
for (const [frag, que] of preguizosos) {
  const veu = pedidos.some((u) => u.includes(frag));
  if (veu) fallos++;
  console.log(`    ${veu ? "✗ VEU" : "✓ non veu"}  ${que}`);
}
await contexto.close();

console.log(`\n  ${fallos ? `${fallos} problema(s) de rendemento` : "sen problemas de rendemento"}`);
await navegador.close();
process.exit(fallos ? 1 : 0);
