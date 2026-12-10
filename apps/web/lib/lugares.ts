import "server-only";
import { readFileSync } from "node:fs";
import { join } from "node:path";

/**
 * O que se sabe dun concello, lido no servidor.
 *
 * ## Por que existe
 *
 * Ata hoxe todo o arquivo era **unha** páxina. O lugar ía no URL
 * (`?lugar=15078`) e resolvíao o navegador, así que para calquera buscador
 * o sitio tiña unha soa entrada, sen contido, cun mapa que non sabe ler.
 * Trescentos trece concellos con dato detrás, e ningún alcanzable.
 *
 * Isto le eses datos durante a construción e devólveos xa resoltos, para
 * que cada concello teña unha páxina de verdade, servida en HTML.
 *
 * ## O que NON fai
 *
 * Non inventa contido. Cada cifra desta páxina é a mesma que amosa o atlas,
 * do mesmo ficheiro, e leva a mesma fonte. Non se escribe nada para os
 * buscadores: faise que o que xa hai se poida atopar.
 *
 * E o baleiro dise. `cobertura.json` distingue dúas cousas que se parecen
 * moito e non son iguais: **buscouse aquí e non hai nada** e **aínda non se
 * mirou aquí**. Un cero do segundo tipo lido como do primeiro é unha
 * mentira, e é a máis fácil de contar sen querer.
 */

const DATOS = join(process.cwd(), "public", "datos");
const ler = <T,>(...r: string[]): T =>
  JSON.parse(readFileSync(join(DATOS, ...r), "utf-8")) as T;

type Entrada = { uri: string; tipo: string; ine?: string; n: string;
                 contexto?: string };

export type Estado = "hai" | "baleiro" | "sen_colleitar";
export type Fila = {
  chave: string; etiqueta: string; n: number; estado: Estado; nota?: string;
};

export type Lugar = {
  ine: string;
  n: string;
  provincia: string;
  parroquias: number;
  /** A cousa máis rara que se pode dicir deste lugar con dato detrás. */
  destaque: string | null;
  /** O último ano do padrón, e cantos eran. */
  hoxe: { ano: number; xente: number } | null;
  /** O maior censo da serie longa, e o ano en que se fixo. */
  maiorCenso: { ano: number; xente: number } | null;
  /** Ata onde chega a serie censal longa, que empeza en 1842. */
  censoDende: number | null;
  /** Que hai aquí, fonte por fonte, e en que estado está cada unha. */
  cobertura: Fila[];
};

/** Os 313, para xerar as rutas e para o índice. */
export function osConcellos(): { ine: string; n: string; provincia: string }[] {
  return ler<Entrada[]>("indice.json")
    .filter((e) => e.tipo === "concello" && e.ine)
    .map((e) => ({ ine: e.ine!, n: e.n, provincia: e.contexto ?? "" }))
    .sort((a, b) => a.n.localeCompare(b.n, "gl"));
}

