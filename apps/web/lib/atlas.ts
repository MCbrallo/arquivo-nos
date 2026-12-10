/**
 * O atlas: tipos, constantes e a carga por partes.
 *
 * A maqueta levaba os catro megas dentro do HTML. Aquí cada peza pídese
 * cando fai falla: quen entra e mira o mapa baixa 270 kB, e só quen abre
 * Lendas paga os seus 2.757 puntos. `scripts/atlas-datos.py` xera todo isto
 * do que xa está colleitado, así que cando unha fonte medra o atlas
 * enteírase soa.
 */

export type Categoria = "terra" | "destacados" | "historia" | "cultura"
  | "gastro" | "lendas" | "xente";

export interface EstadoConcello {
  n: string;
  pr: string;
  pob: [number, number] | null;
  dop: string[];
  pat: number; per: number; gaz: number; dog: number;
  rep: number; orl: number; ret: number; img: number;
  pc: Record<string, number>;
  amb?: string;
}

/** Un punto dunha capa: lon, lat, nome, subtítulo e, se a ten, a súa
 *  ficha na fonte (hoxe só o arquivo oral do APOI a trae). */
export type Punto = [number, number, string, string, string?];
/** lon, lat, nome, oficio, familia, ano de nacemento e a referencia á súa
 *  páxina: título na Galipedia ou, se non ten artigo, o QID de Wikidata. */
export type Persoa = [number, number, string, string, string, number, string?];

/** A ligazón á páxina da persoa. Un QID vai a Wikidata; calquera outra
 *  cousa é un título de artigo da Galipedia. */
export function ligazonPersoa(ref?: string): string | undefined {
  if (!ref) return undefined;
  return /^Q\d+$/.test(ref)
    ? `https://www.wikidata.org/wiki/${ref}`
    : `https://gl.wikipedia.org/wiki/${encodeURIComponent(ref.replace(/ /g, "_"))}`;
}
export type Lenda = [string, string, number, number];
export interface MapaAntigo {
  t: string; a: string; d: string; l: string; i: string; g: string; c: string;
}

export const CATEGORIAS: { id: Categoria; nome: string; ico: string }[] = [
  { id: "terra", nome: "A Nosa Terra", ico: "png" },
  /* Os lugares que non son un máis. Vai o segundo, xusto despois da terra,
     porque é a pregunta que fai calquera que abre un mapa de Galicia por
     primeira vez: e que hai que ver. */
  { id: "destacados", nome: "Os Destacados", ico: "svg" },
  { id: "historia", nome: "A Nosa Historia", ico: "png" },
  { id: "cultura", nome: "Cultura", ico: "png" },
  { id: "gastro", nome: "Gastronomía", ico: "png" },
  { id: "lendas", nome: "Lendas", ico: "svg" },
  { id: "xente", nome: "A Nosa Xente", ico: "svg" },
];

/**
 * O que se conta e o que se debuxa, que non son o mesmo.
 *
 * Todo isto sae de `datos/atlas/conta.json`, que escribe
 * `scripts/atlas-datos.py` contando o que acaba de xerar. Antes estaba
 * escrito a man aquí e xa se desviara: o contador dicía 14.388 biografías,
 * o ficheiro de cifras dicía 14.316 e no mapa había 5.526. Unha cifra
 * escrita a man envellece coa fonte e ninguén se decata.
 */
export interface Conta {
  categorias: Record<Categoria, [number, string]>;
  patrimonio: { catalogado: number; situado: number; debuxado: number };
  persoas: { con_lugar: number; debuxadas: number;
             nac_min: number | null; nac_max: number | null };
  capas: Record<string, number>;
  mapas: number;
  lonxas: number;
  /* As parroquias, e por que hai dúas cifras.
   *
   * Tres fontes oficiais discrepan: o IDEG dá 3.785, o Decreto 27/2026 dá
   * 3.781 e o INE 3.772. A canónica é a do **Decreto**, porque é a norma, e
   * cóntase do seu propio anexo (o texto do decreto non dá ningún total).
   *
   * `parroquias` é esa: cantas hai. `parroquias_debuxadas` son as
   * xeometrías que serve o IDEG e que se pintan no mapa, que son unhas
   * poucas máis. As dúas son certas e non son a mesma cousa, igual que
   * pasa co patrimonio catalogado e o situado. */
  parroquias: number;
  parroquias_debuxadas?: number;
}

/** As verbas do contador. As cifras veñen de `conta.json`, non de aquí. */
export const VERBA: Record<Categoria, string> = {
  terra: "lugares con nome",
  destacados: "lugares destacados",
  historia: "anos de historia",
  cultura: "pezas de patrimonio",
  gastro: "denominacións de orixe",
  lendas: "lugares con lenda",
  xente: "persoas con biografía",
};

/** As clases de lugar destacado, e a cor coa que se debuxa cada unha.
 *
 * A cor distingue **que é** o lugar, non canto vale: iso dío o chanzo da
 * declaración, que vai escrito. Un mapa onde a cor midese importancia sería
 * un mapa opinando.
 *
 * Comprobadas a ΔE baixo as tres dicromacías por `cores.mjs`, coma as
 * demais: seis categorías teñen que distinguirse tamén sen visión cromática.
 */
export const DESTACADOS: Record<string, { cor: string; nome: string }> = {
  relixioso: { cor: "#7a4fa8", nome: "catedrais e mosteiros" },
  defensa: { cor: "#8a3327", nome: "castelos" },
  mar: { cor: "#1f6f9a", nome: "faros e praias" },
  declarado: { cor: "#4a6b28", nome: "outros declarados" },
};

/** Un lugar destacado, e as dúas cousas que o fan destacado.
 *
 * `dec` e `chanzo` son a declaración: un acto administrativo publicado.
 * `w` é en cantas Wikipedias ten artigo: atención, non importancia.
 *
 * **Non se suman.** O chanzo ordena por grupos e `w` ordena dentro de cada
 * grupo, e quen mira sabe sempre cal das dúas cousas está a ver.
 */
export interface LugarDestacado {
  q: string; n: string;
  lon: number; lat: number; ine: string;
  clase: string; fam: string;
  w: number;
  dec: string | null;
  chanzo: number | null;
  /** A foto, coa súa licenza. Sen licenza declarada non hai foto. */
  foto: { min: string; lic: string; autor: string | null; pax: string | null } | null;
}

export interface Destacados {
  actualizado: string; fonte: string; licenza: string;
  nota: string; sen_situar: string;
  clases: Record<string, string>;
  chanzos: string[];
  lugares: LugarDestacado[];
}

