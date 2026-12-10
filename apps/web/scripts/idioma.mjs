/**
 * A porta do idioma: nin raias, nin castelanismos de teclado, nin plurais
 * de parénteses.
 *
 * A norma do proxecto é vella e clara: **na copia non se usan raias**, nin
 * a longa nin a media. Non é unha manía tipográfica. É que a raia longa
 * convida a meter incisos, e un inciso nun texto que explica un dato adoita
 * ser a maneira de non decidir como se di. Cando se quita a raia, a frase
 * ou se parte en dúas ou se escribe ben.
 *
 * Levábase a man, e a man non chega: había raias no título da páxina, en
 * corenta e tres liñas de texto de cara ao usuario e no comentario que
 * enunciaba a propia regra.
 *
 * O que se comproba é o **noso** texto: `lib/`, `components/`, `app/` e as
 * frases que xera `lib/frases.js`. O dato colleitado non se toca, que é
 * doutros e cítase como está.
 *
 * Sae con código 1, coma as demais portas.
 */
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, extname } from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = fileURLToPath(new URL(".", import.meta.url));
const WEB = join(AQUI, "..");
const DATOS = join(WEB, "public", "datos");

const REGRAS = [
  { nome: "raia longa", re: /—/, por: "a raia longa non se usa neste proxecto" },
  { nome: "raia media", re: /–/, por: "a raia media tampouco" },
  { nome: "plural de parénteses", re: /\w\(s\)/,
    por: "«gravación(s)» é a maneira de non decidir o plural" },
  { nome: "comiña recta", re: /(?<=[a-záéíóúñ])'(?=[a-záéíóúñ])/i,
    por: "a comiña recta no medio dunha palabra adoita ser un erro de teclado" },
];

/** As cadeas que se lle amosan a alguén, non o código nin os comentarios. */
function cadeas(fonte) {
  const saida = [];
  // Fóra comentarios de bloque e de liña: o que se persegue é o texto que
  // sae por pantalla. (Os comentarios tamén se revisan, pero á parte, e
  // sen facer fallar a porta por unha raia nunha explicación interna.)
  const limpo = fonte
    .replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " "))
    .replace(/\/\/[^\n]*/g, (m) => m.replace(/[^\n]/g, " "));
  const lineas = limpo.split("\n");
  lineas.forEach((l, i) => {
    for (const m of l.matchAll(/"([^"\\]{4,})"|'([^'\\]{4,})'|`([^`\\]{4,})`/g)) {
      const s = m[1] ?? m[2] ?? m[3];
      // Non son texto: rutas, selectores, propiedades de CSS en liña.
      if (/^[\w./#@-]+$/.test(s)) continue;
      if (/^[\w-]+:\s/.test(s) && !/\s/.test(s.slice(0, 8))) continue;
      saida.push({ linea: i + 1, s });
    }
  });
  return saida;
}

function* ficheiros(dir) {
  for (const n of readdirSync(dir)) {
    if (n === "node_modules" || n.startsWith(".")) continue;
    const r = join(dir, n);
    if (statSync(r).isDirectory()) yield* ficheiros(r);
    else if ([".ts", ".tsx", ".js", ".jsx"].includes(extname(n))) yield r;
  }
}

const fallos = [];
let revisadas = 0;

for (const dir of ["lib", "components", "app"]) {
  for (const f of ficheiros(join(WEB, dir))) {
    const rel = f.slice(WEB.length + 1).replace(/\\/g, "/");
    for (const { linea, s } of cadeas(readFileSync(f, "utf-8"))) {
      revisadas++;
      for (const r of REGRAS) {
        if (r.re.test(s)) fallos.push({ onde: `${rel}:${linea}`, s, r });
      }
    }
  }
}

// E as frases que se calculan: non están escritas en ningún ficheiro, así
// que hai que xeralas para poder lelas. Reutilízase o mesmo camiño que a
// porta de frases.
const { OUTRAS, fraseEscrito, fraseLume, fraseNatureza, fraseOral,
        frasePatrimonio, frasePersoas, frasePoboacion } =
  await import("../lib/frases.js");
