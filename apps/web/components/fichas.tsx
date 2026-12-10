/**
 * Unha ficha por capa: que é isto que acabas de acender.
 *
 * O panel da dereita contaba a LENTE, e as capas contábanse soas cun
 * número ao lado do nome. Iso vale para quen xa sabe o que está a mirar.
 * Quen acende «árbores senlleiras» por primeira vez non quere saber que
 * son douscentas cinco: quere saber que é unha árbore senlleira e por que
 * a protexe un decreto.
 *
 * Cada ficha ten a mesma forma, e por iso se le rápido a partir da
 * segunda: unha frase que di o que é, un corpo que di por que importa, as
 * cifras que veñen dos datos e nunca da man, e a fonte ao pé. As cifras
 * pásanse por parámetro precisamente para que ninguén poida escribilas
 * aquí: se un día a colleita trae outra cifra, a ficha cámbiaa soa.
 *
 * O que se afirma aquí sostense en tres sitios distintos, e convén non
 * mesturalos. As cifras veñen dos nosos datos, que xa levan a súa fonte no
 * rexistro. Os feitos legais (un decreto, unha declaración da UNESCO)
 * levan a norma dita polo seu nome e a súa data, que é a maneira de que
 * calquera os poida ir comprobar. E o que é interpretación dise como
 * interpretación.
 */
"use client";

import type { ReactNode } from "react";
import { CAMIÑOS_EUROPA, citar } from "@/lib/atlas";
import type { FollaFontes } from "@/lib/atlas";
//  e non : «3781 parroquias» lese coma un ano seguido dunha
// palabra, e para iso existe ese formatador.
import { glMil } from "@/lib/frases";
import { CurvaPoboacion } from "./figuras";

const gl = (n: number) => n.toLocaleString("gl-ES");

export type DatosFicha = {
  capas: Record<string, number> | null;
  patrimonio?: { catalogado: number; situado: number; debuxado: number };
  demo: {
    concellos: number; perden: number; manteñen: number;
    picos_por_ano: Record<string, number>;
    /** Os anos da serie que non se contaron: hoxe, 1842. */
    estimados?: number[];
    galicia: [number, number][];
    top_perda: [string, string, number, [number, number], [number, number]][];
    top_medra: [string, string, number, [number, number], [number, number]][];
  } | null;
  camiños: Record<string, number> | null;
  parroquias?: number;
  concellos?: number;
};

/* ══════════════════════════════════════════════════════════════════════
   O texto de cada capa
   ══════════════════════════════════════════════════════════════════════

   `peza` é a chave do rexistro de fontes: é o que fai que a ficha teña un
   «de onde vén» que leva ao sitio de verdade. Unha ficha sen peza sería
   unha ficha que afirma sen responder de nada, e nesta casa iso non se
   serve.

   `norma` é para os feitos que non son nosos senón da lei: dise a norma
   coa súa data para que se poida ir ao boletín. */
type Texto = {
  titulo: string;
  lead: (d: DatosFicha) => string;
  corpo?: (d: DatosFicha) => string[];
  norma?: string;
  peza: string;
};