/**
 * As capas de puntos, coa súa cor e co que hai que dicir delas.
 *
 * `nota` é o rótulo curto do chip, o que colle nunha liña. `que` e `porque`
 * son a lenda, e son obrigatorios: `scripts/lendas.py` non deixa que unha
 * capa se acenda sen eles. A razón está escrita en `LendaDoMapa`, e resúmese
 * en que unha cifra sen a cousa que conta non explica nada.
 *
 * `aviso` só o levan as capas que se poden ler mal, e di como.
 */
export const CAPAS: Record<string, {
  cor: string; nome: string; nota: string;
  que: string; porque: string; aviso?: string;
}> = {
  patrimonio: { cor: "#c87030", nome: "Patrimonio catalogado",
    nota: "mostra representativa; os xacementos gárdanse sen coordenada",
    que: "Cada punto é un ben inventariado no catálogo: igrexas, cruceiros, "
      + "pontes, muíños, castros.",
    porque: "É o inventario que decide que se protexe. O que non figura nel "
      + "pode derrubarse.",
    aviso: "Os xacementos cóntanse e non se debuxan: a súa coordenada é un "
      + "mapa para quen vai con detector." },
  ocultas: { cor: "#2e8f7c", nome: "Galicia agochada",
    nota: "pombais, petos de ánimas, foxos de lobo",
    que: "Pombais, petos de ánimas, foxos de lobo, neveiras e cetáreas do "
      + "mesmo catálogo.",
    porque: "É o que a xente fixo para vivir, non para ser visto, e "
      + "desaparece sen que se note.",
    aviso: "Clasifícanse polo nome da ficha: onde o nome non di o que é, a "
      + "peza queda fóra." },
  bic: { cor: "#8a5fb0", nome: "Bens de Interese Cultural",
    nota: "declarados no DOG",
    que: "Os bens declarados de interese cultural, coa máxima protección "
      + "que existe.",
    porque: "É a única figura que obriga a administración a actuar se o ben "
      + "se deteriora." },
  senlleiras: { cor: "#486800", nome: "Árbores senlleiras",
    nota: "Decreto 67/2007",
    que: "Árbores e formacións protexidas unha por unha polo seu porte, "
      + "idade ou rareza.",
    porque: "Son os únicos seres vivos deste atlas protexidos coma un "
      + "monumento." },
  museos: { cor: "#b0a088", nome: "Museos", nota: "rexistro oficial",
    que: "Os museos e coleccións visitables inscritos no rexistro oficial.",
    porque: "É onde está gardado o que non cabe nun mapa: a peza, o apeiro, "
      + "o documento.",
    aviso: "É o rexistro, non todo o que abre: unha colección sen inscribir "
      + "non figura." },
  oral: { cor: "#883008", nome: "Gravacións orais",
    nota: "APOI · Museo do Pobo Galego",
    que: "Cada punto é unha gravación feita a pé de casa: cantigas, contos, "
      + "oficios, memoria.",
    porque: "É a única capa onde fala a xente, e a xeración que a fixo "
      + "estase a ir." },
  lonxas: { cor: "#3098e0", nome: "Lonxas", nota: "primeira venda desde 2003",
    que: "As lonxas da primeira venda do peixe, coa serie de quilos e euros "
      + "por especie.",
    porque: "É o único sitio onde o mar se converte en cifra.",
    aviso: "Non é a captura total: o que non pasa por lonxa non consta." },
  eolico: { cor: "#508098", nome: "Aeroxeradores", nota: "os que xa xiran",
    que: "Cada punto é un aeroxerador en funcionamento.",
    porque: "Vese que o vento se colle nos cumes, onde tamén están as "
      + "mámoas e o monte veciñal." },
  eolico_tram: { cor: "#f0b058", nome: "Eólicos en tramitación",
    nota: "solicitados, aínda sen decidir",
    que: "Parques solicitados e sen resolver. Van en anel: o oco quere "
      + "dicir que aínda non existe.",
    porque: "É o mapa do que pode cambiar, e o único momento no que se pode "
      + "discutir.",
    aviso: "Solicitado non é autorizado nin construído." },
};

/** Un fito histórico que pasou neste concello. */
export interface FitoAquí {
  ano: number; ata?: number | null; titulo: string;
  que_queda?: string | null; periodo?: string; precision?: string;
}


/**
 * O retrato histórico: a fotografía máis vella que hai deste lugar.
 *
 * 1.816 pezas en 121 concellos, todas de dominio público, coa
 * institución que as custodia. `a` é o ano e `quen` a institución.
 *
 * A ficha ábrese por aquí e non pola foto de hoxe. Un produto de memoria
 * ábrese pola memoria: a imaxe de Commons de 2015 acompaña, a de 1914 abre.
 */
export interface Retrato {
  t: string; a?: string; quen?: string; url?: string; img?: string;
}
export interface Retratos {
  atribucion: string;
  por_concello: Record<string, { n: number; pezas: Retrato[] }>;
}


/**
 * A cousa máis rara e certa que se pode dicir dun lugar.
 *
 * `regra` di cal das dez disparou e `frase` é o que se le. A orde das
 * regras non está escrita a man: `scripts/destaques.py` conta en cantos
 * concellos se cumpre cada unha e manda a que menos.
 */
export interface Destaques {
  nota: string;
  orde: string[];
  regras: { regra: string; concellos: number; posto: number | null }[];
  /** Ordenada por rareza: serve para «lévame a un lugar» e o lugar do día. */
  roleta: string[];
  por_concello: Record<string, { regra: string; frase: string; forza: number }>;
}


/**
 * O que se está a caer, e por que vai á parte das demais capas.
 *
 * Probouse a metelo en `CAPAS` coma unha máis. **A porta de cor díxolle que
 * non a oito tons distintos**: o vermello escuro choca co verde do monte en
 * deuteranopía a ΔE 1,4, o carmín co castaño das gravacións orais, a laranxa
 * co do patrimonio. As nove capas que xa hai ocupan todo o rango cálido, e
 * o cálido é o que significa aviso.
 *
 * Podía collerse un violeta, que estaba libre. Pero un violeta non di «isto
 * está a caer», di «isto é outra categoría», e daquela a cor mentiría.
 *
 * A saída non foi buscar outro ton: foi mirar que era isto de verdade.
 * **Non é unha capa que se espolvorea por riba dos museos e dos muíños: é
 * outra pregunta.** Así que se acende soa e apaga as demais, e entón a
 * porta de cor xa non ten nada que dicir, porque nunca están á vez.
 *
 * Os dous tons si se comprobaron entre si, e distínguense nas tres visións.
 */
