/**
 * As frases da tarxeta, nun módulo á parte para poder auditalas.
 *
 * Estaban dentro do compoñente, e por iso a única maneira de comprobalas
 * era abrir a páxina e mirar. Así saíron á luz de unha en unha, mirando
 * a páxina: «1 hectáreas queimadas», «o peor ano foi 2021, con
 * 0», «1 retratos». Todas eran o mesmo tipo de fallo e ningunha a colleu
 * ningunha porta, porque as portas comprobaban os **datos** e o defecto
 * estaba na **redacción do dato**.
 *
 * Aquí van soas para que `scripts/frases-auditoria.mjs` poida xeralas todas
 * para os 313 concellos e leas buscando o que non pode dicir unha frase:
 * un plural cun, un cero onde se promete cantidade, unha cifra que
 * contradiga outra da mesma frase.
 *
 * Escríbese en JavaScript e non en TypeScript porque o auditor é un script
 * de Node que corre sen compilar. Os tipos van en JSDoc.
 */

/** Cifras en galego. Ollo: catro díxitos van sen punto (7770, non 7.770). */
export const gl = (n) => Number(n).toLocaleString("gl-ES");

/**
 * A mesma cifra, pero co punto posto sempre.
 *
 * A norma omite o separador nos números de catro cifras, e faino por unha
 * boa razón: eses números adoitan ser anos. O problema é cando NON o son.
 *
 * O titular da superficie das perdas dicía **«1893 aldeas de Galicia non
 * teñen a ninguén»**, e iso lese como o ano 1893 seguido dunha frase. A
 * regra pensada para evitar unha confusión estaba a crear a contraria.
 *
 * Así que hai dous formatadores e non un. `gl` para todo, e este para unha
 * cantidade de catro cifras que vai pegada a palabras que soan a historia.
 * Non se usa por defecto: úsase onde se comprobou que fai falta.
 */
export const glMil = (n) => {
  const v = Math.abs(Number(n));
  if (v < 1000 || v >= 10000) return gl(n);
  return String(Number(n)).replace(/\B(?=(\d{3})+$)/, ".");
};

/**
 * Un ano, dito como se di.
 *
 * Os anos anteriores á era van en negativo no corpus e non se poden
 * ensinar así. Esta función existe porque estaban escritas dúas copias
 * dela en dous compoñentes e o cadro do feito non usaba ningunha: amosaba
 * **«4000 a.C. a −2000»**, coa primeira cifra ben e a segunda en cru, no
 * mesmo rótulo. Unha regra escrita dúas veces é unha regra que un día se
 * aplica a medias.
 */
export const ano = (a) => {
  const n = Number(a);
  if (!Number.isFinite(n)) return "";
  return n < 0 ? `${gl(Math.abs(n))} a.C.` : String(n);
};

/** Un tramo de anos: «4000 a.C. a 2000 a.C.», «1936 a 1975». */
export const tramo = (desde, ata) =>
  ata === undefined || ata === null || ata === "" || Number(ata) === Number(desde)
    ? ano(desde)
    : `${ano(desde)} a ${ano(ata)}`;

/**
 * Unha cantidade coa súa unidade e o seu plural.
 *
 * `Math.round()` sobre valores menores que un daba cero, e así saía «1
 * hectáreas queimadas. O peor ano foi 2021, con 0». Unha cantidade que
 * existe non se pode redondear ata desaparecer: por baixo de dez déixase
 * un decimal, e por baixo de 0,05 dise «menos dunha décima» en vez de
 * mentir cun cero.
 */
export function cantidade(v, un, unPlural) {
  return contia(v, un, unPlural).texto;
}

/**
 * O mesmo, pero dicindo tamén en que número quedou.
 *
 * Fai falla porque a frase segue despois: quen escribe «X queimadas» ten
 * que saber se X quedou en singular. Comparalo co número cru non chega,
 * porque hai tres casos que dan singular e non son o un: «ningunha
 * hectárea», «menos dunha décima de hectárea» e «1 hectárea». Compararen
 * co número cru saía «ningunha hectárea queimadas» en trece concellos, e a
 * porta de frases daba verde porque ningunha das súas regras miraba a
 * concordancia.
 */
export function contia(v, un, unPlural) {
  const p = unPlural ?? un + "s";
  if (v === 0) return { texto: `ningunha ${un}`, plural: false };
  if (v < 0.05) return { texto: `menos dunha décima de ${un}`, plural: false };
  if (v < 10) {
    const t = Number(v.toFixed(1));
    return { texto: `${t.toLocaleString("gl-ES")} ${t === 1 ? un : p}`,
             plural: t !== 1 };
  }
  const t = Math.round(v);
  return { texto: `${gl(t)} ${t === 1 ? un : p}`, plural: t !== 1 };
}