export const TEXTOS: Record<string, Texto> = {
  /* ── A Nosa Terra ────────────────────────────────────────────────── */
  lindes: {
    titulo: "Un país contado por parroquias",
    peza: "parroquias",
    /* A cifra sae do Decreto 27/2026, que é a norma, e non de cantas
       xeometrías temos. Ata hoxe dicíase «3.785 parroquias» sen dicir de
       que fonte, e a norma di 3.781. Non se pon un valor de reserva
       escrito a man: se o dato non chegou, a frase di o que sabe. */
    lead: (d) => (d.parroquias
      ? `Galicia repártese en ${gl(d.concellos ?? 313)} concellos e `
        + `${glMil(d.parroquias)} parroquias. `
      : "Galicia repártese en concellos e parroquias. ")
      + "A parroquia non é unha invención administrativa nin unha división "
      + "da igrexa que quedou aí: é a unidade coa que a xente di de onde é.",
    corpo: () => [
      /* A discrepancia dise. Tres fontes oficiais dan tres cifras e ata
         hoxe usabamos unha sen dicir cal era. */
      "Tres fontes oficiais non din o mesmo número. A cifra de arriba é a do "
      + "Decreto 27/2026, que aproba o Nomenclátor de Galicia e é a norma: "
      + "sae de contar as parroquias do seu anexo, porque o propio texto non "
      + "dá ningún total. O Instituto de Estudos do Territorio serve catro "
      + "xeometrías máis, que son as que se debuxan neste mapa, e o INE conta "
      + "nove menos. Non se escolle a que máis convén: dise cal se usa.",
      "O Instituto Nacional de Estatística recoñécea coa súa propia "
      + "categoría, a entidade colectiva de poboación, que define como unha "
      + "agrupación de entidades singulares de orixe histórica e carácter "
      + "propio. Vive entre o lugar e o concello, e non todas as "
      + "comunidades a teñen.",
      "Por debaixo están os lugares. Galicia ten trinta mil cincocentas "
      + "dezaoito entidades singulares de poboación, unha cifra que non se "
      + "entende mirando o tamaño do país: enténdese mirando como se "
      + "poboou, en casas espalladas e non en vilas xuntas.",
    ],
  },

  despob: {
    titulo: "Onde tocou teito cada concello",
    peza: "despoboacion",
    lead: (d) => {
      const m = d.demo;
      if (!m) return "Canto perdeu cada concello desde o seu propio máximo.";
      return `De ${gl(m.concellos)} concellos con serie censal longa, `
        + `${gl(m.perden)} perderon máis do oito por cento do seu máximo, e `
        + `${gl(m.manteñen)} andan preto del. A comparación é de cada un `
        + "consigo mesmo, non cos demais, e non desconta as anexións: un "
        + "concello que medrou absorbendo outro conta como se medrase el."
        + (m.estimados?.length
          ? ` O censo de ${m.estimados.join(" e ")} non conta para o máximo:`
            + " contou fogares e a poboación saíu de multiplicar."
          : "");
    },
    corpo: (d) => {
      const m = d.demo;
      if (!m) return [];
      const [ano, cantos] = Object.entries(m.picos_por_ano)
        .reduce((a, b) => (b[1] > a[1] ? b : a));
      const peor = m.top_perda[0];
      const mais = m.top_medra[0];
      return [
        `O ano no que máis concellos tocaron teito é ${ano}, con `
        + `${gl(cantos)}. Por que foi ese e non outro é cousa de `
        + "historiadores, e aquí non se decide: o dato di cando, non por que.",
        `O extremo é ${peor[1]}, que pasou de ${gl(peor[3][1])} veciños en `
        + `${peor[3][0]} a ${gl(peor[4][1])} en ${peor[4][0]}. No outro `
        + `lado, ${mais[1]} multiplicou por ${String(mais[2]).replace(".", ",")} `
        + `os que tiña en ${mais[3][0]}. A xente non desapareceu: mudouse. `
        + "Primeiro a América e a Europa, e despois ás vilas de aquí.",
      ];
    },
  },

  pob: {
    titulo: "Canta xente houbo aquí",
    peza: "poboacion",
    lead: (d) => {
      const g = d.demo?.galicia;
      if (!g?.length) return "A poboación de hoxe, concello a concello.";
      /* «Naquel primeiro censo vivían X» collía o de 1842, que non contou
         persoas: contou fogares e multiplicou. A frase cita o primeiro que
         se contou, e o punto segue debuxado na curva, marcado. */
      const est = d.demo?.estimados ?? [];
      const reais = g.filter((x) => !est.includes(x[0]));
      const p = (reais.length ? reais : g).reduce((a, b) => (b[1] > a[1] ? b : a));
      const ini = (reais.length ? reais : g)[0], fin = g[g.length - 1];
      return `A serie censal oficial vai de ${g[0][0]} a ${fin[0]}. No censo `
        + `de ${ini[0]}, o primeiro que contou persoas e non fogares, aquí `
        + `vivían ${gl(ini[1])}; o máximo foi en ${p[0]}, con ${gl(p[1])}; e `
        + `no último son ${gl(fin[1])}.`;
    },
    corpo: () => [
      "A curva sube durante século e medio e despois aplánase, e as dúas "
      + "cousas contan a mesma historia desde lados distintos: Galicia "
      + "medrou mentres se puido vivir do que había, e cando deixou de "
      + "poderse a xente marchou sen que a cifra total caese moito, porque "
      + "as vilas recolleron o que perdían as aldeas.",
      "A curva é a suma dos concellos que existen hoxe e teñen serie longa, "
      + "non o total oficial de Galicia. Nos anos vellos falta o que "
      + "aportaban os concellos que despois se extinguiron por anexión, así "
      + "que a subida do XIX vese máis pronunciada do que foi.",
      "A cifra do mapa é a do último censo. Non é a mesma que a do padrón, "
      + "que se publica cada ano: o censo mídese doutra maneira e por iso "
      + "aquí non se mesturan.",
      "E o primeiro punto da curva vai cortado a propósito. O censo de 1842 "
      + "non contou persoas: contou veciños, que daquela quería dicir "
      + "fogares, e a poboación publicouse multiplicando por un coeficiente "
      + "de cada provincia. Vese, porque é a única cifra que hai antes de "
      + "1857 e serve para a forma, pero non se usa para o máximo nin para "
      + "ningunha porcentaxe.",
    ],
  },

  risco: {
    titulo: "O que se está a caer",
    peza: "estado_patrimonio",
    lead: () => "Non todo o que está catalogado está en pé. Esta capa "
      + "acende os bens cuxo estado consta como malo ou moi malo en "
      + "Patrimonio Galego, o catálogo cidadán: quen o anotou foi alguén "
      + "que estivo alí, así que é o que viu ese día e non unha inspección "
      + "técnica.",
    corpo: () => [
      "É a capa máis incómoda do atlas e por iso está. O catálogo oficial "
      + "di o que hai, pero non recolle como está: o estado só o anota o "
      + "catálogo cidadán. E a diferenza entre un ben protexido e un ben "
      + "conservado adoita ser un tellado.",
      "O que non aparece aquí non está necesariamente ben: pode ser que "
      + "ninguén fose miralo. O baleiro non é unha boa noticia.",
    ],
  },

  eolico: {
    titulo: "Os muíños que xa están postos",
    peza: "eolico",
    lead: (d) => `Hai ${gl(d.capas?.eolico ?? 0)} aeroxeradores no mapa, un `
      + "punto por máquina e non por parque. A fonte xúntaos nunha soa "
      + "capa, «en funcionamento, autorizados e en obras», así que non se "
      + "pode dicir cales xiran hoxe. Galicia foi das primeiras comunidades "
      + "en encher os seus cumes, e vense.",
    corpo: () => [
      "Un parque eólico non se le ben polo seu nome nin pola súa potencia: "
      + "lese pola cantidade de máquinas e por onde están. Por iso aquí "
      + "cada aeroxerador é un punto, aínda que sexan miles.",
      "Acender esta capa e a de eólicos en tramitación á vez non se pode, "
      + "porque son dúas preguntas distintas: unha é o que hai e a outra é "
      + "o que se pediu.",
    ],
  },

  eolicot: {
    titulo: "O que se pediu e aínda non está",
    peza: "eolico_tram",
    lead: (d) => `${gl(d.capas?.eolico_tram ?? 0)} aeroxeradores en `
      + "tramitación, un punto por máquina coma na capa dos que xa están. "
      + "Un expediente en tramitación non é un parque: é unha solicitude "
      + "que pode acabar autorizada, retirada ou denegada.",
    corpo: () => [
      "Ensínase igual porque é a única maneira de ver o que está en xogo "
      + "antes de que estea decidido. Un mapa que só ensina o construído "
      + "chega sempre tarde.",
      "O estado de cada expediente cambia, e o que aquí se ve é o da "
      + "última colleita. A data está na folla de fontes.",
    ],
  },

  sendas: {
    titulo: "Camiñar por onde está sinalizado",
    peza: "sendas",
    lead: () => "As sendas e roteiros que a administración mantén "
      + "sinalizados. Non son todos os camiños de Galicia, que serían "
      + "incontables: son os que alguén se comprometeu a manter.",
    corpo: () => [
      "Distínguense dos camiños de Santiago a propósito, aínda que ás "
      + "veces compartan traza. Un é unha rede de peregrinación con "
      + "protección propia; a outra é infraestrutura de lecer.",
    ],
  },

  /* ── Cultura ─────────────────────────────────────────────────────── */
  patrimonio: {
    titulo: "O catálogo enteiro, e o que del se pode ensinar",
    peza: "patrimonio",
    lead: (d) => {
      const p = d.patrimonio;
      if (!p) return "O patrimonio cultural catalogado pola administración.";
      return `O catálogo ten ${gl(p.catalogado)} pezas. Delas `
        + `publicamos situadas ${gl(p.situado)}, e no mapa debúxanse `
        + `${gl(p.debuxado)}.`;
    },
    corpo: () => [
      "As dúas restas teñen motivos distintos e convén non confundilas. "
      + "Os que non se publican situados son, na súa maioría, xacementos "
      + "arqueolóxicos. A administración si publica a súa coordenada; quen "
      + "a retira somos nós, para non facilitar o espolio. É unha decisión "
      + "desta casa e non un límite da fonte.",
      "As que si teñen coordenada e non se debuxan é por unha razón "
      + "distinta e menos grave: sesenta e catro mil puntos xuntos non se "
      + "ven. O que se pinta é unha mostra por tipoloxía, escollida para "
      + "que ningunha clase de ben desapareza da vista.",
    ],
  },

  ocultas: {
    titulo: "Galicia agochada",
    peza: "ocultas",
    lead: (d) => `${gl(d.capas?.ocultas ?? 0)} construcións que están no `
      + "catálogo pero non teñen quen as chame polo seu nome: pombais, "
      + "petos de ánimas, foxos de lobo, neveiras, cetáreas.",
    corpo: () => [
      "Non son unha categoría oficial. Son coleccións feitas por nós "
      + "buscando patróns nos nomes das pezas xa publicables, e dise porque "
      + "importa: aquí a agrupación é interpretación nosa, non declaración "
      + "de ninguén.",
      "Xuntas contan algo que peza a peza non se ve. Un foxo de lobo é "
      + "unha curiosidade; corenta foxos de lobo son un país que tivo lobos "
      + "e organizouse contra eles.",
    ],
  },

  bic: {
    titulo: "O chanzo máis alto da protección",
    peza: "bic",
    norma: "Lei 5/2016 do patrimonio cultural de Galicia",
    lead: (d) => `${gl(d.capas?.bic ?? 0)} bens declarados de interese `
      + "cultural, que é a categoría máis alta que existe. Non se cataloga "
      + "un BIC: decláraseo, cun expediente e cunha publicación no boletín.",
    corpo: () => [
      "Un BIC declarado é público por definición: a súa declaración saíu "
      + "no Diario Oficial de Galicia e no Boletín Oficial do Estado, con "
      + "nome e con situación, e calquera pode ir lela.",
      "A declaración leva obrigas para quen o teña e para a administración. "
      + "Non garante que estea coidado, e a capa do que se cae, en A Nosa "
      + "Terra, ensina que ás veces non o está.",
    ],
  },

  senlleiras: {
    titulo: "Árbores con nome e con expediente",
    peza: "senlleiras",
    norma: "Decreto 67/2007, modificado polo Decreto 10/2015",
    lead: (d) => `${gl(d.capas?.senlleiras ?? 0)} árbores e formacións do `
      + "Catálogo galego de árbores senlleiras. Senlleira quere dicir "
      + "singular: unha árbore que destaca polo seu porte, pola súa idade, "
      + "pola súa rareza ou porque a xente do lugar a ten por súa.",
    corpo: () => [
      "O catálogo naceu co Decreto 67/2007 con cento seis árbores e vinte "
      + "e unha formacións, e desde entón medra por resolucións que se "
      + "publican no Diario Oficial de Galicia. Estar dentro non é "
      + "honorífico: cortar unha ou danala require autorización.",
      "Hai dúas cousas distintas na mesma capa. Unha árbore senlleira é un "
      + "exemplar; unha formación senlleira é un conxunto, unha carballeira "
      + "ou unha aliñación, que vale polo que é xunta e non peza a peza.",
    ],
  },

  museos: {
    titulo: "Onde se garda o que se quixo gardar",
    peza: "museos",
    lead: (d) => `${gl(d.capas?.museos ?? 0)} museos e coleccións `
      + "visitables, co seu enderezo e o seu concello. É o Rexistro do "
      + "Sistema Galego de Museos enteiro, museo por museo.",
    corpo: () => [
      "Un mapa de museos di máis do que parece sobre un territorio. Onde "
      + "hai moitos houbo cartos e houbo quen decidise que aquilo merecía "
      + "quedar; onde non hai ningún, o que se conserva está nas casas ou "
      + "non se conserva. Iso é lectura nosa, non dato.",
      "Non están todos os museos de Galicia: están os do Sistema Galego de "
      + "Museos, e a integración é voluntaria para os centros privados e "
      + "municipais. Por iso faltan algúns coñecidos.",
    ],
  },

  oral: {
    titulo: "As voces que alguén foi gravar",
    peza: "oral",
    lead: (d) => `${gl(d.capas?.oral ?? 0)} pezas no mapa, unha mostra de `
      + "ata catro por concello das que garda o Arquivo do Patrimonio Oral "
      + "da Identidade, no Museo do Pobo Galego. Van espalladas dentro do "
      + "concello: o arquivo sabe o concello, non a casa.",
    corpo: () => [
      "Cada punto leva a súa ficha no arquivo, coa referencia do rexistro. "
      + "O que aquí se ve non é o son: é en que concello alguén se sentou a "
      + "escoitar, que xa é un dato.",
      "É a capa que mellor ensina o que este atlas non pode facer só. "
      + "Unha gravación existe porque alguén foi ata alí; onde non hai "
      + "puntos, o que falta non é a memoria, é a recollida.",
    ],
  },

  camiños: {
    titulo: "Non é un camiño: son unha ducia",
    peza: "caminos",
    norma: "Patrimonio Mundial da UNESCO, 1993 e ampliación de 2015",
    lead: () => "Chámaselle o Camiño en singular e iso agocha o que "
      + "realmente é: unha rede que leva mil anos formándose, con rutas que "
      + "naceron en séculos distintos e por motivos distintos.",
    corpo: () => [
      "O francés é o que fixo o resto. É a ruta que a UNESCO inscribiu como "
      + "Patrimonio Mundial en 1993, e a que ordenou o mapa de media Europa: "
      + "as catro vías históricas de Francia son as que o alimentan desde "
      + "París, Vézelay, Le Puy e Arles.",
      "En 2015 a UNESCO ampliou a declaración aos camiños do norte "
      + "peninsulares, entre eles o primitivo, que é o máis antigo de todos: "
      + "o que fixo o rei Afonso II desde Oviedo cando se soubo do achado do "
      + "sepulcro, antes de que existise o francés.",
      "Os demais teñen cada un a súa razón. O inglés é o dos que chegaban "
      + "por mar a Ferrol ou á Coruña. O portugués sobe desde Lisboa e "
      + "Porto. A Vía da Prata é unha calzada romana reaproveitada. O de "
      + "inverno é o desvío que evitaba a neve do Cebreiro. E o de Fisterra "
      + "e Muxía é o único que non remata en Santiago senón que sae de alí, "
      + "porque hai quen despois de chegar segue ata o mar.",
    ],
  },

  fala: {
    titulo: "A fala, medida dúas veces",
    peza: "alpi",
    lead: () => "Dúas enquisas percorreron Galicia preguntando o nome das "
      + "cousas, con corenta anos e dous métodos entre elas. Non din o "
      + "mesmo nin serven para o mesmo, e a diferenza é o interesante.",
    corpo: () => [
      "O Atlas Lingüístico da Península Ibérica saíu ao campo antes da "
      + "guerra e anotou, punto por punto, como se dicía cada cousa. Del "
      + "sae o mapa: escolle un concepto e os puntos de enquisa acéndense "
      + "coa cor da forma que alí se recolleu.",
      "O Atlas Lingüístico Galego é obra do Instituto da Lingua Galega e "
      + "está publicado en volumes. Del sae o compendio: escribe unha "
      + "palabra e sae de cantas maneiras se di, co volume e a páxina onde "
      + "está o mapa impreso.",
      "Por que non se pinta o segundo no mapa: porque o índice do ILG di "
      + "que formas existen para cada concepto, pero non que punto de "
      + "enquisa dixo cada unha. Iso está nos mapas de papel. Pintar aquí "
      + "unha fronteira dialectal sería inventala.",
    ],
  },
};