export const RISCO = {
  malo: { cor: "#c2703a", nome: "En mal estado" },
  moi: { cor: "#6e1b1b", nome: "En moi mal estado" },
};

/** As dúas capas de liña. A cor vive aquí polo mesmo motivo ca en CAPAS:
 *  é o dato que as identifica, e escrita nos compoñentes contábaa a porta
 *  de cor unha vez por sitio onde aparecía. */
export const CAMIÑO = { cor: "#b8912f", halo: "#c9a03c" };
export const SENDA = { cor: "#1f7a68", halo: "#2e8f7c" };

/** As escolas da emigración. Un laranxa quente, que é a cor que non usa
 *  ningunha outra capa desta lente e a que mellor se ve por riba do
 *  Atlántico. */
export const ESCOLA = { cor: "#c8621e", halo: "#e08a4a" };

/** O monte veciñal en man común, e o lume por riba.
 *
 *  Van xuntos porque é o mapa que os dous fan cando se miran á vez, e as
 *  cores están escollidas para iso: o monte é unha mancha verde apagada e o
 *  lume un contorno vermello, que se distingue enriba dela sen tapala.
 *
 *  **Ver un perímetro de lume sobre un monte veciñal é un feito. Por que
 *  caeu alí, non o di este mapa**, e a lenda tampouco. */
export const COMUNAL = { cor: "#4a6b28", bordo: "#38511e" };
export const LUME = { cor: "#bb3d24", relleno: "#e07050" };

/** A liña dos límites administrativos. Estaba escrita dúas veces, no chip
 *  e na lenda, que é como acaban dicindo cores distintas para a mesma
 *  cousa. */
export const LINDE = "#8b959e";

/** As zonas de concentración parcelaria. Un ocre de terra labrada: é
 *  literalmente o que se removeu. */
export const CONCENTRA = { cor: "#a8813a", bordo: "#7d5f24" };

/** As bateas e os seus polígonos de cultivo.
 *
 *  **Tres estados e tres formas**, porque son tres cousas distintas: unha
 *  cuadrícula con concesión ten enriba unha batea con nome propio, unha
 *  pedida é unha solicitude que aínda non existe no mar, e unha libre é
 *  auga autorizada sen ocupar. Pintalas iguais faría parecer que hai máis
 *  bateas das que hai, e por catrocentas non, pero por corenta e dúas si.
 *
 *  A pedida vai en anel e non en punto, coa mesma regra que os eólicos en
 *  tramitación: **oco quere dicir que aínda non é real**.
 *
 *  O azul é o da auga do mapa, non un azul calquera: a capa ten que
 *  parecer que sae da ría e non que se lle pousou enriba. */
export const BATEA = {
  cor: "#2f6f86", pide: "#d98c3f", libre: "#9db8c2",
  area: "#4d93ab", bordo: "#2f6f86",
};

/** Os camiños de Santiago, cada un coa súa cor.
 *
 *  As clases son as que escribe `scripts/caminos-cnig.py` na propiedade
 *  `c` de cada trazo, e a lenda e o mapa len AMBAS deste sitio: escritas
 *  por separado acabarían dicindo cores distintas para o mesmo camiño.
 *  O francés leva o dourado que sempre levou a capa; os ramais franceses
 *  van nun ton que non compite. Todo o que se debuxa vén do IGN: a rede
 *  de Centroeuropa, que só estaba en OSM, retirouse porque non era rede
 *  ningunha na pantalla, senón centos de tramos soltos. */
export const CAMIÑOS_EUROPA: Record<string,
  { cor: string; nome: string; grupo: "galicia" | "francia" | "espana" | "resto";
    nota?: string }> = {
  // A orde é a da lenda: primeiro os que entran en Galicia, na orde en que
  // a xente os coñece; despois as vías históricas de Francia, os outros
  // camiños oficiais de España e ao final os ramais franceses.
  frances: { cor: "#c9a03c", nome: "francés", grupo: "galicia" },
  portugues: { cor: "#2f8f5f", nome: "portugués", grupo: "galicia" },
  portugues_costa: { cor: "#6fc2d4", nome: "portugués da costa", grupo: "galicia" },
  ingles: { cor: "#3fa8d9", nome: "inglés", grupo: "galicia" },
  norte: { cor: "#34558c", nome: "do norte", grupo: "galicia" },
  primitivo: { cor: "#8a5fb0", nome: "primitivo", grupo: "galicia" },
  prata: { cor: "#b0682f", nome: "Vía da Prata", grupo: "galicia" },
  inverno: { cor: "#8f4f63", nome: "de inverno", grupo: "galicia" },
  fisterra: { cor: "#c0574f", nome: "Fisterra e Muxía", grupo: "galicia" },
  // As catro vías de Francia inscritas pola UNESCO en 1998.
  turonensis: { cor: "#d98c5f", nome: "Via Turonensis", grupo: "francia",
    nota: "de París a Ostabat, GR 655" },
  podiensis: { cor: "#6f9e4c", nome: "Via Podiensis", grupo: "francia",
    nota: "do Puy-en-Velay a Roncesvalles, GR 65" },
  lemovicensis: { cor: "#4f8f8a", nome: "Via Lemovicensis", grupo: "francia",
    nota: "de Vézelay aos Pireneos, GR 654" },
  tolosana: { cor: "#a8794f", nome: "Via Tolosana", grupo: "francia",
    nota: "de Arles a Somport, GR 653" },
  espana: { cor: "#9c6b8e", nome: "outros camiños de España", grupo: "espana",
    nota: "Vasco do Interior, Olvidado, do Sueste, de Madrid, Levante" },
  outros: { cor: "#8d8678", nome: "ramais de Francia", grupo: "resto",
    nota: "enlaces oficiais que xuntan as catro vías históricas" },
};

/** A ficha de cada gravación oral no arquivo que a custodia. */
export const APOI_FICHA = "https://apoi.museodopobo.gal/id/eprint/";

/** A mancha dunha denominación de orixe no mapa: a cor da lente da
 *  gastronomía, co seu bordo. */
export const DOP_COR = { recheo: "#2b7b96", bordo: "#1d5f78" };

/** A cor da lente da historia, para o anel que marca onde pasou un fito. */
export const HISTORIA_COR = "#124a63";

/** Un ser da mitoloxía galega, co seu relato da Galipedia (CC BY-SA) e as
 *  clases de topónimo que o levan no nome, se as ten. */