/** Un reconto enteiro co seu plural. */
export function reconto(n, un, unPlural) {
  const p = unPlural ?? un + "s";
  return `${gl(n)} ${n === 1 ? un : p}`;
}

/* ── as frases ─────────────────────────────────────────────────────────── */

/**
 * O concello fronte ao país.
 *
 * Non se di en linguaxe de índice («está en 36,9»), que non lle significa
 * nada a ninguén, senón co que a cifra quere dicir. E dise o ano, porque a
 * comparación faise cos censos e o último é 2021, mentres a cifra de
 * portada da tarxeta é a do padrón de 2025.
 */
export function frasePoboacion(pob, nome) {
  const ult = pob?.idx?.[pob.idx.length - 1];
  const ultG = pob?.idx_galicia?.[pob.idx_galicia.length - 1];
  if (!ult || !ultG) return "";
  const [ano, p] = ult;
  const g = ultG[1];
  const propio = p < 100
    ? `De cada cen veciños que ${nome} tiña en 1900, en ${ano} quedaban ${Math.round(p)}.`
    : `Por cada cen veciños que ${nome} tiña en 1900, en ${ano} había ${Math.round(p)}.`;
  const pais = g < 100
    ? `Galicia enteira tamén baixou, a ${Math.round(g)}.`
    : `Galicia enteira subiu a ${Math.round(g)}.`;
  const xuizo = p > g * 1.15 ? "Aquí aguantouse mellor ca no resto do país."
    : p < g * 0.85 ? "Aquí foi peor ca no resto do país."
    : "Foi máis ou menos coma no resto.";
  return `${propio} ${pais} ${xuizo}`;
}

export function frasePatrimonio(fg, n) {
  if (!n) return "Non hai nada catalogado neste concello. Non quere dicir que non o haxa.";
  const sit = fg?.patrimonio_situado;
  if (sit != null && sit < n) {
    return `${reconto(n, "ben catalogado", "bens catalogados")}, dos que ${gl(sit)} `
      + "se poden situar no mapa: os xacementos arqueolóxicos gárdanse sen "
      + "coordenada para non facilitar o espolio. Onde máis se xuntan os "
      + "situados é aquí.";
  }
  return `${reconto(n, "ben catalogado", "bens catalogados")}. Onde máis se xuntan é aquí.`;
}

/** Os séculos escríbense en romanos, que é como se escriben. */
export function romano(n) {
  const t = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"],
             [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"],
             [5, "V"], [4, "IV"], [1, "I"]];
  let r = "", v = n;
  for (const [x, s] of t) while (v >= x) { r += s; v -= x; }
  return r;
}

export function frasePersoas(fg, n) {
  if (!n) return "Non hai ningunha biografía documentada deste concello.";
  const s = fg?.persoas_seculos;
  const base = reconto(n, "persoa cunha biografía documentada",
                       "persoas cunha biografía documentada");
  if (s?.length === 1) return `${base}, todas nadas no século ${romano(s[0][0])}.`;
  if (s?.length) {
    const máis = s.reduce((m, x) => (x[1] > m[1] ? x : m));
    return `${base}. A máis antiga é do século ${romano(s[0][0])}, e o groso `
      + `naceu no ${romano(máis[0])}.`;
  }
  return `${base}, nadas neste concello.`;
}

/**
 * O que quedou escrito.
 *
 * Dise «nomean este concello» e non «leva N disposicións», porque o que se
 * conta é o que **nomea** o lugar, non o que trata del. En Vigo 1.265 das
 * 1.917 mencións son o nome dentro dun organismo («Área Sanitaria de
 * Vigo», «Departamento Territorial de Vigo»), e iso dise, porque unha
 * cifra que se le como outra cousa é unha cifra mal dada.
 */
export function fraseEscrito(fg, dat) {
  const partes = [];
  const gz = fg?.gazeta_primeira;
  if (gz) {
    partes.push(`A primeira vez que este concello apareceu nun boletín `
      + `oficial foi en ${gz.ano}.`);
  }
  if (dat.dog) {
    partes.push(`Desde 2013, ${reconto(dat.dog, "disposición do DOG nomea",
      "disposicións do DOG nomean")} este lugar.`);
  }
  const org = fg?.dog_organismo;
  if (org && dat.dog && org / dat.dog > 0.2) {
    // «en 1 delas» non se di: dise «nunha delas».
    const onde = org === 1 ? "nunha delas" : `en ${gl(org)} delas`;
    partes.push(`Ollo: ${onde} o nome aparece dentro dun organismo `
      + "(a área sanitaria, o departamento territorial), non do concello.");
  }
  return partes.join(" ") || "Sen mencións oficiais recollidas.";
}

