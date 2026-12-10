/**
 * Porta: xera todas as frases dos 313 concellos e leas buscando o que unha
 * frase non pode dicir.
 *
 * Esta porta existe porque as anteriores non chegaban. `figuras-auditoria`
 * comproba que **os datos** cadran coa fonte, e cadraban: as 313 pasaban.
 * Pero o defecto non estaba no dato senón na **redacción do dato**, e iso
 * non o miraba ninguén. Así saíron á luz de unha en unha, mirando a páxina:
 *
 *     «1 hectáreas queimadas. O peor ano foi 2021, con 0.»
 *     «1 retratos de época e 20 imaxes de hoxe» (e abría unha soa cousa)
 *     «hoxe Pastoriza está en 36,9 e Galicia en 137,4»
 *     «A máis antiga é do século 18»
 *
 * Todas eran o mesmo tipo de fallo. Agora as frases viven en `lib/frases.js`
 * e compróbanse aquí, as 313 de golpe, contra unha lista de defectos que
 * unha frase non pode ter.
 */
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  OUTRAS, cantidade, fraseEscrito, fraseLume, fraseNatureza, fraseOral,
  frasePatrimonio, frasePersoas, frasePoboacion, reconto,
} from "../lib/frases.js";

// En Windows unha ruta absoluta non é un URL válido para o cargador de
// módulos, así que se resolve desde a URL deste ficheiro.
const AQUI = fileURLToPath(new URL(".", import.meta.url));
const DATOS = join(AQUI, "..", "public", "datos");

const ler = (p) => JSON.parse(readFileSync(p, "utf-8"));
const concellos = ler(join(DATOS, "atlas", "concellos.json"));

/**
 * O que unha frase non pode dicir. Cada regra naceu dun fallo real.
 */