export interface SerMitico {
  id: string; nome: string; clases: string[];
  resumo: string[]; url: string;
  imaxe?: { url: string; pagina: string; licenza: string } | null;
}

/** A escala da perda: do azul de quen aguanta ao óxido de quen se
 *  baleirou. Cada parada é o teito de perda que pinta esa cor, e a última
 *  colle o resto. Desde aquí píntase o mapa E se di a lenda: escritas por
 *  separado, un día unha delas cambiaría soa e as dúas afirmarían cousas
 *  distintas coa mesma cor. */
export const PERDA_ESCALA: { ata: number; cor: string; texto: string }[] = [
  { ata: .02, cor: "#3b98d8", texto: "medra" },
  { ata: .15, cor: "#8fc0dd", texto: "15 %" },
  { ata: .35, cor: "#e2d6bd", texto: "35 %" },
  { ata: .55, cor: "#d9a878", texto: "55 %" },
  { ata: .75, cor: "#c2703a", texto: "75 %" },
  { ata: Infinity, cor: "#8f3f1c", texto: "máis" },
];

/** As sendas oficiais: 266 etapas con nome, quilómetros e pendente media. */
export interface Sendas {
  n: number; km: number;
  xeo: { type: "FeatureCollection"; features: unknown[] };
}

/** Canta viña ten cada concello, en hectáreas e parcelas. */
export interface Vinedo {
  por_concello: Record<string, { parcelas: number; ha: number }>;
  ha: number; parcelas: number; concellos: number; nota_metodo: string;
}

/**
 * O que hai detrás de cada cifra da tarxeta do concello.
 *
 * `n` é sempre o reconto real, non o que se serve: hai un tope de sesenta
 * elementos por fila e a interface di cantos quedan fóra. `sen_nomes`
 * márcao a represión, que se abre coma as demais pero non dá nomes.
 */
export interface FilaDetalle {
  n: number;
  /** Posto por `marcar-ambiguos.py` cando o nome do concello casa con
   *  palabras comúns e a cifra sae inflada. Vai no bloque que afecta e
   *  non nunha nota ao pé, que era onde estaba e onde non se le. */
  ambiguo?: string;
  itens: { t: string; s: string; url?: string | null; img?: string | null }[];
  sen_nomes?: boolean;
  /** Posto por `auditar-relevancia.py` cando o nome do concello é tamén
   *  unha palabra corrente e a cifra da busca non conta o que di contar. */
  sen_reconto?: string;
  resumo?: string[];
  nota?: string;
  /* ── só na represión ──────────────────────────────────────────────────
     Casos que pasaron por un tribunal (proceso ou execución tras sentenza)
     e casos sen xuízo ningún (paseo, desaparición). É a distinción que a
     auditoría atopou confundida: amontoábanse baixo a mesma palabra e non
     son o mesmo feito. */
  con_xuizo?: number;
  sen_xuizo?: number;
  /** O Arquivo da Represión da CRMH da Coruña, ao lado de Nomes e Voces.
   *  **Non se suman:** o segundo parte da base do primeiro. */
  crmh?: { nadas: number; mortas: number; roles: [string, number][] };
}
export type DetalleConcello = Record<string, FilaDetalle>;

/**
 * As figuras dun concello, tal e como as calcula
 * `scripts/figuras-concello.py`. Todo o que hai aquí sae de contar e
 * ordenar o que xa estaba colleitado: nada se estima nin se interpola.
 *
 * O que non se pode debuxar honestamente non aparece. Non hai reparto por
 * décadas da Gazeta porque só se serven cinco documentos de trinta, e non
 * hai gráfico de tipoloxías cando a tipoloxía está no dez por cento das
 * fichas: nese caso dise sobre cantas se está a falar.
 */
export interface FiguraConcello {
  poboacion?: {
    /** Os censos, de 1842 a 2021. */
    censos?: [number, number][];
    /** O padrón, ano a ano, ata 2025. É o que dá a cifra de portada. */
    padron?: [number, number][];
    hoxe?: [number, number];
    pico?: [number, number];
    perda_desde_pico?: number;
    /** Os anos desta serie que non se contaron.
     *
     *  Hoxe é sempre 1842, que contou fogares e non persoas: a poboación
     *  dese ano saíu de multiplicar por un coeficiente provincial. Debúxase
     *  marcado e non entra en ningunha afirmación. Ven do dato e non dunha
     *  constante de aquí: quen o decide é `scripts/censo.py`. */
    estimados?: number[];
    tendencia?: { desde: number; ata: number; cambio: number; pc: number };
    /** Índice cen no ano 1900, para poder comparar co país. */
    idx?: [number, number][];
    idx_galicia?: [number, number][];
    /** Os concellos extintos dos que se compón a serie, se é o caso. */
    composta_de?: string[];
    /** Os anos nos que o termo municipal mudou, co que pasou.
     *
     *  Vigo multiplicou por vinte e seis desde 1857, e en 1904 anexionou
     *  Bouzas e en 1941 Lavadores: a curva sube igual medrando ca
     *  anexionando, e non é o mesmo feito. Non se corrixe o dato, dise.
     *  Sae das notas do propio INE ao pé da serie. */
    alteracions?: { ano: number; tipo: string; texto: string }[];
  };
  /** Os que teñen coordenada. Non é o mesmo que os catalogados: os
   *  xacementos gárdanse sen situar para non facilitar o espolio. */
  patrimonio_situado?: number;
  patrimonio_tipos?: { de: number; sobre: number; itens: [string, number][] };
  patrimonio_parroquias?: [string, number][];
  persoas_seculos?: [number, number][];
  persoas_oficios?: [string, number][];
  dog_anos?: [number, number][];
  /** O rango que cobre a fonte, que non é o mesmo que o rango con dato. */
  dog_cobre?: [number, number];
  lume_cobre?: [number, number];
  /** Das mencións do DOG, cantas son o nome dentro dun
   *  organismo («Área Sanitaria de Vigo») e non do lugar. */
  dog_organismo?: number;
  gazeta_primeira?: { ano: number; n: number };
  /** Por ano: [ano, número de lumes, hectáreas]. */
  lume?: [number, number, number][];
  clima?: { estacion: string; km?: number;
            serie: [number, number, number | null][] };
  natureza?: { obs: number; top: [string, number][] };
  extra?: { eolicos?: [number, number]; vinedo_ha?: number };
}

/**
 * A ficha dunha parroquia. `scripts/parroquias-dossier.py` xera 3.785 delas,
 * repartidas nun ficheiro por concello.
 */