/* ══════════════════════════════════════════════════════════════════════
   A ficha
   ══════════════════════════════════════════════════════════════════════ */
export function FichaCapa({ capa, datos, onEvidencia, trasLead, folla }: {
  capa: string | null;
  datos: DatosFicha;
  onEvidencia?: (peza: string) => void;
  /** A folla de fontes enteira. A ficha resolve a SÚA pola peza, e así
   *  quen dá o dato dise aquí mesmo e non só detrás dun botón: unha cifra
   *  cítase onde se le, non a un clic de distancia. */
  folla?: FollaFontes | null;
  /** O que vai XUSTO despois do título e da entrada, antes do corpo.
   *
   *  Existe pola fala: as dúas enquisas vivían ao final do panel, así que
   *  para chegar a elas había que rolar tres parágrafos de texto que
   *  precisamente explican... o que fan esas dúas enquisas. Agora as
   *  portas van arriba e o texto queda debaixo, para quen o queira. */
  trasLead?: ReactNode;
}) {
  const t = capa ? TEXTOS[capa] : null;
  if (!t) return null;
  const corpo = t.corpo?.(datos) ?? [];
  const quen = [...new Set(citar(folla ?? null, t.peza)
    .map((f) => f.autoridade || f.nome).filter(Boolean))];
  return (
    <section className="ficha-capa" aria-label={t.titulo}>
      <h4 className="ficha-titulo">{t.titulo}</h4>
      <p className="ficha-lead">{t.lead(datos)}</p>
      {trasLead}

      {/* A figura vai despois da frase que a presenta e antes do corpo:
          quen mira un gráfico xa leu para que serve. */}
      {capa === "pob" && !!datos.demo?.galicia?.length && (
        <FiguraPoboacion serie={datos.demo.galicia}
          estimados={datos.demo.estimados} quen={quen} />
      )}
      {capa === "despob" && !!datos.demo && (
        <BarrasCenso picos={datos.demo.picos_por_ano} />
      )}
      {capa === "camiños" && <ListaCamiños km={datos.camiños} />}

      {corpo.map((p, i) => <p key={i} className="ficha-corpo">{p}</p>)}

      <footer className="ficha-pe">
        {t.norma && <span className="ficha-norma">{t.norma}</span>}
        {quen.length > 0 && (
          <span className="ficha-fonte">{quen.join(" · ")}</span>
        )}
        {onEvidencia && (
          <button className="de-onde" onClick={() => onEvidencia(t.peza)}>
            de onde vén
          </button>
        )}
      </footer>
    </section>
  );
}