const ler = (p) => JSON.parse(readFileSync(p, "utf-8"));
const concellos = ler(join(DATOS, "atlas", "concellos.json"));

for (const f of readdirSync(join(DATOS, "figuras"))) {
  const ine = f.replace(".json", "");
  const dat = concellos[ine];
  if (!dat) continue;
  const fg = ler(join(DATOS, "figuras", f));
  const ds = ler(join(DATOS, "detalle", f));
  const xeradas = [
    frasePoboacion(fg.poboacion ?? {}, dat.n),
    frasePatrimonio(fg, dat.pat),
    frasePersoas(fg, dat.per),
    fraseEscrito(fg, dat),
    fraseNatureza(fg.natureza),
    fg.lume ? fraseLume(fg.lume) : "",
    dat.orl ? fraseOral(dat.orl, "neste concello") : "",
    ...OUTRAS.map((b) => (ds?.[b.chave]?.n ? b.frase(ds[b.chave].n, dat) : "")),
  ].filter(Boolean);
  for (const s of xeradas) {
    revisadas++;
    for (const r of REGRAS) {
      if (r.re.test(s)) fallos.push({ onde: `frase de ${dat.n}`, s, r });
    }
  }
}

/* ── E o dato que chega á pantalla, non só o código ──────────────────────

   Esta porta lía o código e as frases xeradas, e dicía «nin unha raia»
   mentres **trinta e seis dos cincuenta e cinco nomes de fonte levaban unha
   raia longa** e saían tal cal na superficie do rexistro. «Zenodo — repo
   sitorio aberto» estaba na pantalla e a porta daba verde.

   O erro non era da norma: era do alcance. Unha porta que só mira o código
   non protexe do texto que vén no dato, e neste sitio moito do que se le
   ven de aí: nomes de fonte, notas, etiquetas de cobertura.

   Non se revisa todo o servido, que son 59 MB e a maioría son topónimos e
   nomes propios onde un guión pode ser lexítimo. Revísanse os campos que
   se sabe que son PROSA NOSA. */
const CAMPOS_DE_PROSA = new Set([
  "nome", "nota", "nota_metodo", "nota_licenza", "nota_arqueoloxia",
  "nota_risco", "nota_conta", "nota_relevancia", "etiqueta", "que",
  "titulo", "razon", "por_que", "aviso", "intro", "autoridade",
]);

function* prosaDe(v, chave) {
  if (typeof v === "string") {
    if (CAMPOS_DE_PROSA.has(chave)) yield { chave, s: v };
    return;
  }
  if (Array.isArray(v)) { for (const x of v) yield* prosaDe(x, chave); return; }
  if (v && typeof v === "object") {
    for (const [k, x] of Object.entries(v)) yield* prosaDe(x, k);
  }
}

for (const nome of ["rexistro.json", "historia.json", "o-que-xa-non-esta.json",
                    "estado-patrimonio.json", "patrimoniogalego.json",
                    "destaques.json", "cobertura.json"]) {
  let dat;
  try { dat = ler(join(DATOS, nome)); } catch { continue; }
  for (const { chave, s } of prosaDe(dat, null)) {
    revisadas++;
    for (const r of REGRAS) {
      if (r.re.test(s)) fallos.push({ onde: `${nome} · ${chave}`, s, r });
    }
  }
}

console.log(`  ${revisadas.toLocaleString("gl-ES")} cadeas de texto revisadas`);
if (fallos.length) {
  const vistas = new Set();
  console.log(`\n  ✗ ${fallos.length} incumpren a norma do idioma:`);
  for (const x of fallos) {
    const k = x.r.nome + x.onde;
    if (vistas.has(k)) continue;
    vistas.add(k);
    console.log(`      ${x.onde}  [${x.r.nome}] ${x.r.por}`);
    console.log(`         «${x.s.slice(0, 96)}»`);
  }
  process.exit(1);
}
console.log("\n  ✓ nin unha raia, e todos os plurais decididos");