/** A concentración parcelaria dunha parroquia, e o que se sabe do que
 *  quedou dentro dela.
 *
 *  Vén de `concentracion-parroquia.json`, cruzada POLA XEOMETRÍA: as zonas
 *  chámanse como as aldeas, así que casalas polo nome daría outra cousa. */
export interface ConcentracionParroquia {
  zonas: {
    id: string; n: string;
    /** A data do decreto e a do acordo firme, que non son a mesma cousa. */
    decreto: string | null; acordo: string | null; fase: string;
    /** As hectáreas que lle tocan a ESTA parroquia, non as da zona enteira. */
    ha: number; parte: number;
    parcelas_antes: number | null; fincas_despois: number | null;
    propietarios: number | null;
  }[];
  /** Topónimos recollidos que caen dentro dunha zona concentrada.
   *
   *  **Non se afirma que a concentración os borrase.** Un nome pode
   *  sobrevivir á leira e pode perderse sen concentración ningunha. Dise
   *  cantos hai dentro, que é o que o dato sabe. */
  toponimos_dentro: number;
}

/** Os que marcharon, do IGE. Ver `scripts/emigracion.py`.
 *
 *  **O saldo non son emigrantes.** É entradas menos saídas co estranxeiro
 *  nun ano: un menos vinte son vinte máis dos que volveron.
 *
 *  **E o reparto por país é dos vivos e inscritos hoxe**, non da emigración
 *  histórica. Un concello que marchou a Cuba en 1920 e cuxos emigrantes
 *  morreron xa non ten a Cuba na lista. As dúas cousas dinse na ficha. */
export interface Emigracion {
  actualizado: string; fonte: string; url: string; aviso: string;
  nota_saldo: string; nota_destinos: string;
  anos: number[];
  por_concello: Record<string, {
    /** Saldo migratorio exterior, ano a ano. */
    ext: [number, number][];
    /** Taxa bruta de emigración exterior por mil habitantes, do último ano. */
    taxa: number | null; taxa_ano: number | null;
    /** Onde viven hoxe, en reparto por cento. Países, non continentes. */
    dest: [string, number][];
  }>;
}

/** As escolas que a emigración pagou, do Consello da Cultura Galega.
 *
 *  Sen licenza declarada nin permiso expreso. O trato: **citar sempre** e
 *  **uso non comercial**.
 *  Cada escola leva a súa ligazón á ficha do Consello e a porta `escolas.py`
 *  non deixa servir o ficheiro se falta a cita ou algunha ligazón. */
export interface Escolas {
  actualizado: string; fonte: string; autoridade: string; url: string;
  licenza: string; nota: string; total: number;
  /** As cidades americanas desde as que se mandaron os cartos. */
  cidades: Record<string, [number, number]>;
  nota_cidades: string;
  por_concello: Record<string, {
    n: string; hoxe: string | null; lugar: string | null;
    parroquia: string | null; ano: string | null;
    antes: string | null; agora: string | null;
    historia: string | null;
    lon: number; lat: number; url: string | null;
    /** Canto se afasta a coordenada do concello que di a fonte, en km.
     *  Só vén cando está mal posta e vale o nome. */
    coord_dubidosa?: number | null;
    /** Quen a pagou, o que puxo, e de que cidade americana o mandaba
     *  cando o nome da sociedade o di. */
    promotores?: { n: string; puxo: string[]; cidade: string | null }[];
  }[]>;
}

/** As cuadrículas de cultivo das rías, do visor de Pesca de Galicia.
 *
 *  **`por_concello` di FRONTE a cal, non de cal.** Ningunha batea está
 *  dentro dun concello: están no mar, e o que se garda é a cal está máis
 *  preto. Un concello non ten bateas; tenas diante, e a ficha dío así. */
export interface Bateas {
  actualizado: string; fonte: string; autoridade: string; url: string;
  licenza: string; atribucion: string; nota: string; nota_concello: string;
  nota_estados: string;
  total: number; concesion: number; solicitadas: number; libres: number;
  por_concello: Record<string, {
    n: number;
    /** As que teñen batea con nome propio e número de rexistro. */
    concesion: number;
    /** As pedidas e aínda non concedidas: non hai nada no mar. */
    solicitadas: number;
    libres: number; poligonos: string[];
  }>;
}

export interface DossierParroquia {
  n: string; ine: string;
  /** `c` é o punto ao que voa o mapa e `b` o cadro [oeste, sur, leste, norte]. */
  c: [number, number] | null;
  b: [number, number, number, number] | null;
  patrimonio: number; patrimonio_mostra: string[];
  toponimos: number; aldeas: string[];
  oral: unknown[];
  gastronomia: { n: string; sub: string | null; alc: string }[];
}

/**
 * O ALPI: o que contestou cada un dos 53 puntos de enquisa que Aníbal Otero
 * percorreu en 1934 e 1935. A diferenza do ALGa, isto **si** é un mapa,
 * porque cada resposta sabe de onde vén.
 */
export interface PuntoAlpi {
  punto: string; lugar: string; onde: string; ine: string; concello: string;
  lon: number; lat: number; certeza: string; razon: string;
}
export interface ConceptoAlpi {
  c: string; n: number; v: number;
  /** punto → as formas que deu, cada unha [ortografía, alfabeto fonético]. */
  r: Record<string, [string, string][]>;
}
export interface Alpi {
  atribucion: string; aviso: string;
  enquisa: { quen: string; cando: string; puntos: number; nota: string };
  puntos: PuntoAlpi[];
  conceptos: ConceptoAlpi[];
}

/**
 * As cores das formas nun mapa dialectal.
 *
 * Non son unha escala: unha forma non é «máis» ca outra, así que a paleta é
 * cualitativa e escóllese pola orde de frecuencia só para que a máis
 * estendida sexa sempre a mesma cor ao cambiar de concepto. As oito
 * primeiras teñen cor propia; o resto vai en cinsa, porque nun mapa de
 * cincuenta e tres puntos máis de oito cores non se distinguen.
 */
export const CORES_FALA = [
  "#4078a0", "#983008", "#2e8f7c", "#9060b8",
  "#88a058", "#985810", "#c06838", "#586870",
];
export const COR_FALA_RESTO = "#9aa8b4";

/**
 * O ALGa. Ollo co que promete: son os índices dos volumes publicados, non a
 * enquisa. Sábese que formas se recolleron para cada concepto, pero non que
 * punto dixo cada unha, así que isto **non** é un mapa dialectal e a
 * interface non pode dar a entender que o sexa. O que si é mapa é o ALPI,
 * xusto enriba.
 */