/** A curva de Galicia enteira, coa mesma peza que pinta a dun concello. */
function FiguraPoboacion({ serie, estimados = [], quen = [] }: {
  serie: [number, number][]; estimados?: number[];
  /** Quen dá a serie. Vai no pé da propia figura e non só ao final da
   *  ficha: unha gráfica que se pode mirar soa ten que dicir de onde sae
   *  na mesma ollada. */
  quen?: string[];
}) {
  // O máximo, dos anos que se contaron. O primeiro punto da serie de
  // Galicia é a suma de trescentas cifras que saíron de multiplicar
  // fogares, e non pode sinalarse como se fose un reconto.
  const pico = serie
    .filter((p) => !estimados.includes(p[0]))
    .reduce((a, b) => (b[1] > a[1] ? b : a), serie[0]);
  return (
    <figure className="fig-galicia">
      <figcaption className="fig-galicia-tit">
        A poboación de Galicia, censo a censo
      </figcaption>
      <CurvaPoboacion serie={serie} pico={pico} estimados={estimados}
        hoxe={serie[serie.length - 1]} grande />
      <figcaption className="fig-galicia-pe">
        {`Censos de ${serie[0][0]} a ${serie[serie.length - 1][0]}`}
        {quen.length > 0 && ` · ${quen.join(" · ")}`}
      </figcaption>
    </figure>
  );
}