const REGRAS = [
  { nome: "plural cun", re: /(?<![\d,.])1 (?!de\b)[a-zá-ú]+s\b/,
    por: "«1 hectáreas», «1 retratos»: un cun plural" },
  { nome: "cero prometido", re: /\bcon 0\.|,\s*0 [a-zá-ú]+s?\b|\b0 hectáreas\b/,
    por: "unha cantidade que se anuncia e resulta ser cero" },
  { nome: "século en cifras", re: /século \d/,
    por: "os séculos escríbense en romanos" },
  { nome: "índice cru", re: /está en \d+[,.]\d/,
    por: "linguaxe de índice, que non significa nada para quen le" },
  { nome: "oco sen encher", re: /undefined|NaN|\[object|null/,
    por: "un dato que non chegou e imprimiuse igual" },
  { nome: "espazo dobre", re: /\s{2,}/, por: "espazos de máis" },
  { nome: "coma solta", re: /\s,|,,|\.\./, por: "puntuación rota" },
  { nome: "frase baleira", re: /^$/, por: "frase sen contido" },
  { nome: "número pegado", re: /\d[a-zA-Z]{2}/, por: "cifra pegada a unha palabra" },
  // «ningunha hectárea queimadas». O sufixo do participio decidíase
  // comparando co número cru, e hai tres formas de dicir singular que non
  // son o un: «ningunha», «menos dunha décima de» e «1». Trece concellos
  // publicaban a frase mal e esta porta remataba en verde, porque ningunha
  // regra miraba se o adxectivo concordaba co substantivo que ten diante.
  { nome: "concordancia rota",
    re: /(ningunha|ningún|unha|1|décima de) [a-zá-úñ]+ [a-zá-úñ]+s/,
    por: "un singular seguido dun adxectivo en plural" },
];

const fallos = [];
const mostras = new Map();
let xeradas = 0;

for (const f of readdirSync(join(DATOS, "figuras"))) {
  const ine = f.replace(".json", "");
  const fg = ler(join(DATOS, "figuras", f));
  const dat = concellos[ine];
  if (!dat) continue;
  const nome = dat.n;

  const frases = [
    ["poboación", frasePoboacion(fg.poboacion ?? {}, nome)],
    ["patrimonio", frasePatrimonio(fg, dat.pat)],
    ["persoas", frasePersoas(fg, dat.per)],
    ["escrito", fraseEscrito(fg, dat)],
    ["natureza", fraseNatureza(fg.natureza)],
  ];
  if (fg.lume) frases.push(["lume", fraseLume(fg.lume)]);
  if (dat.orl) {
    frases.push(["oral", fraseOral(dat.orl, "neste concello polo Museo do Pobo Galego")]);
  }
  // As doce frases da táboa OUTRAS. Vivían dentro de Atlas.tsx e por iso
  // esta porta nunca as viu: son as que escriben «pombais», «bens»,
  // «pezas dixitalizadas», «retratos»… e dúas delas non tiñan forma
  // singular. Próbanse co reconto real de cada concello, e ademais co un,
  // que é onde rompen.
  const detalle = ler(join(DATOS, "detalle", f));
  for (const b of OUTRAS) {
    const n = detalle?.[b.chave]?.n;
    if (n) frases.push([`outras:${b.chave}`, b.frase(n, dat, detalle?.[b.chave])]);
    frases.push([`outras:${b.chave}:un`, b.frase(1, dat, detalle?.[b.chave])]);
    // e a forma sen reconto, que é a que aparece nos vinte e dous ambiguos
    frases.push([`outras:${b.chave}:sen`, b.frase(0, dat, { sen_reconto: "x" })]);
  }

  for (const [que, texto] of frases) {
    if (!texto) continue;          // ausencia lexítima: non hai dato
    xeradas++;
    for (const r of REGRAS) {
      if (r.re.test(texto)) {
        fallos.push({ nome, ine, que, regra: r.nome, por: r.por, texto });
        if (!mostras.has(r.nome)) mostras.set(r.nome, `${nome}: ${texto}`);
      }
    }
    // Coherencia interna: unha parte non pode ser maior ca o todo. Agrúpase
    // por unidade, porque a primeira versión comparaba incendios con
    // hectáreas e acusaba a 127 concellos de algo que non pasaba.
    const porUnidade = new Map();
    for (const m of texto.matchAll(/([\d.,]+)\s*(hectárea|incendio|ben|persoa)/g)) {
      const v = parseFloat(m[1].replace(/\.(?=\d{3}\b)/g, "").replace(",", "."));
      if (!Number.isFinite(v)) continue;
      (porUnidade.get(m[2]) ?? porUnidade.set(m[2], []).get(m[2])).push(v);
    }
    for (const [un, vs] of porUnidade) {
      if (vs.length >= 2 && vs.slice(1).some((x) => x > vs[0] * 1.001)) {
        fallos.push({ nome, ine, que, regra: "unha parte maior ca o todo",
          por: `en ${un}: a primeira cifra é o total e algunha posterior supérao`,
          texto });
        break;
      }
    }
  }
}

/* ── as funcións de cantidade, contra os casos que xa fallaron ─────────── */
const CASOS = [
  [() => cantidade(0, "hectárea"), /^ningunha/],
  [() => cantidade(0.02, "hectárea"), /décima/],
  [() => cantidade(0.3, "hectárea"), /^0,3 hectáreas$/],
  [() => cantidade(1, "hectárea"), /^1 hectárea$/],
  [() => cantidade(1.2, "hectárea"), /^1,2 hectáreas$/],
  [() => cantidade(2.2, "hectárea"), /^2,2 hectáreas$/],
  [() => cantidade(150, "hectárea"), /^150 hectáreas$/],
  [() => reconto(1, "incendio"), /^1 incendio$/],
  [() => reconto(17, "incendio"), /^17 incendios$/],
];
for (const [fn, esperado] of CASOS) {
  const r = fn();
  if (!esperado.test(r)) {
    fallos.push({ nome: "(unidade)", ine: "-", que: "cantidade",
      regra: "unidade mal escrita", por: `esperábase ${esperado}`, texto: r });
  }
}

console.log(`  ${xeradas.toLocaleString("gl-ES")} frases xeradas en ${
  readdirSync(join(DATOS, "figuras")).length} concellos`);

if (fallos.length) {
  const porRegra = new Map();
  for (const f of fallos) porRegra.set(f.regra, (porRegra.get(f.regra) ?? 0) + 1);
  console.log(`\n  ✗ ${fallos.length} frase(s) con defectos:\n`);
  for (const [r, n] of [...porRegra].sort((a, b) => b[1] - a[1])) {
    console.log(`    ${String(n).padStart(5)} · ${r}`);
    const m = fallos.find((f) => f.regra === r);
    console.log(`            ${m.por}`);
    console.log(`            ex. ${m.nome}: «${m.texto.slice(0, 110)}»`);
  }
  process.exit(1);
}
console.log("\n  ✓ ningunha frase di o que unha frase non pode dicir");
