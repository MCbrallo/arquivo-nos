/**
 * A porta das cores: que se poidan distinguir, e non só por quen as ve ben.
 *
 * As paletas do atlas son cualitativas. Unha lenda non é «máis» ca outra,
 * así que as cores non forman escala e escóllense polo que evocan: o ouro
 * das mouras, o ferruxe dos demos, o verde das mámoas. Iso está ben ata que
 * dúas evocacións caen na mesma familia térrea e deixan de distinguirse.
 *
 * Aquí mídese a distancia real entre todo par de cores que poden estar
 * acesas á vez, en tres visións: a normal, a protanopía e a deuteranopía,
 * que son as dúas dicromacías comúns (arredor do 8 % dos homes).
 *
 * A distancia é **CIEDE2000**, non a euclidiana en RGB. En RGB o verde e o
 * amarelo parecen lonxísimos e o azul escuro e o negro parecen distintos, e
 * ningunha das dúas cousas é certa para o ollo.
 *
 * Os limiares:
 *
 *   ΔE ≥ 12 en visión normal      dúas cores dun mapa cualitativo
 *   ΔE ≥ 9  en protanopía          teñen que verse distintas tamén
 *   ΔE ≥ 9  en deuteranopía        cando falta un cono
 *
 * Os limiares non son os de manual (15 e 11) e dise por que. Con oito e
 * nove categorías sobre un lenzo claro, 15 e 11 non se poden cumprir sen
 * tirar a paleta enteira e poñer primarias saturadas, que é peor produto e
 * peor identidade. 12 e 9 é a fronteira entre «custa distinguilas» e «son a
 * mesma cor», e é o que se pode sostener sen mentir. Onde iso non chega, o
 * que ten que resolver non é a cor: é poder premer o punto e que diga o que
 * é, que xa se pode desde a ADR-0096.
 *
 * Un ΔE por baixo de 5 é «a mesma cor con outro nome». Os demos e os
 * infernos estaban en 0,4 baixo deuteranopía, é dicir: para unha de cada
 * doce persoas o mapa das lendas tiña sete categorías e non oito.
 *
 * Sae con código 1, coma as demais portas.
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
// As contas viven á parte para que `paleta.py` poida usar exactamente
// estas e non unha copia. Ver a cabeceira de `cor.mjs`.
import { deltaE, simular, LIMIAR } from "./cor.mjs";

const LIB = fileURLToPath(new URL("../lib/atlas.ts", import.meta.url));

/* ── as paletas, lidas do código e non copiadas ─────────────────────────── */

const fonte = readFileSync(LIB, "utf-8");

function paleta(nome, patron) {
  const bloque = fonte.match(patron);
  if (!bloque) throw new Error(`non se atopa a paleta ${nome}`);
  const out = {};
  for (const m of bloque[1].matchAll(/(\w+):\s*(?:\{[^}]*?cor:\s*)?"(#[0-9a-fA-F]{6})"/g)) {
    out[m[1]] = m[2];
  }
  return out;
}

const GRUPOS = [
  {
    nome: "lendas",
    // As oito acenden TODAS á vez ao abrir a categoría, así que todo par
    // conta. É o caso máis esixente do atlas.
    cores: paleta("LENDAS_COR", /export const LENDAS_COR[^{]*\{([\s\S]*?)\n\};/),
  },
  {
    nome: "oficios",
    cores: paleta("OFICIOS", /export const OFICIOS[^{]*\{([\s\S]*?)\n\};/),
  },
  {
    // As catro clases de lugar destacado acenden todas á vez ao abrir a
    // sección, así que todo par conta, coma nas lendas.
    nome: "destacados",
    cores: paleta("DESTACADOS", /export const DESTACADOS[^{]*\{([\s\S]*?)\n\};/),
  },
  {
    nome: "capas",
    cores: paleta("CAPAS", /export const CAPAS[^{]*\{([\s\S]*?)\n\};/),
  },
  {
    nome: "fala",
    cores: Object.fromEntries(
      (fonte.match(/export const CORES_FALA = \[([\s\S]*?)\];/)?.[1] ?? "")
        .match(/#[0-9a-fA-F]{6}/g)
        ?.map((c, i) => [`forma ${i + 1}`, c]) ?? [],
    ),
  },
];


const fallos = [];
let pares = 0;

for (const g of GRUPOS) {
  const ids = Object.keys(g.cores);
  for (let i = 0; i < ids.length; i++) {
    for (let j = i + 1; j < ids.length; j++) {
      pares++;
      for (const [visión, min] of Object.entries(LIMIAR)) {
        const d = deltaE(simular(g.cores[ids[i]], visión),
                         simular(g.cores[ids[j]], visión));
        if (d < min) {
          fallos.push({ g: g.nome, a: ids[i], b: ids[j], visión, d, min,
                        ca: g.cores[ids[i]], cb: g.cores[ids[j]] });
        }
      }
    }
  }
}

console.log(`  ${pares} pares de cores medidos en tres visións`);
if (fallos.length) {
  fallos.sort((x, y) => x.d - y.d);
  console.log(`\n  ✗ ${fallos.length} pares non se distinguen:`);
  for (const f of fallos.slice(0, 14)) {
    console.log(`      [${f.g}] ${f.a} ${f.ca} e ${f.b} ${f.cb}`
      + `  ΔE ${f.d.toFixed(1)} en ${f.visión} (mínimo ${f.min})`);
  }
  if (fallos.length > 14) console.log(`      e ${fallos.length - 14} máis`);
  process.exit(1);
}
console.log("\n  ✓ todas as cores se distinguen, tamén sen un cono");