/* Unha barra por CENSO, non por ano.

   `BarrasAno` enche un oco por cada ano do rango, que é o correcto para
   os incendios: alí un ano sen lume é un ano que houbo e non ardeu. Aquí
   os anos sen censo non existiron, e cento sesenta ocos baleiros entre
   dezanove barras leríanse como cento sesenta anos sen nada. */
function BarrasCenso({ picos }: { picos: Record<string, number> }) {
  const filas = Object.entries(picos)
    .map(([a, n]) => [Number(a), n] as [number, number])
    .sort((x, y) => x[0] - y[0]);
  if (!filas.length) return null;
  const vmax = Math.max(...filas.map((f) => f[1]));
  const cume = filas.reduce((m, x) => (x[1] > m[1] ? x : m));
  return (
    <figure className="fig fig-censos">
      <div className="censos-barras" role="img"
        aria-label={"Concellos que tocaron o seu máximo en cada censo. "
          + `O maior é ${cume[0]}, con ${gl(cume[1])} concellos.`}>
        {filas.map(([a, n]) => (
          <span key={a} className={n === vmax ? "cume" : undefined}
            title={`${a}: ${gl(n)} concellos tocaron aquí o seu máximo`}>
            <i style={{ height: `${Math.max(4, (n / vmax) * 100)}%` }} />
            <em>{a === cume[0] ? gl(n) : ""}</em>
          </span>
        ))}
      </div>
      <div className="fig-eixe">
        <span>{filas[0][0]}</span><span>{filas[filas.length - 1][0]}</span>
      </div>
      <figcaption className="fig-nota">Cada barra é un censo, e a súa
        altura, cantos concellos tocaron nel o seu máximo histórico.</figcaption>
    </figure>
  );
}

/* Os camiños, coa súa lonxitude medida e non escrita.
   A orde é a de `CAMIÑOS_EUROPA`, que é a mesma da lenda: se a lenda e a
   lista se ordenasen por separado acabarían discrepando. */
function ListaCamiños({ km }: { km: Record<string, number> | null }) {
  if (!km) return null;
  const filas = Object.entries(CAMIÑOS_EUROPA)
    .filter(([k]) => km[k])
    .map(([k, v]) => ({ k, nome: v.nome, cor: v.cor, nota: v.nota, km: km[k] }));
  if (!filas.length) return null;
  const maior = Math.max(...filas.map((f) => f.km));
  return (
    <ul className="ficha-camiños">
      {filas.map((f) => (
        <li key={f.k}>
          <span className="ficha-cam-nome">
            <i style={{ background: f.cor }} aria-hidden="true" />
            {f.nome}
          </span>
          <span className="ficha-cam-barra" aria-hidden="true">
            <b style={{ width: `${Math.max(3, (f.km / maior) * 100)}%`,
                        background: f.cor }} />
          </span>
          <em>{gl(f.km)} km</em>
          {f.nota && <small>{f.nota}</small>}
        </li>
      ))}
    </ul>
  );
}