export function oLugar(ine: string): Lugar | null {
  const cabeceira = osConcellos().find((c) => c.ine === ine);
  if (!cabeceira) return null;

  const pob = ler<{ series: Record<string, [number, number][]> }>("poboacion.json");
  const serie = pob.series[ine] ?? [];
  const hoxe = serie.length
    ? { ano: serie[serie.length - 1][0], xente: serie[serie.length - 1][1] }
    : null;
  /* ## O máximo NON se saca do padrón
     O padrón empeza en 1981, e en boa parte de Galicia a xente marchou
     antes. Coller o máximo desa serie e escribir «nunca houbo aquí máis
     xente» sería falso en centos de concellos: houbo, e moita, e é o feito
     máis importante que se pode contar dun lugar galego.
     Así que o máximo lese da serie censal, que empeza en 1842. As dúas
     cifras compáranse, que é o que fai todo o mundo, pero non son do mesmo
     reconto e por iso a páxina dío en voz alta.
     Serie canónica: poboación de dereito; onde falta, a de feito. É a mesma
     regra que declara `censos.json`.

     ## E 1842 non conta

     O censo de 1842 non contou persoas: contou **veciños**, que daquela
     significaba fogares, e a cifra de poboación obtívose multiplicando. O
     dato ensínao só: en Lugo e Ourense a poboación de 1842 é exactamente os
     fogares por cinco nos 95 concellos onde as dúas cifras están, e na
     Coruña é por 4,756, que é un coeficiente provincial.

     Un número que sae dunha multiplicación non pode sosterse como «o maior
     censo». En dez concellos 1842 é o ano máis alto de toda a serie, e
     nesos dez a frase enteira colgaría dun coeficiente do século XIX.
     Así que se salta, e a serie que se ofrece empeza no primeiro reconto de
     verdade. O punto segue no dato e na gráfica do atlas, marcado; o que non
     se fai é construír unha afirmación con el.

     Que ano é NON se escribe aquí. Decídeo `scripts/censo.py` e viaxa no
     dato, en `atlas/demografia.json`. Escribilo nas dúas partes sería a
     terceira copia da mesma regra, e as copias desvíanse. */
  const estimados = new Set(
    ler<{ estimados?: number[] }>("atlas", "demografia.json").estimados ?? []);
  const censos = ler<{ series: Record<string, { anos: number[];
    feito: (number | null)[]; dereito: (number | null)[] }> }>("censos.json");
  const cs = censos.series[ine];
  let maiorCenso: { ano: number; xente: number } | null = null;
  let censoDende: number | null = null;
  if (cs) {
    cs.anos.forEach((ano, i) => {
      if (estimados.has(ano)) return;
      const v = cs.dereito[i] ?? cs.feito[i];
      if (v == null) return;
      if (censoDende === null) censoDende = ano;
      if (!maiorCenso || v > maiorCenso.xente) maiorCenso = { ano, xente: v };
    });
  }

  const dest = ler<{ por_concello: Record<string, { frase: string }> }>(
    "destaques.json");

  const cob = ler<{
    fontes: Record<string, { etiqueta: string; nota?: string }>;
    por_concello: Record<string, Record<string, { n: number; estado: Estado }>>;
  }>("cobertura.json");
  const meu = cob.por_concello[ine] ?? {};
  const cobertura: Fila[] = Object.entries(meu)
    .map(([chave, v]) => ({
      chave, n: v.n, estado: v.estado,
      etiqueta: cob.fontes[chave]?.etiqueta ?? chave,
      nota: cob.fontes[chave]?.nota,
    }))
    /* Primeiro o que hai, e de máis a menos. Unha lista que empeza por
       trece ceros dá a impresión de que aquí non hai nada, e hai. */
    .sort((a, b) => (a.estado === b.estado ? b.n - a.n
      : a.estado === "hai" ? -1 : b.estado === "hai" ? 1 : 0));

  const parr = ler<{ features: unknown[] }>("parroquias", `${ine}.geojson`);

  return {
    ...cabeceira,
    parroquias: parr.features.length,
    destaque: dest.por_concello[ine]?.frase ?? null,
    hoxe,
    maiorCenso,
    censoDende,
    cobertura,
  };
}

/** As fontes que sostén esta páxina, coas cadeas que esixe cada unha. */
export function asFontes() {
  const pob = ler<{ fonte: string; url: string; aviso: string }>("poboacion.json");
  const cen = ler<{ fonte: string; url: string; atribucion: string }>("censos.json");
  return [
    { que: "Poboación", quen: pob.fonte, url: pob.url, aviso: pob.aviso },
    { que: "Serie censal", quen: cen.fonte, url: cen.url, aviso: cen.atribucion },
  ];
}

export const gl = (n: number) => n.toLocaleString("gl-ES");

/**
 * «de» máis un nome que empeza por artigo contráese: **da Coruña**, non «de
 * A Coruña». É a única das catro provincias que leva artigo, e é tamén a
 * que máis concellos ten, así que o erro sairía en case unha de cada tres
 * páxinas.
 *
 * Non se resolve mirando se a primeira letra é maiúscula: resólvese mirando
 * se o nome empeza polo artigo, que é o que causa a contracción. Vale igual
 * para «O Barco» ou «A Estrada» se algún día fai falla.
 */
export function daDe(nome: string): string {
  if (nome.startsWith("A ")) return `da ${nome.slice(2)}`;
  if (nome.startsWith("O ")) return `do ${nome.slice(2)}`;
  if (nome.startsWith("As ")) return `das ${nome.slice(3)}`;
  if (nome.startsWith("Os ")) return `dos ${nome.slice(3)}`;
  return `de ${nome}`;
}