/**
 * O lume.
 *
 * A versión anterior redondeaba as hectáreas a enteiro e escribía «1
 * hectáreas queimadas. O peor ano foi 2021, con 0», que é falso dúas veces:
 * o plural e o cero. Nun concello onde arderon dúas décimas, dise dúas
 * décimas.
 */
export function fraseLume(l) {
  const ha = l.reduce((a, b) => a + b[2], 0);
  const n = l.reduce((a, b) => a + b[1], 0);
  const peor = l.reduce((m, x) => (x[2] > m[2] ? x : m));
  const q = contia(ha, "hectárea");
  const base = `${reconto(n, "incendio rexistrado", "incendios rexistrados")}, `
    + `${q.texto} queimada${q.plural ? "s" : ""}.`;
  // Se todos os anos son iguais ou o peor é insignificante, non se nomea un
  // «peor ano»: dicir que o peor ano queimou dúas décimas é ruído.
  if (l.length < 2 || peor[2] < 0.5) return base;
  return `${base} O ano que máis ardeu foi ${peor[0]}, con ${cantidade(peor[2], "hectárea")}.`;
}

export function fraseNatureza(nat) {
  if (!nat?.obs) return "";
  return `${reconto(nat.obs, "observación de campo rexistrada",
    "observacións de campo rexistradas")} neste concello por quen sae a mirar.`;
}

/**
 * As fontes que non teñen figura propia: un bloque cada unha, coa súa
 * frase, e só se hai algo que amosar.
 *
 * Van nunha táboa e non escritas unha a unha porque son moitas e todas
 * fan o mesmo. A orde é a que ten sentido lendo: primeiro o que se ve
 * andando polo concello, despois o que gardan os arquivos.
 */
/* Cada bloque coa súa peza.
 *
 * `peza` é a chave da folla de fontes, e sen ela o bloque non pode dicir de
 * onde vén. A porta `evidencia.py` non deixa engadir un bloque novo sen
 * declarala: unha cifra á que non se lle pode preguntar a orixe é unha
 * cifra que hai que crer. */
/** «a, b e c». Sen coma antes do «e», que en galego non se pon. */
export function enumerar(xs) {
  const l = xs.filter(Boolean);
  if (l.length <= 1) return l[0] ?? "";
  return `${l.slice(0, -1).join(", ")} e ${l[l.length - 1]}`;
}