export interface Fala {
  atribucion: string; cita: string; aviso: string;
  enquisa: { puntos: number; desde: number; ata: number; preguntas: number; onde: string };
  volumes: Record<string, { t: string; ano: number }>;
  conceptos: { c: string; f: string[]; v: number; m: string; p: string }[];
}

/**
 * As cinco familias de oficio. Coma en LENDAS_COR, as cores movéronse o
 * mínimo ata pasar `scripts/cores.mjs`: dúas cambiaron, e unha delas dous
 * puntos de distancia.
 */
export const OFICIOS: Record<string, { cor: string; nome: string }> = {
  letras: { cor: "#507898", nome: "Letras" },
  artes: { cor: "#8a5fb0", nome: "Artes" },
  ciencia: { cor: "#1f8a74", nome: "Ciencia" },
  poder: { cor: "#b4562e", nome: "Poder e lei" },
  pobo: { cor: "#669042", nome: "Traballo e loita" },
};

/**
 * As oito lendas. Acenden todas á vez ao abrir a categoría, así que este é
 * o caso máis esixente do atlas: oito cores que se teñen que distinguir
 * entre si, tamén sen un cono.
 *
 * As cores non se escolleron de novo. Movéronse **o mínimo** desde as que
 * había ata que todo par pasa o limiar de `scripts/cores.mjs`: cinco quedan
 * exactamente como estaban, e as tres que se moveron eran as que colidían.
 * Os demos e os infernos estaban a ΔE 1,8 baixo deuteranopía, é dicir: para
 * unha de cada doce persoas o mapa tiña sete categorías e non oito.
 */
export const LENDAS_COR: Record<string, string> = {
  moura: "#a0a098", meiga: "#7d4fa0", encanto: "#1f8a74", tesouro: "#d4a72c",
  demo: "#bb3d24", inferno: "#703000", lobo: "#5c6b77", mamoa: "#608840",
};
export const LENDAS_NOME: Record<string, string> = {
  moura: "mouras", meiga: "meigas e bruxas", encanto: "encantos e trasnos",
  tesouro: "tesouros", demo: "demos", inferno: "infernos", lobo: "lobos",
  mamoa: "mámoas",
};

/** Os fitos da historia. O cuarto valor é o concello que acende no mapa. */
export const FITOS: [number, string, string, string | null][] = [
  [1025, "O mapamundi Cotton debuxa Galicia", "mapoteca · 463 mapas antigos", null],
  [1661, "A Gazeta de Madrid nomea Lugo", "o primeiro boletín oficial", "27028"],
  [1748, "Betanzos entra na Gazeta", "o 18 de xuño", "15009"],
  [1845, "Fontán publica a primeira carta científica do país", "navegable co catalexo", "36038"],
  [1908, "O peirao de Betanzos, fotografado", "543 retratos de época", "15009"],
  [1936, "A represión: 19.041 fichas documentadas", "sen publicar ningún nome", "15078"],
  [1956, "O voo americano fotografa Galicia enteira", "época navegable", null],
  [1963, "Portomarín trasládase pedra a pedra", "polo encoro de Belesar", "27049"],
  [2026, "O Arquivo NÓS xunta 23 fontes por concello", "todo con fonte", null],
];

export const CADRO: [[number, number], [number, number]] =
  [[-9.42, 41.76], [-6.66, 43.86]];
/* O veo que cobre o que non é Galicia.
 *
 * Era `#e9eff5`, un azul pálido, e facía que a metade da pantalla fose un
 * mar de cor que non significaba nada. Agora é o mesmo neutro ca o resto do
 * mapa: o de fóra existe, vese, e non compite. */
export const LENZO = "#eaeae9";

/** A tinta e o papel da lámina, para as etiquetas que debuxa MapLibre.
 *
 * Son os mesmos dous valores que `scripts/estilo-mapa.py` lle dá ás 52
 * capas do mapa base, e viven aquí porque MapLibre non le variables de CSS:
 * unha propiedade `paint` quere un literal ou non pinta.
 *
 * Estaban escritos dentro dunha chamada a `addLayer` no medio de dúas mil
 * liñas, e a porta `cor-crua.py` colleunos. Tiña razón: unha cor solta no
 * medio dun compoñente é unha cor que ninguén vai atopar o día que a escala
 * do mapa cambie.
 */
export const LAMINA = { tinta: "#3a3a39", papel: "#f4f4f3" };
/**
 * As tres capas de fondo que se piden a servidores alleos.
 *
 * Cada unha leva a súa atribución ao carón, e non por costume: son as tres
 * únicas cousas do atlas que non pasan pola colleita, así que a súa licenza
 * non a comproba `fonte_utilizable()` senón `scripts/atribucions.py`, que
 * esixe que estean en `data/fontes.yaml` coa licenza verificada e que a
 * cadea de atribución que se amosa sexa a que a fonte pide.
 */
export const PNOA =
  "https://www.ign.es/wmts/pnoa-ma?service=WMTS&request=GetTile&version=1.0.0" +
  "&layer=OI.OrthoimageCoverage&style=default&format=image/jpeg" +
  "&tilematrixset=GoogleMapsCompatible&tilematrix={z}&tilerow={y}&tilecol={x}";
/* As tres do IGN levan a MESMA cadea, palabra por palabra, e non é
   descoido: MapLibre xunta as atribucións repetidas nunha soa. Con tres
   redaccións distintas do mesmo crédito, o pé do mapa dicía «CC BY 4.0
   scne.es | PNOA © Instituto Geográfico Nacional de España | Voo
   americano 1956 e 1957 (serie B) · Instituto Geográfico Nacional» para
   acreditar tres veces ao mesmo organismo. A cadea é a que esixe a Orde
   FOM/2807/2015, e quen queira saber cal é cada capa téno no rexistro de
   fontes, que é o sitio de contalo. */
export const ATRIB_IGN = "CC BY 4.0 scne.es";
export const ATRIB_PNOA = ATRIB_IGN;

export const TERRARIUM =
  "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png";
// A cadea que Tilezen esixe para Europa, palabra por palabra. O único que
// cambia é o separador: no orixinal é unha raia, e neste proxecto as raias
// non se usan. Non se quita ningunha palabra da atribución.
export const ATRIB_TERRARIUM =
  "Relevo: Terrain Tiles (AWS Open Data). En Europa, produced using " +
  "Copernicus data and information funded by the European Union · EU-DEM layers";

