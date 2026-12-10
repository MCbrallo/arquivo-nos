/**
 * Cada bloque da tarxeta ten que poder abrirse, e levar á súa fonte.
 *
 * A tarxeta dicía «Persoas con biografía: 4» e non había maneira de saber
 * quen eran. Unha cifra que non se pode abrir é unha cifra que hai que
 * crer. Isto comproba que a lista se abre, que o que sae está ligado ao
 * documento de orixe, e que a da represión segue sen dar nomes.
 *
 * Escrito contra a tarxeta de bloques. A versión anterior buscaba
 * `.datos .lina`, que era a lista de oito filas iguais que había antes de
 * que a tarxeta se reorganizase.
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

/** Os títulos dos bloques que teñen lista, e nesa orde.
 *
 * Compárase en minúsculas: as maiúsculas do título póñeas o CSS con
 * `text-transform`, así que `textContent` devolve o texto tal e como se
 * escribiu e non tal e como se ve. */
const lerBloques = () => p.locator(".bloque").evaluateAll((es) => es.map((e) => ({
  titulo: (e.querySelector(".micro")?.textContent ?? "").trim().toLowerCase(),
  cifra: e.querySelector(".bloque-cifra")?.textContent?.replace(/\D/g, "") ?? null,
  temLista: !!e.querySelector(".ver-lista"),
})));

// Búscase un concello que teña os catro bloques que se van comprobar: non
// todos teñen de todo, e unha proba que se queda co primeiro que atopa
// acaba comprobando cousas distintas cada vez que se executa.
const QUERO = ["a xente", "o que quedou escrito", "a represión", "o que aquí se conserva"];
let bloques = [];
let aberto = false;

/* Búscase polo nome, non premendo unhas coordenadas.
 *
 * Isto era unha lista de oito puntos da pantalla, e xa levaba un comentario
 * dicindo que se axustaran para o rail. O rail desapareceu, o mapa pasou a
 * ocupar de bordo a bordo, e os oito puntos caeron noutros concellos: a
 * proba acabou en Guntín, que non ten bloque do DOG, e acusou de rotas tres
 * cousas que funcionan.
 *
 * **Unhas coordenadas non son unha proba: son unha aposta a que a
 * composición non cambie.** E a composición cambia, que é para o que
 * está o deseño. Buscar polo nome comproba sempre o mesmo concello, e se
 * algún día non se atopa, iso tamén é un fallo que hai que ver.
 */
for (const nome of ["Lugo", "Santiago de Compostela", "Ourense"]) {
  await p.keyboard.press("Control+k");
  await p.waitForTimeout(400);
  await p.keyboard.type(nome);
  await p.waitForTimeout(900);
  await p.keyboard.press("Enter");
  await p.waitForTimeout(3000);
  if (!(await p.locator(".bloque").count())) continue;
  aberto = true;
  bloques = await lerBloques();
  if (QUERO.every((q) => bloques.some((b) => b.titulo.startsWith(q)))) break;
}
comprobar(aberto, "a tarxeta dun concello ábrese ao premer no mapa");
console.log(`  · probado en ${await p.locator(".ins-dossier h2").innerText()}`);
comprobar(bloques.length >= 6, `${bloques.length} bloques`);

/** Abre a lista do bloque cuxo título empeza por `nome`. */
async function abrir(nome) {
  const i = bloques.findIndex((b) => b.titulo.startsWith(nome.toLowerCase()) && b.temLista);
  if (i < 0) return null;
  const bloque = p.locator(".bloque").nth(i);
  await bloque.locator(".ver-lista").click();
  await p.waitForTimeout(900);
  const r = {
    itens: await bloque.locator(".detalle-fila li").count(),
    ligazons: await bloque.locator(".detalle-fila li a").count(),
    primeiro: await bloque.locator(".detalle-fila li").first().innerText().catch(() => ""),
    href: await bloque.locator(".detalle-fila li a").first().getAttribute("href").catch(() => null),
    expandido: await bloque.locator(".ver-lista[aria-expanded='true']").count(),
    nota: await bloque.locator(".aviso-detalle").innerText().catch(() => ""),
    resumo: await bloque.locator(".resumo-rep").innerText().catch(() => ""),
    textos: await bloque.locator(".detalle-fila li").allInnerTexts(),
  };
  await bloque.locator(".ver-lista").click();   // déixase pechado
  await p.waitForTimeout(400);
  return r;
}

const per = await abrir("a xente");
comprobar(per && per.itens > 0, `as persoas ábrense: ${per?.itens} nomes`);
comprobar(per && per.ligazons === per.itens, "cada persoa liga á súa ficha de Wikidata");
comprobar(/wikidata\.org/.test(per?.href ?? ""), `e a ligazón vai a Wikidata`);
comprobar(per?.expandido === 1, "o estado de aberta dise con aria-expanded");

const esc = await abrir("o que quedou escrito");
comprobar(esc && esc.itens > 0, `o DOG ábrese: ${esc?.itens} disposicións`);
comprobar(/xunta\.gal/.test(esc?.href ?? ""), "e cada unha leva ao DOG");
comprobar(/\d{2}\/\d{2}\/\d{4}/.test(esc?.primeiro ?? ""),
  "coa data en formato lexible e non AAAAMMDD");

const pat = await abrir("o que aquí se conserva");
comprobar(pat && pat.itens > 0, `o patrimonio ábrese: ${pat?.itens} bens`);

// A liña que non se pode cruzar: a represión ábrese, pero sen nomes.
const rep = await abrir("a represión");
if (rep) {
  comprobar(/persoa/.test(rep.resumo), `a represión dá o reconto: «${rep.resumo}»`);
  comprobar(rep.textos.every((x) => /caso/.test(x)),
    "e só tipos de feito, non nomes de persoa");
  comprobar(/Non se publican os nomes/.test(rep.nota), "e explica por que non os dá");
  comprobar(!/\b1 casos\b/.test(rep.textos.join(" ")) && !/\b1 persoas\b/.test(rep.resumo),
    "cos plurais ben escritos");
} else {
  fallos.push("non se atopou ningún concello cunha cifra de represión que abrir");
}

comprobar(erros.length === 0, `sen erros de consola${erros.length ? ": " + erros[0] : ""}`);
await nav.close();

for (const b of ben) console.log(`  ✓ ${b}`);
for (const f of fallos) console.log(`  ✗ ${f}`);
console.log(fallos.length
  ? `\n  ${fallos.length} comprobación(s) fallan`
  : `\n  as ${ben.length} comprobacións pasan`);
process.exit(fallos.length ? 1 : 0);