export const OUTRAS = [
  {
    /* A frase dicía sempre «pombais, petos de ánimas, foxos de lobo», que
       son os tres tipos máis comúns de Galicia enteira. En Ferrol hai
       quince elementos e son trece baterías de costa e dous faros: nin un
       pombal. Unha frase que nomea o que non está é un erro, non un xeito
       de falar. Agora sae do reconto real, que `detalle-concello.py`
       escribe por concello. */
    chave: "ocultas", peza: "ocultas", titulo: "A Galicia agochada",
    frase: (n, dat, fila) => {
      /* Os tipos veñen do dato xa en plural ou en singular segundo cantos
         haxa: `detalle-concello.py` escolle a etiqueta que corresponde, e
         a de un vén co seu artigo («unha ferrería»). Aquí só se pon o
         número diante do que é máis de un. */
      const t = fila?.tipos;
      const cousas = t?.length
        ? enumerar(t.map(([etiqueta, cantos]) => cantos > 1
          ? `${gl(cantos)} ${etiqueta.toLowerCase()}`
          : etiqueta.toLowerCase()))
        : null;
      // Cando é un só, a etiqueta do tipo non serve: son plurais
      // («Ferrerías e mazos») e quedaría «Ferrerías e mazos: algo que está
      // aí». Cun só elemento dise o seu nome, que é mellor ca calquera
      // categoría.
      if (n === 1) {
        const nome = fila?.itens?.[0]?.t;
        return nome
          ? `${nome}: unha cousa que está aí e non figura en ningunha guía.`
          : "Unha cousa que está aí e non figura en ningunha guía.";
      }
      return cousas
        ? `${gl(n)} cousas que están aí e non figuran en ningunha guía: `
          + `${cousas}.`
        : `${gl(n)} cousas que están aí e non figuran en ningunha guía.`;
    },
  },
  {
    chave: "bic", peza: "bic", titulo: "Bens de Interese Cultural",
    frase: (n) => n === 1
      ? "Un só ben declarado de Interese Cultural, coa súa disposición no DOG."
      : `${gl(n)} bens declarados de Interese Cultural, cada un coa súa `
        + "disposición no DOG.",
  },
  {
    chave: "senlleiras", peza: "senlleiras", titulo: "Árbores senlleiras",
    frase: (n) => n === 1
      ? "Unha árbore protexida polo Decreto 67/2007, coa súa especie e a súa altura."
      : `${gl(n)} árbores protexidas polo Decreto 67/2007, coa súa especie e `
        + "a súa altura.",
  },
  {
    chave: "museos", peza: "museos", titulo: "Museos",
    frase: (n) => n === 1 ? "Un museo no rexistro oficial."
      : `${gl(n)} museos no rexistro oficial.`,
  },
  {
    chave: "lonxas", peza: "lonxas", titulo: "Lonxas",
    frase: (n) => n === 1
      ? "Unha lonxa, coa primeira venda rexistrada desde 2003."
      : `${gl(n)} lonxas, coa primeira venda rexistrada desde 2003.`,
  },
  {
    chave: "eur", peza: "europeana", titulo: "O que gardan os arquivos",
    frase: (n) => `${reconto(n, "peza dixitalizada", "pezas dixitalizadas")} que `
      + "nomean este concello: fotografía, cartelería, prensa e libro antigo.",
  },
  {
    chave: "map", peza: "mapas", titulo: "Mapas antigos deste lugar",
    frase: (n) => n === 1 ? "Un mapa antigo no que aparece este territorio."
      : `${gl(n)} mapas antigos nos que aparece este territorio.`,
  },
  {
    // Cento oito mil mencións colleitadas, tres cousas gardadas por
    // concello (o reconto, o percentil e a lista con ligazón ao PDF do BOE)
    // e ningunha delas na tarxeta. O único rastro era media frase noutro
    // bloque. A Coruña ten 10.802 mencións e non se vían por ningures.
    chave: "gaz", peza: "gazeta", titulo: "O que quedou na Gazeta", pc: "gaz",
    frase: (n, dat, fila) => {
      // En vinte e dous concellos o nome é tamén palabra corrente en
      // castelán e a cifra da busca non conta o que di contar. Nese caso a
      // frase non dá número: di o que hai, que son os documentos que se
      // puideron comprobar un a un.
      if (fila?.sen_reconto) {
        return n === 0
          ? "Buscouse na Gazeta de Madrid e non se puido comprobar ningún "
            + "documento que falase deste concello."
          : `${reconto(n, "documento comprobado", "documentos comprobados")} `
            + "da Gazeta de Madrid que si falan deste concello.";
      }
      const base = n === 1
        ? "Unha mención deste concello na Gazeta de Madrid, o boletín oficial "
          + "de 1661 a 1959."
        : `${gl(n)} mencións deste concello na Gazeta de Madrid, o boletín `
          + "oficial de 1661 a 1959.";
      // Onde o nome do concello é tamén palabra común, a cifra vai inflada
      // e dise aquí, non nunha nota ao pé que ninguén le.
      return dat.amb ? `${base} ${dat.amb}` : base;
    },
  },
  {
    // Esta cifra dixo «ata N» durante unhas horas, e xa non o di. Sumaba as
    // buscas polo nome de hoxe e polos históricos, e unha foto titulada
    // «Orense» respondía a dúas: Santiago publicaba 726 retratos e son 425.
    // Desde a recolleita do 3 de agosto de 2026 é unha busca soa, e o
    // reconto é un reconto.
    chave: "ret", peza: "retratos", titulo: "Retratos de época", pc: "ret",
    frase: (n) => n === 1
      ? "Un retrato de época, coa súa data e o arquivo que o garda."
      : `${gl(n)} retratos de época, coa súa data e o arquivo que os garda.`,
  },
];

/* ## O bloque que se retirou: «Imaxes de hoxe»
 *
 * Eran as fotografías que hai en Commons na categoría do concello. Retirouse
 * por unha razón boa: a maioría son fotos sen
 * relevancia para o que aquí se conta, e un bloque cunha cifra e unha lista
 * de imaxes calquera ocupa o mesmo espazo ca un que di algo.
 *
 * Os datos non se borran. Siguen colleitados, contados na cobertura e
 * servidos en `detalle/<ine>.json`; o que non hai é un bloque na ficha.
 * Os retratos de época, que si están escollidos por seren históricos,
 * quedan.
 */

/**
 * A frase das gravacións orais.
 *
 * Estaba escrita inline coma «3 gravación(s) recollida(s) aquí», que é a
 * forma de non decidir o plural. Aquí decídese.
 */
export function fraseOral(n, onde = "nesta parroquia") {
  return `${reconto(n, "gravación recollida", "gravacións recollidas")} ${onde}.`;
}