/**
 * O satélite mundial, para cando o PNOA non chega: o mar e a raia con
 * Portugal. O PNOA do IGN é mellor onde existe (25 cm por píxel, a mellor
 * imaxe aérea de España), así que manda el e isto vai debaixo.
 *
 * Foi ArcGIS World Imagery ata o 3 de agosto de 2026. Retirouse porque non
 * se puido verificar a licenza: a páxina de termos de Esri non serve texto
 * a quen non executa o seu JavaScript, e a regra do proxecto é que unha
 * fonte sen licenza comprobada non se usa. Isto é o Blue Marble da NASA,
 * que si ten termos publicados e non pide credencial. Chega ao nivel oito,
 * que para o mar sobra.
 */
/**
 * O voo americano de 1956 e 1957.
 *
 * Galicia enteira fotografada desde o aire xusto antes de que cambiase
 * todo: antes da concentración parcelaria, antes do eucalipto, antes dos
 * encoros e das autoestradas, coas aldeas cheas de xente. É a serie B do
 * Army Map Service, e o IGN tena xeorreferenciada e servida.
 *
 * Vai como WMS pedido en teselas de mercator, igual ca o catalexo de
 * Fontán. Non hai capa de teselas propia: pídese cada cadro polo seu bbox.
 */
/** O WMS histórico do IGN serve TODAS as épocas co mesmo patrón: só cambia
 *  o nome da capa. As capas dispoñibles e a súa cobertura real sobre
 *  Galicia están sondadas en `datos/epocas.json`, non escritas a man. */
export const IGN_HISTORICO = (capa: string) =>
  "https://www.ign.es/wms/pnoa-historico?bbox={bbox-epsg-3857}" +
  "&format=image/jpeg&service=WMS&version=1.1.1&request=GetMap" +
  "&srs=EPSG:3857&width=256&height=256&layers=" + capa;
export const VOO56 = IGN_HISTORICO("AMS_1956-1957");
export const ATRIB_VOO56 = ATRIB_IGN;
export const ATRIB_IGN_HISTORICO = ATRIB_IGN;

/** A carta de Fontán (1845), o primeiro mapa científico de Galicia.
 *
 *  O servizo vello (Cartografia_Historica/Fontan_1845) MORREU no IDEG e
 *  por iso a comparación saía gris: o mapa vive agora en Raster/Fontan,
 *  cunha xeorreferenciación nova. Este servidor esixe `styles=` (baleiro)
 *  ou devolve unha excepción en XML no canto da tesela. */
export const FONTAN =
  "https://ideg.xunta.gal/servizos/services/Raster/Fontan/" +
  "MapServer/WMSServer?bbox={bbox-epsg-3857}&format=image/jpeg&service=WMS" +
  "&version=1.1.1&request=GetMap&srs=EPSG:3857&width=512&height=512" +
  "&layers=0&styles=&transparent=false";
/** O cadro da carta en graos, sacado do fullExtent do servizo (UTM 29N
 *  reproxectado): fóra del non se pide nada, que o servidor renderiza ao
 *  voo e cada petición aforrada é medio segundo menos de espera. */
export const FONTAN_CADRO: [number, number, number, number] =
  [-9.75, 41.6, -6.55, 44.1];
export const ATRIB_FONTAN = "Fontán 1845 · IDEG";

/** Un feito da historia, tal e como o publica `scripts/historia.py`.
 *  Vivía en `tempo.tsx` mentres existiu a barra do tempo; a barra morreu
 *  (agora hai un cadro co ano e o feito) e a forma do dato vive aquí. */
export interface FitoHistorico {
  ano: number;
  ata?: number | null;
  titulo: string;
  que_pasou?: string;
  por_que_importa?: string;
  curiosidade?: string | null;
  precision?: string;
  nota_data?: string | null;
  periodo_nome?: string;
  /** As coordenadas póñenas `historia-coordenadas.py`: o centroide do
   *  concello casado exacto, coa precisión dita. */
  lugares?: { nome: string; que_queda?: string | null;
    lon?: number; lat?: number; ine?: string; precision_lugar?: string }[];
  fontes?: { institucion: string; url: string }[];
  /** As imaxes verificadas contra Commons por `historia-imaxes.py`. */
  imaxes?: { url: string; descricion?: string; licenza?: string;
    custodia?: string }[];
}

/** Unha época do WMS histórico, tal e como está sondada en
 *  `datos/epocas.json` (a sondaxe crúa vive en bronze/ign-pnoa-historico). */
export interface Epoca {
  capa: string;
  ano: number;
  etiqueta: string;
  /** Fracción dos dez puntos de sondaxe que devolveron imaxe. */
  cobertura: number;
}

export const GIBS =
  "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/" +
  "BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/" +
  "{z}/{y}/{x}.jpeg";
export const ATRIB_GIBS = "NASA GIBS";

/** Pide un ficheiro do atlas unha soa vez, aínda que llo pidan á vez. */
const memoria = new Map<string, Promise<unknown>>();
export function pedir<T>(nome: string): Promise<T> {
  if (!memoria.has(nome)) {
    memoria.set(nome, fetch(`/datos/atlas/${nome}.json`).then((r) => {
      if (!r.ok) throw new Error(`${nome}: ${r.status}`);
      return r.json();
    }));
  }
  return memoria.get(nome) as Promise<T>;
}

/** Sen acentos, en minúsculas: para buscar sen que importe como se escriba. */
export function chan(t: string): string {
  return (t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}

/**
 * A frase que fai humano o número da poboación. Calcúlase da serie: nunca
 * se redacta a man, así que non pode contradicir o dato que ten ao lado.
 */
export function relatoDoCenso(serie: [number, number][] | undefined,
  estimados: number[] = []): string {
  if (!serie || serie.length < 4) return "";
  /* Os anos que non se contaron non poden sosterse nunha frase. 1842 contou
     fogares e multiplicou, así que «chegou a ser X» ou «multiplicou por Y
     desde entón» estarían a falar dun coeficiente. Sáense do cálculo, non
     do debuxo. */
  const reais = serie.filter((p) => !estimados.includes(p[0]));
  const base = reais.length ? reais : serie;
  const pico = base.reduce((m, p) => (p[1] > m[1] ? p : m));
  const hoxe = serie[serie.length - 1];
  const ini = base[0];
  let frase: string;
  if (pico[0] === hoxe[0]) {
    frase = "Nunca tivo tanta xente como hoxe.";
  } else {
    const caida = Math.round((1 - hoxe[1] / pico[1]) * 100);
    frase = caida >= 8
      ? `Chegou a ser ${pico[1].toLocaleString("gl-ES")} en ${pico[0]}: perdeu o ${caida} % desde entón.`
      : `Ronda o seu máximo histórico, de ${pico[0]}.`;
  }
  if (ini[1] && hoxe[1] > ini[1] * 1.6) {
    // Coma e non punto: «25.8» é a forma inglesa, e aquí lese como se
    // faltase algo. O resto da ficha xa usaba a coma; esta liña non.
    frase += ` Multiplicou por ${(hoxe[1] / ini[1]).toFixed(1)
      .replace(".", ",")} desde ${ini[0]}.`;
  }
  return frase;
}

/**
 * A folla de fontes: quen sostén cada cousa que se ve.
 *
 * Xérase en `scripts/atribucions.py` a partir de `data/fontes.yaml`, e a
 * porta do mesmo nome esixe que toda capa e todo ficheiro servido teñan
 * quen os avale. A interface non escribe atribucións: lea de aquí, porque
 * unha atribución escrita a man envellece coa fonte e ninguén se decata.
 */
export interface FonteAmosada {
  id: string; nome: string; autoridade: string; url: string;
  licenza: string; termos: string; atribucion: string; esixida: boolean;
  /** Frase que a fonte esixe publicar tal cal. O IGE ten unha. */
  aviso?: string;
}
export interface FollaFontes {
  nota: string;
  fontes: FonteAmosada[];
  pezas: Record<string, { que: string; onde: string; fontes: string[] }>;
}

/** As fontes dunha peza, na orde na que se declararon. */
export function citar(folla: FollaFontes | null, peza: string): FonteAmosada[] {
  const p = folla?.pezas?.[peza];
  if (!p) return [];
  const por = new Map(folla!.fontes.map((f) => [f.id, f]));
  return p.fontes.map((id) => por.get(id)).filter(Boolean) as FonteAmosada[];
}


/**
 * O que se buscou aquí, e o que non se atopou.
 *
 * `scripts/cobertura.py` grava, para cada un dos 313 concellos e cada unha
 * das 23 fontes, se hai algo, se se buscou e non hai nada, ou se aínda non
 * se mirou. Son 2.292 afirmacións de ausencia que a interface nova non
 * amosaba: todos os bloques da tarxeta eran condicionais á existencia de
 * dato, así que unha fonte baleira desaparecía e unha fonte sen colleitar
 * desaparecía igual, que non é o mesmo nin de lonxe.
 *
 * A norma do proxecto é que o baleiro se diga. Aquí dise.
 */
export interface Cobertura {
  nota: string;
  fontes: Record<string, { etiqueta: string; completa: boolean }>;
  por_concello: Record<string, Record<string,
    { n: number; estado: "hai" | "baleiro" | "sen_colleitar" }>>;
}


/**
 * As aldeas que quedaron baleiras, por concello.
 *
 * `scripts/aldeas-baleiras.py` conta só as entidades que teñen ficha no
 * nomenclátor. As 7.873 que non a teñen veñen con cero do servizo, e ese
 * cero quere dicir «ninguén as contou», non «non vive ninguén».
 */
export interface AldeasBaleiras {
  nota: string;
  ano: number;
  total: { baleiras: number; dun: number; con_ficha: number; sen_ficha: number };
  por_concello: Record<string, {
    n: number; dun: number; de: number; nomes: string[]; nomes_dun: string[];
  }>;
}


/**
 * O patrimonio que catalogou a xente, e como está hoxe.
 *
 * É a única fonte do proxecto que responde «e agora que tal está?». O
 * catálogo oficial di que existe un hórreo e de que tipoloxía é; isto di se
 * está en pé, se ten maleza enriba, se se pode chegar e de quen é, porque
 * alguén foi ata alí, sacou a foto e escribiuno.
 *
 * `n` é o reconto enteiro do concello; `itens` é unha mostra. Os xacementos
 * cóntanse e descríbense pero non se sitúan, como en todo o proxecto.
 */
export interface FichaVeciñal {
  id: number; n?: string; tipo?: string; parroquia?: string; lugar?: string;
  cronoloxia?: string; conservacion?: string; maleza?: string; acceso?: string;
  obra?: string; propiedade?: string; uso?: string; url?: string;
  desc?: string; fotos?: number;
}
export interface PatrimonioVeciñal {
  nota: string;
  atribucion: string;
  fichas_servidas: number;
  por_concello: Record<string, {
    n: number; tipos: { t: string; n: number }[]; itens: FichaVeciñal[];
  }>;
}


/**
 * O que se está a caer.
 *
 * O único dato desta páxina que **pode empeorar entre dúas visitas**. Sae
 * das mesmas fichas ca `PatrimonioVeciñal`, pero responde outra pregunta:
 * aquela di que hai aquí, e esta di que se está a perder.
 *
 * `por_concello[ine].risco` conta sobre as fichas TODAS do concello, non
 * sobre a mostra que amosa a tarxeta. E `pezas` só trae as que se poden
 * situar: os xacementos en risco cóntanse na cifra e non teñen punto.
 */
export interface PezaEnRisco {
  id: number; ine: string; n?: string; tipo?: string;
  lugar?: string; parroquia?: string;
  cons: "Malo" | "Moi malo";
  maleza?: string; acceso?: string; url?: string;
  fotos?: number; desc?: string;
  lat: number; lon: number;
}
export interface EstadoPatrimonio {
  nota: string;
  atribucion: string;
  orde: string[];
  total: Record<string, number>;
  en_risco: number;
  en_risco_situados: number;
  en_risco_sen_situar: number;
  por_concello: Record<string, { n: number; risco: number } & Record<string, number>>;
  pezas: PezaEnRisco[];
}


/**
 * O monte que é de todos, e as leiras que deixaron de ser mil.
 *
 * Dúas capas do Plan Básico Autonómico. Os montes veciñais en man común son
 * unha figura xurídica única en Europa e ocupan preto dun cuarto de Galicia;
 * as concentracións parcelarias son a maior transformación da paisaxe galega
 * do século XX, e ata agora eran invisibles nesta páxina.
 */
export interface Monte {
  n: string; comunidade: string | null; ha: number | null;
  clasificado: string | null;
}
export interface ZonaConcentrada {
  n: string; decreto: string | null; acordo_firme: string | null;
  ha: number | null;
  /** Parcelas antes e fincas despois. A dirección non se supón: en 837 das
   *  837 zonas con ambos os dous datos, as parcelas superan as fincas. */
  parcs: number | null; fincas: number | null;
}
export interface Comunal<T> {
  fonte: string; atribucion: string;
  total: { n: number; ha: number };
  por_concello: Record<string, { n: number; ha: number } &
    ({ montes: T[] } | { zonas: T[] })>;
}
