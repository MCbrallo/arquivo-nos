"use client";

/**
 * O ATLAS. Un mapa de Galicia e seis maneiras de miralo.
 *
 * Vén dunha maqueta en HTML e cambia nunha cousa esencial: alí os catro megas de datos ían dentro do HTML, e aquí
 * cada peza pídese cando fai falla. Quen entra e mira o mapa baixa 270 kB.
 *
 * A arquitectura: as trinta e unha fontes caen
 * en catro formas (punto, mancha, serie e peza), así que non hai trinta
 * seccións, hai tres compoñentes que se reutilizan. `A CAPA` resolve dez
 * fontes, `A TIRA` sete e `A LIÑA DO TEMPO` oito.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import maplibregl, { Map as MapaGL } from "maplibre-gl";
import { Casa } from "./Casa";
import {
  Capas, Controis, Divisor, Dossier, Escala, Evidencia, LendaMapa, Marca,
  Coach, EtiquetaPunto, Lingueta, Quen, Utilidades,
} from "./insignia";
import type { CapaLente, LendaDoMapa } from "./insignia";

/* A marxe que se lle deixa ao país dentro da escena.

   Xa non é igual polos catro lados, e o motivo é o que se ve, non o que
   cabe: á esquerda vive a columna da marca (296 píxeles máis as súas
   marxes) e abaixo vive a píldora das capas. Cando a marxe non o sabía, o
   encadre centraba Galicia na xanela enteira e o oeste do país nacía
   debaixo dos paneis: Vigo e Pontevedra quedaban tapados sen que ninguén
   os tapase a propósito. Nunha pantalla estreita os paneis son outros e a
   marxe tamén. */
/* ## O oco que hai que deixarlle ao país
 *
 * No teléfono a folla de abaixo medra e mingua co que teña dentro (79
 * píxeles baleira, 266 coa lenda aberta), e o mapa ten que contar con ela
 * ou Galicia queda medio tapada. O alto lese da variable `--baixo`, que a
 * mide o propio Atlas: se se escribise aquí un número, sería un número que
 * hai que lembrar cambiar cada vez que mude a folla. */
const marxe = () => {
  const ancho = typeof window === "undefined" ? 1440 : window.innerWidth;
  if (ancho > 860) return { top: 34, bottom: 64, left: 348, right: 40 };
  const raiz = document.querySelector("main.atlas");
  const folla = raiz
    ? parseInt(getComputedStyle(raiz).getPropertyValue("--baixo")) || 0 : 0;
  // Deitado a folla vai á esquerda e non abaixo: o oco cámbiase de lado.
  if (typeof window !== "undefined" && window.innerHeight <= 520) {
    return { top: 96, bottom: 70, left: 290, right: 30 };
  }
  // 96 é a barra da marca co seu aire; 30, para que non pegue no bordo.
  return { top: 96, bottom: folla + 30, left: 20, right: 20 };
};

/* Encadrar deixando a marxe POSTA na cámara.

   Aquí estaba o mapa corrido cara á esquerda ao pechar unha ficha, e
   custou dar con el porque as dúas chamadas parecían dicir o mesmo. En
   MapLibre `fitBounds` usa o recheo só para CALCULAR o encadre e non o
   deixa posto na cámara; `flyTo`, en cambio, si o deixa. Escoller un
   concello voa cun oco de catrocentos píxeles á dereita para a tarxeta, e
   ese oco quedaba na cámara para sempre: ao pechar, o país encadrábase
   contando corenta píxeles á dereita mentres a cámara seguía reservando
   catrocentos, e o resultado saía corrido. Así que se calcula o encadre e
   anímase tamén o recheo, nunha soa chamada e nun só sitio. */
type Recheo = { top: number; bottom: number; left: number; right: number };
function encadrar(m: maplibregl.Map | null | undefined,
  curro: [[number, number], [number, number]], recheo: Recheo,
  ms: number, zoomMax?: number) {
  if (!m) return;
  /* O recheo ponse ANTES de preguntar, e devólvese despois.

     `cameraForBounds` non toma o recheo que se lle pasa como o recheo do
     encadre: SÚMAO ao que a cámara xa ten posto. Pasándolle `marxe()`
     cunha cámara que xa tiña `marxe()` contábase dúas veces e o país saía
     pequeno; e pasándolle a diferenza saía o zoom certo pero o centro
     falso, porque o centro que devolve vai referido ao recheo do momento.
     Poñendo o recheo de destino e preguntando sen argumento saen os dous
     ben. Son dous saltos nun mesmo tic, así que non se pintan. */
  const antes = m.getPadding();
  m.setPadding(recheo);
  const cam = m.cameraForBounds(curro,
    zoomMax === undefined ? undefined : { maxZoom: zoomMax });
  m.setPadding(antes);
  if (!cam || !Number.isFinite(cam.zoom)) return;
  m.easeTo({ ...cam, padding: recheo, duration: ms, essential: true });
}

/* O curro do mapa: Galicia e a súa contorna. Cos camiños acesos ábrese,
   porque un camiño que vén de Arles ou de Vézelay non cabe nun curro
   galego. */
const LINDEIRO: [[number, number], [number, number]] =
  [[-11.4, 40.9], [-4.8, 44.8]];

/* A cor de cada camiño, dita unha soa vez para as dúas fontes (a rede
   europea de OSM e os trazados BIC do IDEG). */
const COR_CAMIÑO = [
  "match", ["get", "c"],
  ...Object.entries(CAMIÑOS_EUROPA).flatMap(([k, v]) => [k, v.cor]),
  CAMIÑOS_EUROPA.outros.cor,
] as unknown as string;

/** A clase dun trazado BIC do IDEG, deducida do seu nome de expediente. */
function claseDoTrazado(n: string): string {
  const s = n.toLowerCase();
  if (/ingl/.test(s)) return "ingles";
  if (/portugu/.test(s)) return "portugues";
  if (/fisterra|mux/.test(s)) return "fisterra";
  if (/prata|plata/.test(s)) return "prata";
  if (/norte/.test(s)) return "norte";
  if (/primitivo/.test(s)) return "primitivo";
  if (/inverno/.test(s)) return "inverno";
  if (/franc/.test(s)) return "frances";
  return "outros";
}
// A superficie dos nomes vive á parte: é a única deste sitio onde non hai
// mapa, e non comparte nada co que hai aquí. Ver a cabeceira de `perdido`.
import { OQueXaNonEsta } from "./perdido";
// A superficie que responde a «por que nos habías de crer». Ver a
// cabeceira de `rexistro.tsx`.
import { ORexistro } from "./rexistro";
import type { Rexistro } from "./rexistro";
import type { Perdido } from "./perdido";
// Os paneis de categoría e a sala de mapas viven á parte desde que
// `Atlas.tsx` pasou das dúas mil novecentas liñas. Ver a cabeceira de
// `paneis.tsx`.
//
// PROBOUSE tamén a pedir a sala de mapas por importación dinámica, que era
// a metade do motivo de partir isto. **Medido: 369 kB antes, 371 despois.**
// A sala son douscentas liñas de JSX e o mecanismo de carga preguiceira
// pesa máis ca elas.
//
// Así que non se fai hoxe. Faise o día que a sala leve dentro o visor de
// zoom profundo das láminas antigas, que si pesa, e no mesmo commit que el.
// Pagar dous kilobytes por unha vantaxe que aínda non existe é o mesmo erro
// ca escribir unha cor de memoria: parece prudente e non está medido.
//
// O que si vale desde hoxe é a partición: o ficheiro deixou de ter tres mil
// liñas e as pezas poden probarse por separado.
// A tarxeta do concello vive á parte: o mapa é onde se sinala e a tarxeta
// é o que se le, e son dúas cousas distintas. Ver `tarxeta.tsx`.
import { TarxetaConcello } from "./tarxeta";
import { FichaCapa, type DatosFicha } from "./fichas";
import {
  AFala, MapaDaFala, PanelCultura, PanelFito, PanelGastro, PanelHistoria,
  PanelLendas, PanelDestacados, PanelTerra, PanelXente, SalaMapas,
} from "./paneis";
import {
  APOI_FICHA, ATRIB_FONTAN, ATRIB_GIBS, ATRIB_IGN_HISTORICO, ATRIB_PNOA,
  ATRIB_TERRARIUM, ATRIB_VOO56,
  CADRO, CAMIÑO, CAMIÑOS_EUROPA, CAPAS, CATEGORIAS, CORES_FALA, COR_FALA_RESTO,
  DESTACADOS, DOP_COR, FITOS, FONTAN, FONTAN_CADRO, GIBS, HISTORIA_COR,
  IGN_HISTORICO, LAMINA,
  BATEA, COMUNAL, CONCENTRA, ESCOLA, LINDE, LUME, PERDA_ESCALA, RISCO,
  SENDA,
  LENDAS_COR, LENDAS_NOME, LENZO, OFICIOS, PNOA, TERRARIUM, VERBA, VOO56,
  chan, citar, ligazonPersoa, pedir, relatoDoCenso,
  type Epoca, type FitoHistorico,
} from "@/lib/atlas";
import type {
  Alpi, Categoria, ConceptoAlpi, DetalleConcello, DossierParroquia,
  AldeasBaleiras, Bateas, Cobertura, Comunal, Conta, Emigracion, Escolas,
  EstadoConcello, Fala,
  FiguraConcello,
  Destacados, LugarDestacado,
  Destaques, EstadoPatrimonio, FilaDetalle, FollaFontes, Lenda, MapaAntigo,
  FitoAquí, Monte, Retrato, Retratos,
  PatrimonioVeciñal,
  Persoa, Punto, Sendas, SerMitico, Vinedo, ZonaConcentrada,
} from "@/lib/atlas";
import {
  BarrasAno, BarrasNome, CurvaPoboacion, FronteAGalicia, LiñaClima, TINTA,
} from "./figuras";
// As frases viven á parte para poder auditalas todas de golpe. Estando
// dentro deste ficheiro, a única maneira de comprobalas era abrir a páxina
// e mirar, e así saíron á luz de unha en unha: «1 hectáreas queimadas»,
// «o peor ano foi 2021, con 0», «1 retratos».
import {
  OUTRAS, fraseEscrito, fraseLume, fraseNatureza, fraseOral, frasePatrimonio,
  frasePersoas, frasePoboacion, gl, glMil, reconto, tramo,
} from "@/lib/frases";

type Busca = [string, string, string];
/** Unha aldea: nome, nome chan, concello, código, lonxitude, latitude. */
type Aldea = [string, string, string, string, number, number];

interface Demografia {
  concellos: number; perden: number; manteñen: number;
  picos_por_ano: Record<string, number>;
  galicia: [number, number][];
  /** Os anos da serie que non se contaron. Hoxe é 1842: aquel censo contou
   *  fogares e a poboación saíu de multiplicar. Debúxase e non afirma. */
  estimados?: number[];
  por_concello: Record<string, { perda: number; medra: number;
    pico: [number, number]; hoxe: [number, number]; ini: [number, number] }>;
  top_perda: [string, string, number, [number, number], [number, number]][];
  top_medra: [string, string, number, [number, number], [number, number]][];
}

/** Os anos que hai nun dato, contados del e non escritos.
 *
 *  Devolve «2020, 2021 e 2022» con tres ou menos, e «2016 a 2026» con máis.
 *  Un mapa sen data parece de hoxe, e o de lume era do 2020. */
function anosDe(vals: (number | string | undefined)[]): string | undefined {
  const a = [...new Set(vals.map((v) => Number(String(v ?? "").slice(0, 4)))
    .filter((n) => n >= 1500 && n <= 2100))].sort((x, y) => x - y);
  if (!a.length) return undefined;
  if (a.length === 1) return String(a[0]);
  if (a.length === 2) return `${a[0]} e ${a[1]}`;
  if (a.length === 3) return `${a[0]}, ${a[1]} e ${a[2]}`;
  return `${a[0]} a ${a[a.length - 1]}`;
}

export default function Atlas() {
  const contedor = useRef<HTMLDivElement>(null);
  const mapa = useRef<MapaGL | null>(null);
  const cartela = useRef<HTMLDivElement>(null);
  const campoBusca = useRef<HTMLInputElement>(null);
  const quenAbriu = useRef<HTMLElement | null>(null);
  const navRef = useRef<HTMLElement>(null);
  const [burb, setBurb] = useState({ left: 0, width: 0 });

  const [listo, setListo] = useState(false);
  // O que se está a facer mentres o mapa non está. Vai ao pé.
  const [estado, setEstado] = useState("Debuxando o país");
  const [cat, setCat] = useState<Categoria>("terra");
  /* A sección e o feito de que estea aberta son dúas cousas distintas, e
     mesturalas foi o que fixo que A Nosa Terra non tivese panel: `cat` non
     podía valer «ningunha», así que terra quedou como sinónimo de «panel
     pechado» e as súas sete capas tiveron que ir flotando por outro lado.
     Agora `cat` di onde se está e isto di se o detalle está aberto. */
  const [secAberta, setSecAberta] = useState(false);
  /* Que peza se está a preguntar de onde vén. Ábrese por riba do dossier
     porque quen pregunta de onde vén unha cifra non quere perder de vista
     a cifra. */
  const [evidencia, setEvidencia] = useState<string | null>(null);
  /* O coach: tres tarxetas, unha vez. -1 é «xa se viu» ou «aínda non se
     decidiu», e a decisión tómase ao cargar mirando localStorage. */
  const [coach, setCoach] = useState(-1);
  /* ?embed=1 é o mapa metido nunha páxina allea (a vista previa do portfolio).
     Alí ninguén vai ler o titorial nin o pode pechar, así que só estorba: o
     que hai que ensinar é o mapa. Léese unha soa vez ao montar porque o
     estado reescribe a URL e o parámetro pode desaparecer despois. */
  const [incrustado] = useState(() => {
    try {
      return new URLSearchParams(window.location.search).get("embed") === "1";
    } catch { return false; }
  });
  /* O modo de cor xa non existe: retiráronse o escuro e o arquivo, así
     que a lámina clara é A pantalla e non un dos tres xeitos de vela. */
  const [base, setBase] = useState("vector");
  /** Se a lista de lentes está despregada. Mentres o está, as capas
   *  retíranse da columna: nesa columna manda quen está aberto. */
  const [lentesAbertas, setLentesAbertas] = useState(false);
  /** Con que época se compara o mapa: unha capa do WMS histórico do IGN
   *  («AMS_1956-1957», «PNOA2014»…), a carta de Fontán («fontan»), ou null
   *  se non se compara. O antigo booleano do swipe vive derivado dela. */
  const [compara, setCompara] = useState<string | null>(null);
  const swipe = compara !== null;
  const [swipeX, setSwipeX] = useState(50);
  /** As épocas dispoñibles do WMS histórico, sondadas en `epocas.json`. */
  const [epocas, setEpocas] = useState<Epoca[]>([]);
  const [pobOn, setPobOn] = useState(false);
  const contedor56 = useRef<HTMLDivElement>(null);
  const mapa56 = useRef<maplibregl.Map | null>(null);
  /* A escala, calculada da proxección en cada movemento do mapa. Un mapa
     sen escala é un debuxo, e unha escala escrita a man é peor ca ningunha
     porque afirma unha distancia que ninguén mediu. */
  const [escala, setEscala] = useState<{ m: number; px: number } | null>(null);
  const [destacados, setDestacados] = useState<Destacados | null>(null);
  /* Que clases están acesas. Ao abrir a sección acéndense as catro: son
     catro e distínguense nas tres visións, así que non hai razón para
     agochar tres delas ata que alguén as busque. */
  const [destOn, setDestOn] = useState<Record<string, boolean>>({});
  const [escolla, setEscolla] = useState<string | null>(null);
  const [buscaAberta, setBuscaAberta] = useState(false);
  const [q, setQ] = useState("");
  const [salaIdx, setSalaIdx] = useState<number | null>(null);
  // Empeza no ano en que hai máis que contar e non no principio da
  // barra: con seis mil anos de rango, arrancar en 4340 antes de
  // Cristo sería arrancar no sitio máis baleiro de todos.
  const [ano, setAno] = useState(2026);
  const [orto, setOrto] = useState(false);
  /** Canto se ve do voo de 1956: 0 é hoxe e 1 é 1956. */
  /** Como se ve a comparación: partida co divisor, ou a época cubrindo o
   *  mapa enteiro (o vello «o mesmo sitio», agora un modo e non un
   *  deslizador solto na pantalla). */
  const [modoCompara, setModoCompara] = useState<"dividida" | "enteiro">("dividida");
  const [relevo, setRelevo] = useState(true);
  /* Ao entrar non hai ningunha capa acesa, nin sequera os límites.
     Decisión: o mapa ábrese limpo e a
     primeira cousa que se ve é o país, non unha capa que alguén escolleu
     por ti. A silueta e os nomes non son unha capa: son o mapa. */
  const [lindes, setLindes] = useState(false);
  const [capasOn, setCapasOn] = useState<Record<string, boolean>>({});
  const [oficiosOn, setOficiosOn] = useState<Record<string, boolean>>({});
  /* Unha soa acesa, coma en todas as lentes: a primeira da táboa. */
  const [lendasOn, setLendasOn] = useState<Record<string, boolean>>(
    { [Object.keys(LENDAS_COR)[0]]: true },
  );
  const [camiños, setCamiños] = useState(false);
  /** Que clases de camiño trae de verdade o ficheiro, e cales quedaron sen
   *  cartografar en OSM: a lenda non pode prometer o que non se debuxa. */
  const [camiñosHai, setCamiñosHai] = useState<string[]>([]);
  const [camiñosFaltan, setCamiñosFaltan] = useState<string[]>([]);
  const [camiñosKm, setCamiñosKm] = useState<Record<string, number> | null>(null);
  /** O camiño resaltado desde a lenda: só ese se ve, o resto apágase. */
  const [camiñoSo, setCamiñoSo] = useState<string | null>(null);
  const [despoboacion, setDespoboacion] = useState(false);
  const [demo, setDemo] = useState<Demografia | null>(null);
  const [sendasOn, setSendasOn] = useState(false);
  const [viñaOn, setViñaOn] = useState(false);
  /** A denominación de orixe acesa, se a hai: o panel da gastronomía é
   *  quen pinta o mapa nesa lente. */
  const [dopSel, setDopSel] = useState<string | null>(null);
  /** Que É cada denominación (DOP ou IXP, e de que produto): sen isto,
   *  «Betanzos» na lista non di se é un viño ou un pemento. */
  const [gastroTipos, setGastroTipos] =
    useState<Record<string, { t: string; p: string }>>({});
  /** As denominacións do país enteiro (Tetilla, Ternera Gallega, Mel...):
   *  non acenden zona porque a súa zona é toda Galicia, pero tampouco se
   *  podían quedar sen dicir. */
  const [gastroPais, setGastroPais] =
    useState<{ n: string; t: string; p: string }[]>([]);
  /** E a que se delimita no mar e non por concellos: o mexillón. */
  const [gastroMar, setGastroMar] =
    useState<{ n: string; t: string; p: string; onde: string }[]>([]);
  const gastroPedido = useRef(false);
  const [parroquiaSel, setParroquiaSel] = useState<string | null>(null);

  // Os datos, que chegan cando se piden
  const [st, setSt] = useState<Record<string, EstadoConcello>>({});
  const [cent, setCent] = useState<Record<string, [number, number]>>({});
  const [censos, setCensos] = useState<Record<string, [number, number][]>>({});
  const [busca, setBusca] = useState<Busca[]>([]);
  /* As capas pídense unha a unha e non todas xuntas.
   *
   * Medido antes de tocalo: `capas.json` pesaba 1,13 MB e baixábase enteiro
   * ao entrar en Cultura. O 78 % dese peso era `patrimonio`, con 14.272
   * puntos, e quen acende os 87 museos (4 kB) non precisa os outros catorce
   * mil.
   *
   * `capasDat` garda o que xa se pediu. `capasConta` é o índice cos
   * recontos, que pesa cero e chega para saber que hai. */
  const [capasDat, setCapasDat] = useState<Record<string, Punto[]>>({});
  const [capasConta, setCapasConta] =
    useState<{ capas: Record<string, number>; patTotal: number } | null>(null);
  const pedindo = useRef<Record<string, boolean>>({});
  const [persoas, setPersoas] = useState<Persoa[]>([]);
  const [lendas, setLendas] = useState<Lenda[]>([]);
  /** Os seres da mitoloxía, co seu relato. Só baixan ao entrar en Lendas. */
  const [seres, setSeres] = useState<SerMitico[]>([]);
  const seresPedidos = useRef(false);
  /** O ser escollido no panel á man; sen el, manda a clase acesa. */
  const [serSel, setSerSel] = useState<string | null>(null);
  const [mapas, setMapas] = useState<MapaAntigo[]>([]);
  const [sendas, setSendas] = useState<Sendas | null>(null);
  const [viña, setViña] = useState<Vinedo | null>(null);
  const [fala, setFala] = useState<Fala | null>(null);
  const [alpi, setAlpi] = useState<Alpi | null>(null);
  /** A capa da fala acesa. O concepto escóllese despois, na folla. */
  const [falaOn, setFalaOn] = useState(false);
  const [concepto, setConcepto] = useState<string | null>(null);
  const [fontes, setFontes] = useState<FollaFontes | null>(null);
  const [cifras, setCifras] = useState<Conta | null>(null);
  /** O punto que se acaba de premer no mapa. Ver `PANEIS TÁCTILES` abaixo.
   *  Se trae coordenadas, o mapa debúxalle un anel arredor: nunha nube de
   *  mil puntos, «este» ten que verse distinto dos demais. */
  const [punto, setPunto] = useState<
    { n: string; s: string; cor: string; capa: string; url?: string;
      lonlat?: [number, number] } | null>(null);
  const [aviso, setAviso] = useState("");
  /** As 36.190 aldeas. Dous megas, así que só se piden cando fan falla. */
  const [aldeas, setAldeas] = useState<Aldea[] | null>(null);
  const [cobertura, setCobertura] = useState<Cobertura | null>(null);
  /** Os que marcharon. Pídese ao abrir a primeira ficha, coma o resto. */
  const [emigra, setEmigra] = useState<Emigracion | null>(null);
  /** As escolas que pagou a emigración. Pídense coa primeira ficha. */
  const [escolas, setEscolas] = useState<Escolas | null>(null);
  /** A capa das escolas da emigración, coas liñas cara a América. */
  const [escolasOn, setEscolasOn] = useState(false);
  /** O monte veciñal en man común, e o lume. Dúas capas que se miran xuntas
   *  e que ata hoxe non estaban no mapa: un cuarto do país e 4.376
   *  perímetros, contados na ficha e invisibles no territorio. */
  const [comunalOn, setComunalOn] = useState(false);
  const [lumeOn, setLumeOn] = useState(false);
  /** As zonas de concentración parcelaria. Vaise co monte e co lume: son as
   *  tres capas que contan o que lle pasou ao territorio, e as tres se
   *  acenden xuntas. */
  const [concentraOn, setConcentraOn] = useState(false);
  const [concentraMeta, setConcentraMeta] = useState<
    { n: number; hectareas: number; parcelas_antes: number;
      fincas_despois: number; anos?: string } | null>(null);
  /** As bateas. O atlas non as tiña, e son o uso máis intenso que se lle dá
   *  á auga deste país: un anaco de ría dividido en cuadrículas con número,
   *  cada unha coa súa concesión. Iso pódese debuxar. */
  const [bateasOn, setBateasOn] = useState(false);
  const [bateasMeta, setBateasMeta] = useState<
    { total: number; concesion: number; solicitadas: number;
      libres: number } | null>(null);
  const [baleiras, setBaleiras] = useState<AldeasBaleiras | null>(null);
  const [veciñal, setVeciñal] = useState<PatrimonioVeciñal | null>(null);
  const [estadoPat, setEstadoPat] = useState<EstadoPatrimonio | null>(null);
  const [riscoOn, setRiscoOn] = useState(false);
  const [destaques, setDestaques] = useState<Destaques | null>(null);
  const [retratos, setRetratos] = useState<Retratos | null>(null);
  const [perdido, setPerdido] = useState<Perdido | null>(null);
  const [perdidoAberto, setPerdidoAberto] = useState(false);
  // O corpus histórico verificado. Se aínda non existe, a barra tira dos
  // fitos que había en `lib/atlas.ts`, para non quedar sen nada.
  const [historia, setHistoria] = useState<FitoHistorico[] | null>(null);
  /** O fito aberto na súa tarxeta propia. Premer un fito xa non abre a
   *  ficha do concello: abre O SUCESO, co seu relato e o seu sitio. */
  const [fitoSel, setFitoSel] = useState<FitoHistorico | null>(null);
  const [historiaAquí, setHistoriaAquí] =
    useState<Record<string, FitoAquí[]> | null>(null);
  const [rexistro, setRexistro] = useState<Rexistro | null>(null);
  const [rexistroAberto, setRexistroAberto] = useState(false);
  const [quenAberto, setQuenAberto] = useState(false);
  /* As fotos das denominacións xa non se piden. Decisión:
     fóra todas as fotos da gastronomía. O ficheiro
     `gastro-imaxes.json` segue colleitado e coa súa licenza, pero non se
     baixa: unha petición que ninguén ensina é peso de balde. */
  /* A superficie «Ler os feitos enteiros» morreu do 8
     de agosto de 2026. Era unha terceira maneira de ler o mesmo corpus: a
     lista do panel, a tarxeta do feito e mais unha páxina enteira que
     repetía as dúas. O corpus lese no panel e no seu cadro, que é onde se
     mira o mapa ao mesmo tempo. */
  const [montes, setMontes] = useState<Comunal<Monte> | null>(null);
  const [concentra, setConcentra] = useState<Comunal<ZonaConcentrada> | null>(null);
  /** A microtoponimia acéndese soa ao achegarse; a lenda ten que sabelo. */
  const [micro, setMicro] = useState<{ total: number; pts: unknown[] } | null>(null);
  const [microOn, setMicroOn] = useState(false);
  const [follaAberta, setFollaAberta] = useState(false);

  const reducido = typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Se estamos nun teléfono. Non se mira o ancho unha vez e se garda: unha
     tableta que xira pasa de 1024 a 768 sen recargar. */
  const [movil, setMovil] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 860px)");
    const f = () => setMovil(mq.matches);
    f();
    mq.addEventListener("change", f);
    return () => mq.removeEventListener("change", f);
  }, []);

  /* ## Canto mide a folla de abaixo
   *
   * No teléfono as capas e a lenda viven nunha folla pegada ao bordo de
   * abaixo, e todo o que flota (os controis, a escala, a atribución, o
   * cadro do feito) ten que quedar POR RIBA dela. O alto desa folla muda
   * co contido: unha lenda pechada mide cento vinte e unha aberta
   * trescentos.
   *
   * Adiviñar ese número en CSS é como se acaba cun botón debaixo doutro.
   * Aquí mídese e escríbese nunha variable, e o CSS colócao todo con ela.
   */
  const [follaAlto, setFollaAlto] = useState(0);
  /* ## O mapa aparta o que tapa a folla, e NON volve ao principio
   *
   * A primeira versión disto reencadraba Galicia enteira cada vez que a
   * folla mudaba de alto. E a folla muda de alto soa: ao pasar de zoom
   * 10,5 acéndese a microtoponimia, a lenda cambia, a folla medra... e o
   * mapa saltaba outra vez ao país enteiro. Facer zoom era imposible.
   *
   * O erro estaba en usar `encadrar`, que REENCADRA. O que fai falla é
   * outra cousa moito máis pequena: mover só o RECHEO da cámara, que
   * despraza o que se ve sen tocar nin o zoom nin o que estabas a mirar.
   * O mapa aparta o cacho que a folla vai tapar, e nada máis. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo || !movil) return;
    const r = marxe();
    m.easeTo({ padding: r, duration: reducido ? 0 : 320 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [follaAlto, movil, listo]);

  useEffect(() => {
    const raiz = document.querySelector("main.atlas") as HTMLElement | null;
    if (!raiz) return;
    const folla = () => document.querySelector(".ins-baixo");
    /* A escala mídese polo mesmo motivo ca a folla: a atribución muda de
       unha liña a dúas segundo as capas acesas, e a lingüeta que vai xusto
       enriba tiña escrito un 59 a man que ás veces era 45 e ás veces 70.
       Un número escrito a man entre dúas caixas que medran é un oco brando
       hoxe e un solape mañá. */
    const banda = () => document.querySelector(".ins-escala");
    const medir = () => {
      const f = folla();
      /* Mídese desde o FONDO DA PANTALLA ata o teito da folla, non o alto
         da folla. Así entra tamén a barra de abaixo que hai debaixo dela,
         e todo o que se coloca con isto queda por riba das dúas sen ter
         que sumar nada a man. */
      const alto = f && getComputedStyle(f).position === "fixed"
        ? Math.max(0, Math.round(window.innerHeight
            - f.getBoundingClientRect().top)) : 0;
      raiz.style.setProperty("--baixo", `${alto}px`);
      const e = banda();
      if (e) {
        raiz.style.setProperty("--escala",
          `${Math.round(e.getBoundingClientRect().height)}px`);
      }
      /* ## Cando a folla sobe de máis, o que flota retírase
         A asa deixa subir a folla ata o oitenta e seis por cento, e iso
         está ben: quen a sobe é porque quere a folla, non o mapa. O que
         non pode pasar é que o carril da dereita e a tarxeta da escala
         suban con ela ata meterse debaixo da barra da marca.

         O límite mídese, non se escribe. Escribino primeiro (trescentos
         trinta, que é o que ocupa o carril grande máis a barra) e nun
         teléfono de seiscentos corenta acendíase SÓ, en repouso, porque
         alí o carril xa é máis pequeno: a pantalla abría co carril e a
         escala apagados sen que ninguén tocase nada. Un número que vale
         para unha pantalla non vale para as outras; o alto do carril
         está aí para preguntarllo. */
      const carril = document.querySelector(".ins-controis");
      const hCarril = carril?.getBoundingClientRect().height ?? 0;
      raiz.classList.toggle("folla-alta",
        alto > 0 && hCarril > 0
          && window.innerHeight - alto - 24 < 66 + hCarril);
      setFollaAlto(alto);
    };
    medir();
    const ro = new ResizeObserver(medir);
    const mo = new MutationObserver(() => {
      ro.disconnect();
      const f = folla(); if (f) ro.observe(f);
      const e = banda(); if (e) ro.observe(e);
      medir();
    });
    const f = folla();
    if (f) ro.observe(f);
    const e = banda();
    if (e) ro.observe(e);
    mo.observe(raiz, { childList: true, subtree: true });
    window.addEventListener("resize", medir);
    return () => {
      ro.disconnect(); mo.disconnect();
      window.removeEventListener("resize", medir);
    };
  }, []);

  /* ── o mapa ─────────────────────────────────────────────────────────── */
  useEffect(() => {
    if (!contedor.current || mapa.current) return;
    let vivo = true;

    (async () => {
      const [mascara, estilo] = await Promise.all([
        pedir<{ mask: GeoJSON.Feature; sil: GeoJSON.FeatureCollection }>("mascara"),
        fetch("/datos/atlas/estilo.json").then((r) => r.json()),
      ]);
      if (!vivo || !contedor.current) return;

      const m = new maplibregl.Map({
        container: contedor.current,
        style: estilo,
        bounds: CADRO,
        fitBoundsOptions: { padding: marxe() },
        maxBounds: LINDEIRO,
        minZoom: 6.4,
        maxZoom: 19,
        maxPitch: 0,
        pitchWithRotate: false,
        dragRotate: false,
        // Compacta a propósito: a obriga é citar, non ocupar o pé do mapa
        // con dúas liñas de texto corrido.
        attributionControl: { compact: true },
        // MapLibre nomea o seu lenzo «Map» e os seus botóns «Zoom in» e
        // «Zoom out». Nunha interface que está enteira en galego, iso
        // significa que a rexión principal da aplicación e os dous
        // controis máis usados son o único que se anuncia noutro idioma.
        locale: {
          "Map.Title": "Mapa de Galicia",
          "NavigationControl.ZoomIn": "Achegar",
          "NavigationControl.ZoomOut": "Afastar",
          "NavigationControl.ResetBearing": "Volver ao norte",
          "AttributionControl.ToggleAttribution": "Amosar as atribucións",
          "AttributionControl.MapFeedback": "Comentarios sobre o mapa",
          "ScaleControl.Meters": "m",
          "ScaleControl.Kilometers": "km",
        },
      });
      mapa.current = m;
      m.touchZoomRotate.disableRotation();
      // Sen NavigationControl: o zoom xa o dan os controis da casa abaixo
      // á dereita, e telos dúas veces era ter dous botóns iguais a dez
      // píxeles un do outro, un deles co estilo do sistema.
      m.keyboard.enable();

      m.on("load", async () => {
        // As etiquetas do estilo base rebandábanse contra a máscara: fóra
        // todas, e debuxamos as nosas, que só coñecen Galicia.
        for (const capa of m.getStyle().layers) {
          if (capa.type === "symbol") m.setLayoutProperty(capa.id, "visibility", "none");
        }
        /* As capas de fondo NON declaran aquí a súa atribución.
           MapLibre xunta a de todas as fontes engadidas, acesas ou non, e
           o pé do mapa dicía o crédito enteiro do relevo (cen caracteres
           que esixe Tilezen palabra por palabra) mesmo coa lámina posta e
           o relevo apagado. Un crédito que se dá sen usar o dato non é
           máis honesto: é ruído que fai que non se lea o que si se está a
           usar. Van á liña de abaixo á esquerda, que xa di de onde vén o
           que se ve, e aparecen cando a súa capa acende. */
        m.addSource("dem", { type: "raster-dem", tiles: [TERRARIUM],
          encoding: "terrarium", tileSize: 256, maxzoom: 12 });
        // O sombreado acende ao achegarse. De lonxe non achega case nada e
        // en cambio deixaba ver as costuras entre teselas do modelo de
        // elevación: un rectángulo pálido no suroeste que non era un dato,
        // era o bordo dunha tesela. Ao interpolar a exaxeración desde cero,
        // a costura desaparece e o relevo aparece cando de verdade se ve.
        m.addLayer({ id: "sombra", type: "hillshade", source: "dem", minzoom: 7.4,
          paint: {
            "hillshade-exaggeration":
              ["interpolate", ["linear"], ["zoom"], 7.4, 0, 9, .28, 11, .45],
            "hillshade-shadow-color": "#9cb9cf",
            "hillshade-highlight-color": "#ffffff",
            "hillshade-accent-color": "#cfdfeb" } });
        // Dúas capas de satélite: o mundial por baixo cobre o mar e o zoom
        // máis fondo, e o PNOA por riba manda onde hai voo, que é toda
        // Galicia e a 25 cm por píxel.
        m.addLayer({ id: "sat", type: "raster",
          source: { type: "raster", tiles: [GIBS], tileSize: 256, maxzoom: 8 },
          paint: { "raster-opacity": 0 } });
        m.addLayer({ id: "pnoa", type: "raster",
          source: { type: "raster", tiles: [PNOA], tileSize: 256, maxzoom: 20 },
          paint: { "raster-opacity": 0, "raster-resampling": "linear" } });
        // E o mesmo sitio setenta anos antes, por riba. Esvaécese cara ao
        // de hoxe co control do ano: a graza está en que non hai dous
        // mapas, hai un que muda debaixo do dedo.
        m.addLayer({ id: "voo56", type: "raster",
          source: { type: "raster", tiles: [VOO56], tileSize: 256, maxzoom: 18 },
          paint: { "raster-opacity": 0, "raster-resampling": "linear" } });
        for (const id of ["sat", "pnoa"]) {
          m.setPaintProperty(id, "raster-opacity-transition", { duration: 700 });
        }
        // O de 1956 non leva transición: se a levase, arrastrar o control
        // sería nadar en melaza. A resposta ten que ser inmediata.
        m.setPaintProperty("voo56", "raster-opacity-transition", { duration: 0 });

        m.addSource("mask", { type: "geojson", data: mascara.mask });
        /* O que hai fóra de Galicia existe, e vese.

           Isto pintaba un veo OPACO por riba de España, Portugal e o mar, e
           o resultado era Galicia flotando nun baleiro branco: un país sen
           veciños e sen costa, que ademais é falso. O mar é a metade do que
           explica este país.

           Agora é un veo translúcido e vai DENTRO do lenzo, debaixo dos
           nomes e dos puntos. Houbo unha tempada un desenfoque en CSS por
           riba, recortado á silueta, e había que velo caer: calquera cousa
           que cruzase a costa quedaba rebandada polo recorte. O nome de
           Ferrol lía «errol» porque o efe caía sobre a súa ría, os faros e
           as lonxas eran medio punto nítido e medio borrón, e os botóns do
           mapa que quedaban debaixo saían desenfocados enteiros. Un veo que
           vai debaixo do que hai que ler non pode cortar nada. */
        /* O veo non é do mesmo gris ca dentro.

           Coa primeira proba o de fóra víase, pero Galicia non destacaba:
           o mapa base pinta o veo a #eaeae9 e o papel a #f4f4f3, e a
           diferenza é de cinco puntos de luz. Un veo translúcido do mesmo
           gris non aparta nada.

           Así que o veo é máis escuro e máis forte, un chisco máis desde
           que xa non hai desenfoque que axude a apartar. O de fóra segue
           lexible (a costa, a raia, as vilas de Asturias) e deixa de
           competir. */
        /* E o veo esvaécese ao achegarse.
           A zoom de país o veo é o que fai que Galicia se recorte. A zoom
           de rúa non fai falla, porque xa non se está a mirar un país
           senón unha vila, e alí o único que fai é meterse na praia: o
           bordo da máscara segue os lindes municipais, que saen ao mar por
           rectas, e o de dentro e o de fóra da mesma area quedan un
           lavado e o outro non. */
        m.addLayer({ id: "mask", type: "fill", source: "mask",
          paint: { "fill-color": "#c3c9c9",
            "fill-opacity": ["interpolate", ["linear"], ["zoom"],
              10, 0.74, 12.5, 0] } });
        // ── O contorno do país ────────────────────────────────────────
        //
        // Había aquí dúas liñas azuis de 24 e 8 píxeles cun desenfoque de
        // 26 e 10, e eran o que máis chamaba a atención da pantalla. Non
        // dicían nada: só facían que a beira de Galicia parecese
        // desenfocada, e nun sitio que vai de precisión iso é o peor que
        // se pode suxerir.
        //
        // Queda unha soa liña, fina e escura, que é como se debuxa un
        // contorno nunha lámina. O que separa Galicia do resto non é un
        // resplandor: é o veo que xa cobre o de fóra.
        /* A silueta sae dos mesmos aneis da máscara e non dun segundo
           campo no ficheiro. Escribíanse os dous, cos mesmos sete mil
           vértices, e ao afinar a costa iso serían douscentos setenta
           quilobytes para debuxar dúas veces o mesmo contorno. */
        const aneis = ((mascara.mask.geometry as GeoJSON.Polygon)
          .coordinates).slice(1).map((anel) => [[...anel].reverse()]);
        m.addSource("sil", { type: "geojson", data: {
          type: "FeatureCollection",
          features: aneis.map((coordinates) => ({
            type: "Feature" as const, properties: {},
            geometry: { type: "Polygon" as const, coordinates },
          })),
        } as GeoJSON.FeatureCollection });
        m.addLayer({ id: "sil", type: "line", source: "sil",
          paint: { "line-color": "#8f8f8e", "line-opacity": .9, "line-width": 1 } });

        // A atribución nace compacta e ABERTA, así que ocupaba dúas liñas
        // de texto corrido no pé do mapa. Péchase ao cargar: segue estando
        // enteira detrás do seu botón, que é para o que existe o modo
        // compacto. Citar é obrigatorio; ocupar o pé do mapa non.
        contedor.current?.querySelector(".maplibregl-ctrl-attrib")
          ?.classList.remove("maplibregl-compact-show");

        const cc = await fetch("/datos/concellos.geojson").then((r) => r.json());
        m.addSource("concellos", { type: "geojson", data: cc, promoteId: "ine" });
        m.addLayer({ id: "cc-recheo", type: "fill", source: "concellos",
          paint: { "fill-color": ["case",
              ["boolean", ["feature-state", "zona"], false], "#6fb0dd",
              // O realce ao pasar por riba era case branco sobre branco.
              // Nun mapa en grises pode ser máis firme sen berrar.
              ["boolean", ["feature-state", "hover"], false], "#d8dcde",
              "rgba(255,255,255,0)"],
            "fill-opacity": .68 } });
        m.setPaintProperty("cc-recheo", "fill-color-transition", { duration: 200 });
        m.addLayer({ id: "cc-sel", type: "line", source: "concellos",
          paint: { "line-color": "#3b98d8", "line-width": 3,
            "line-opacity": ["case", ["boolean", ["feature-state", "sel"], false], 1, 0] } });
        m.setPaintProperty("cc-sel", "line-opacity-transition", { duration: 300 });
        // ── Os lindes dos 313 concellos ───────────────────────────────
        //
        // Eran azuis (#9dbdd6) a opacidade 0,8, e nun mapa gris convertíanse
        // no elemento máis forte da pantalla: unha rede de trescentas
        // trece celas debuxada por riba de todo o demais.
        //
        // Un linde administrativo é contexto, non contido. Pasa a fío
        // neutro e moi tenue de lonxe, e vaise afirmando ao achegarse, que
        // é cando de verdade se quere saber onde acaba un concello.
        m.addLayer({ id: "cc-bordo", type: "line", source: "concellos",
          paint: { "line-color": "#a8a8a7",
            "line-width": ["interpolate", ["linear"], ["zoom"], 6, .4, 10, 1],
            "line-opacity": ["interpolate", ["linear"], ["zoom"],
              6, .25, 8, .45, 11, .8] } });

        const etiq = await pedir<[string, number, number, number][]>("etiquetas");
        m.addSource("nomes", { type: "geojson", data: { type: "FeatureCollection",
          features: etiq.map(([n, lon, lat, ch]) => ({ type: "Feature" as const,
            properties: { n, ch }, geometry: { type: "Point" as const, coordinates: [lon, lat] } })) } });
        m.addLayer({ id: "pto-cidade", type: "circle", source: "nomes",
          filter: ["==", ["get", "ch"], 1],
          paint: { "circle-radius": 2.6, "circle-color": "#2f2f2e",
            "circle-stroke-color": "#fff", "circle-stroke-width": 1.4 } });
        for (const [id, ch, minzoom, size, color] of [
          // A tinta do mapa, non un azul: nunha lámina en grises un nome
          // en azul lese como un dato, e o nome dunha cidade non o é.
          ["nome-cidade", 1, 0, 13, "#2f2f2e"],
          ["nome-vila", 2, 8, 11, "#4c4c4b"],
          ["nome-resto", 3, 9.4, 12, "#5d5d5c"],
        ] as [string, number, number, number, string][]) {
          m.addLayer({ id, type: "symbol", source: "nomes", minzoom,
            filter: ["==", ["get", "ch"], ch],
            layout: { "text-field": ["get", "n"],
              "text-font": [ch === 1 ? "Noto Sans Bold" : "Noto Sans Regular"],
              "text-size": ch === 1
                ? ["interpolate", ["linear"], ["zoom"], 6.5, 13, 10, 17] : size,
              ...(ch === 1 ? { "text-offset": [0, .7], "text-anchor": "top" } : {}) },
            paint: { "text-color": color, "text-halo-color": "#eef4f9", "text-halo-width": 1.5 } });
        }

        // As fontes baleiras que se enchen ao pedir cada categoría
        for (const id of ["lendas", "persoas", "micro", "destacados"]) {
          m.addSource(id, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        }
        m.addLayer({ id: "micro-pto", type: "circle", source: "micro", minzoom: 10.5,
          paint: { "circle-radius": 1.7, "circle-color": "#7b93a6", "circle-opacity": .55 } });
        m.addLayer({ id: "micro-nome", type: "symbol", source: "micro", minzoom: 12.2,
          layout: { "text-field": ["get", "n"], "text-font": ["Noto Sans Regular"],
            "text-size": 10.5, "text-offset": [0, .75], "text-anchor": "top" },
          paint: { "text-color": "#55707f", "text-halo-color": "#eef4f9", "text-halo-width": 1.2 } });
        m.addLayer({ id: "lendas", type: "circle", source: "lendas",
          paint: { "circle-color": ["get", "c"],
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 6, 2.2, 10, 4.6, 13, 7.5],
            "circle-opacity": ["interpolate", ["linear"], ["zoom"], 7, .6, 11, .94],
            "circle-stroke-color": "#fff",
            "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 7, 0, 10, .5, 12, .8] } });
        /* Os destacados. O raio non é decoración: crece co chanzo da
           declaración, así que a Torre de Hércules ocupa máis ca unha praia
           sen declarar. É a mesma información que a lista, e non outra. */
        m.addLayer({ id: "destacados", type: "circle", source: "destacados",
          paint: { "circle-color": ["get", "c"],
            "circle-radius": ["interpolate", ["linear"], ["zoom"],
              6, ["+", 2.4, ["*", 1.6, ["get", "r"]]],
              10, ["+", 4.2, ["*", 2.6, ["get", "r"]]],
              13, ["+", 6.5, ["*", 4, ["get", "r"]]]],
            "circle-opacity": ["interpolate", ["linear"], ["zoom"], 7, .72, 11, .95],
            "circle-stroke-color": "#fff",
            "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 7, .4, 12, 1.1] } });
        m.addLayer({ id: "destacados-nome", type: "symbol", source: "destacados",
          minzoom: 9,
          /* Só se lle pon nome ao que ten declaración. Mil cen etiquetas
             nunha pantalla non son mil cen nomes: son unha mancha. */
          filter: [">", ["get", "r"], 0],
          layout: { "text-field": ["get", "n"], "text-font": ["Noto Sans Regular"],
            "text-size": 11, "text-offset": [0, 1], "text-anchor": "top",
            "text-optional": true },
          paint: { "text-color": LAMINA.tinta, "text-halo-color": LAMINA.papel,
            "text-halo-width": 1.6 } });
        m.addLayer({ id: "persoas", type: "circle", source: "persoas",
          paint: { "circle-color": ["get", "c"],
            "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 2.4, 10, 4.4, 13, 7],
            "circle-opacity": ["interpolate", ["linear"], ["zoom"], 7, .58, 11, .9],
            "circle-stroke-color": "#fff",
            "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 7, 0, 10, .5, 12, .8] } });

        // As fontes nacen baleiras e énchense cando alguén acende os
        // camiños. Baixar os seus kilobytes no arranque para unha capa que
        // nace invisible era pagar por nada.
        //
        // Son DÚAS fontes: a rede oficial do IGN, etapa a etapa, por
        // debaixo, e os trazados declarados BIC do IDEG por riba, que en
        // Galicia manda o expediente. As dúas píntanse coa mesma táboa de
        // cores por camiño, así que onde se solapan non se contradín.
        m.addSource("caminos-eu", { type: "geojson",
          attribution: "CC BY 4.0 scne.es",
          data: { type: "FeatureCollection", features: [] } });
        m.addLayer({ id: "caminos-eu-casco", type: "line", source: "caminos-eu",
          paint: { "line-color": "#ffffff",
            "line-width": ["interpolate", ["linear"], ["zoom"], 3, 3.2, 7, 4, 12, 5],
            "line-opacity": 0 } });
        m.addLayer({ id: "caminos-eu", type: "line", source: "caminos-eu",
          paint: { "line-color": COR_CAMIÑO,
            "line-width": ["interpolate", ["linear"], ["zoom"], 3, 1.7, 7, 2.2, 12, 3],
            "line-opacity": 0 } });
        m.addSource("caminos", { type: "geojson",
          data: { type: "FeatureCollection", features: [] } });
        m.addLayer({ id: "caminos-halo", type: "line", source: "caminos",
          paint: { "line-color": "#ffffff", "line-width": 4.8,
            "line-opacity": 0 } });
        m.addLayer({ id: "caminos", type: "line", source: "caminos",
          paint: { "line-color": COR_CAMIÑO, "line-width": 2.6, "line-opacity": 0 } });
        for (const id of ["caminos", "caminos-halo", "caminos-eu", "caminos-eu-casco"]) {
          m.setPaintProperty(id, "line-opacity-transition", { duration: 800 });
        }

        for (const [id, cfg] of Object.entries(CAPAS)) {
          m.addSource(`cp-${id}`, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
          m.addLayer({ id: `cp-${id}`, type: "circle", source: `cp-${id}`,
            paint: { "circle-color": cfg.cor,
              "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 2, 10, 3.6, 13, 6.5],
              // De lonxe amoréanse: mil puntos nun palmo de pantalla e dous de cada
              // tres desaparecen debaixo doutro. Con algo de transparencia a
              // amoreación deixa de ser un punto e pasa a ser unha mancha máis
              // escura, que é información. De preto vólvense opacos, que é
              // cando importa distinguir un do outro.
              "circle-opacity": ["interpolate", ["linear"], ["zoom"], 7, .55, 11, .9],
              "circle-stroke-color": "#fff",
              "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 7, 0, 10, .6, 12, 1] } });
        }

        // ── o que se está a caer ────────────────────────────────────
        //
        // Unha soa capa con dúas cores, e non dúas capas: o que cambia
        // entre «malo» e «moi malo» é a gravidade do mesmo feito, non a
        // categoría. Píntase pola propiedade da feición.
        //
        // E vai enriba de todo o demais a propósito. Cando se acende,
        // apaga as outras capas (ver `acenderRisco`), así que non hai nada
        // que tapar; pero se algún día conviven, o que se cae mándalles.
        m.addSource("cp-risco", { type: "geojson",
          data: { type: "FeatureCollection", features: [] } });
        m.addLayer({ id: "cp-risco", type: "circle", source: "cp-risco",
          paint: {
            "circle-color": ["case", ["==", ["get", "moi"], true],
                             RISCO.moi.cor, RISCO.malo.cor],
            // O que está moi mal debúxase máis grande. A cor xa o distingue,
            // pero unha lista de avisos ten que ter xerarquía tamén de lonxe,
            // cando as cores aínda non se separan.
            "circle-radius": ["interpolate", ["linear"], ["zoom"],
              7, ["case", ["==", ["get", "moi"], true], 3.2, 2.2],
              10, ["case", ["==", ["get", "moi"], true], 5.4, 3.6],
              13, ["case", ["==", ["get", "moi"], true], 9, 6.5]],
            "circle-opacity": ["interpolate", ["linear"], ["zoom"], 7, .6, 11, .92],
            "circle-stroke-color": "#fff",
            "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 7, 0, 10, .6, 12, 1] } });

        /* O anel do escollido. A ÚLTIMA capa de puntos que se engade, para
           que quede por riba de todas: cando alguén preme un lugar na
           lista, o mapa ten que dicir CAL é, non só voar cara a el. */
        m.addSource("sel", { type: "geojson",
          data: { type: "FeatureCollection", features: [] } });
        m.addLayer({ id: "sel-halo", type: "circle", source: "sel",
          paint: { "circle-color": ["get", "c"],
            "circle-opacity": .22,
            "circle-radius": ["interpolate", ["linear"], ["zoom"],
              7, 11, 12, 17, 15, 22] } });
        m.addLayer({ id: "sel-anel", type: "circle", source: "sel",
          paint: { "circle-opacity": 0,
            "circle-radius": ["interpolate", ["linear"], ["zoom"],
              7, 7, 12, 11, 15, 14],
            "circle-stroke-color": "#ffffff",
            "circle-stroke-width": 2.5 } });

        for (const capa of ["lendas", "persoas", "destacados", "cp-risco",
                            ...Object.keys(CAPAS).map((k) => `cp-${k}`)]) {
          m.on("mousemove", capa, (e) => {
            const f = e.features?.[0];
            if (!f || !cartela.current) return;
            const pr = f.properties as Record<string, string>;
            const c = cartela.current;
            (c.querySelector(".n") as HTMLElement).textContent = pr.n || "(sen nome)";
            (c.querySelector(".s") as HTMLElement).textContent = pr.s || pr.o || pr.t || "";
            c.style.borderLeftColor = pr.c || "#3b98d8";
            c.style.left = `${Math.min(e.point.x + 14, window.innerWidth - 250)}px`;
            c.style.top = `${e.point.y - 42}px`;
            c.classList.add("vivo");
            m.getCanvas().style.cursor = "pointer";
          });
          m.on("mouseleave", capa, () => {
            cartela.current?.classList.remove("vivo");
            m.getCanvas().style.cursor = "";
          });
          // ── PANEIS TÁCTILES ──────────────────────────────────────────
          //
          // Ata aquí, os trinta mil puntos con nome do mapa só se podían
          // ler pasando o rato por riba. Nun teléfono non existe o
          // `mousemove`, así que Cultura, Lendas, A Nosa Xente e
          // Gastronomía eran manchas de cor mudas: catro categorías
          // enteiras sen a súa función principal. E con teclado ou lector
          // de pantalla, o mesmo.
          //
          // O clic abre unha ficha ancorada, que non foxe co punteiro,
          // que se pecha e que se anuncia. É a mesma información que dá a
          // cartela do rato, servida dun xeito que non esixe rato.
          m.on("click", capa, (e) => {
            const f = e.features?.[0];
            if (!f) return;
            const pr = f.properties as Record<string, string>;
            setPunto({
              n: pr.n || "(sen nome)",
              s: pr.s || pr.o || pr.t || "",
              cor: pr.c || "#3b98d8",
              // Se o punto trae ficha, a etiqueta leva á páxina de
              // verdade: a gravación do APOI, ou a biografía da persoa na
              // Galipedia (antes ligaba á portada da wiki, que non di
              // nada de ninguén).
              url: !pr.u ? undefined
                : capa === "persoas" ? ligazonPersoa(pr.u)
                  : `${APOI_FICHA}${pr.u}`,
              lonlat: (f.geometry as GeoJSON.Point).coordinates as [number, number],
              capa: CAPAS[capa.replace(/^cp-/, "")]?.nome
                    ?? (capa === "cp-risco" ? "Patrimonio en risco"
                        : capa === "persoas" ? "Persoa con biografía"
                                             : "Lugar cunha lenda no nome"),
            });
            setAviso(`${pr.n || "Punto sen nome"}. ${pr.s || pr.o || pr.t || ""}`);
          });
        }

        m.on("mousemove", "cc-recheo", (e) => {
          const f = e.features?.[0];
          if (!f) return;
          const ine = String(f.id);
          m.getCanvas().style.cursor = "pointer";
          if (hoverRef.current && hoverRef.current !== ine) {
            m.setFeatureState({ source: "concellos", id: hoverRef.current }, { hover: false });
          }
          hoverRef.current = ine;
          m.setFeatureState({ source: "concellos", id: ine }, { hover: true });
        });
        m.on("mouseleave", "cc-recheo", () => {
          if (hoverRef.current) {
            m.setFeatureState({ source: "concellos", id: hoverRef.current }, { hover: false });
          }
          hoverRef.current = null;
          m.getCanvas().style.cursor = "";
        });

        setEstado("Erguendo o relevo");
        /* «Listo» chega co evento `idle`, que só se dispara cando MapLibre
           acabou de pedir teselas. E as teselas veñen de tres servidores
           alleos: o modelo de elevación de Amazon, o satélite de ArcGIS e o
           PNOA do IGN. Se calquera deles non responde, `idle` non chega
           nunca.

           Cando isto tapaba a pantalla cunha portada, iso significaba a
           páxina enteira inutilizable por un servidor de fóra. Agora só
           significaría un pé que segue dicindo que está a debuxar, pero o
           reloxo queda igual: aos oito segundos dáse por listo. O mapa xa
           está debuxado co que teña. */
        let aberta = false;
        const abrir = () => {
          if (aberta) return;
          aberta = true;
          setListo(true);
          // A marca que agarda a porta de rendemento. Medir contra
          // «networkidle» daba 105 kB e seis peticións, porque o lenzo de
          // MapLibre aparece antes de que se pidan os concellos, as
          // etiquetas e os camiños: trescentos kB non se contaban.
          (window as unknown as { __atlasListo?: boolean }).__atlasListo = true;
        };
        m.once("idle", abrir);
        const reloxo = setTimeout(abrir, 8000);
        m.once("idle", () => clearTimeout(reloxo));
      });
    })();

    return () => { vivo = false; mapa.current?.remove(); mapa.current = null; };
  }, []);

  const hoverRef = useRef<string | null>(null);

  /* A burbulla mídese do botón real: así non hai que manter dúas verdades
     sobre onde empeza cada categoría. */
  useEffect(() => {
    const medir = () => {
      const n = navRef.current;
      if (!n) return;
      const i = CATEGORIAS.findIndex((c) => c.id === cat);
      const b = n.querySelectorAll("button")[i] as HTMLElement | undefined;
      if (b) setBurb({ left: b.offsetLeft, width: b.offsetWidth });
    };
    medir();
    const t = setTimeout(medir, 260);   // as fontes cambian o ancho ao cargar
    addEventListener("resize", medir);
    return () => { clearTimeout(t); removeEventListener("resize", medir); };
  }, [cat]);

  /* ── datos de arranque ───────────────────────────────────────────────── */
  useEffect(() => {
    pedir<Record<string, EstadoConcello>>("concellos").then(setSt);
    // O índice das capas: só os recontos. Chega para ensinar cantos hai sen
    // baixar un só punto.
    pedir<{ capas: Record<string, number>; patTotal: number }>("capas")
      .then(setCapasConta).catch(() => {});
    pedir<Record<string, [number, number]>>("centroides").then(setCent);
    pedir<Record<string, [number, number][]>>("censos").then(setCensos);
    pedir<Busca[]>("busca").then(setBusca);
    // Quince kB, e baixan de saída: sen isto ningunha capa pode dicir de
    // onde vén, e unha capa sen fonte non se debería debuxar.
    pedir<FollaFontes>("fontes").then(setFontes);
    pedir<Conta>("conta").then(setCifras);
  }, []);

  /* ── as capas: un compoñente, moitas fontes ──────────────────────────── */

  /** O verquido que está en marcha en cada capa, para poder cancelalo. */
  const verquidos = useRef<Record<string, number>>({});

  const verterCapa = useCallback((id: string, acesa: boolean) => {
    const m = mapa.current;
    const src = m?.getSource(`cp-${id}`) as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    // Un verquido novo cancela o anterior desta mesma capa. Sen isto,
    // acender e apagar dúas veces deixaba dúas animacións vivas escribindo
    // por riba unha da outra na mesma fonte.
    if (verquidos.current[id]) {
      cancelAnimationFrame(verquidos.current[id]);
      delete verquidos.current[id];
    }
    const pts = capasDat[id];
    if (!acesa || !pts) { src.setData({ type: "FeatureCollection", features: [] }); return; }
    const feats = pts.map(([lon, lat, n, t, u]) => ({ type: "Feature" as const,
      properties: { n, s: t || CAPAS[id].nome, c: CAPAS[id].cor,
        ...(u ? { u } : {}) },
      geometry: { type: "Point" as const, coordinates: [lon, lat] } }));
    if (reducido) { src.setData({ type: "FeatureCollection", features: feats }); return; }
    const t0 = performance.now();
    const paso = (t: number) => {
      const u = Math.min(1, (t - t0) / 700);
      src.setData({ type: "FeatureCollection", features: feats.slice(0, Math.round(feats.length * u)) });
      if (u < 1) verquidos.current[id] = requestAnimationFrame(paso);
      else delete verquidos.current[id];
    };
    verquidos.current[id] = requestAnimationFrame(paso);
  }, [capasDat, reducido]);

  /** Pide unha capa se aínda non se pediu. Só unha vez por capa. */
  const pedirCapa = useCallback(async (id: string) => {
    if (capasDat[id] || pedindo.current[id]) return;
    pedindo.current[id] = true;
    const d = await pedir<{ puntos: Punto[] }>(`capas/${id}`).catch(() => null);
    if (d?.puntos) setCapasDat((v) => ({ ...v, [id]: d.puntos }));
  }, [capasDat]);

  /** Ao acender unha capa, pídese. */
  useEffect(() => {
    for (const id of Object.keys(capasOn)) if (capasOn[id]) pedirCapa(id);
  }, [capasOn, pedirCapa]);

  /**
   * Só se verte o que cambiou.
   *
   * O efecto percorría as nove capas en cada cambio e `verterCapa` non
   * distinguía entre unha capa que acaba de acender e unha que xa estaba
   * acesa: sempre reiniciaba a animación desde cero. Así que acender os
   * oitenta e sete museos volvía baleirar e reencher os catorce mil
   * douscentos setenta e dous puntos de patrimonio ao lado, corenta e seis
   * mil feicións reserializadas para nada. O mapa baixaba a 32 fps e
   * conxelábase un cuarto de segundo.
   */
  const capasAntes = useRef<Record<string, boolean>>({});
  useEffect(() => {
    for (const id of Object.keys(CAPAS)) {
      const agora = !!capasOn[id];
      if (agora === !!capasAntes.current[id]) continue;
      verterCapa(id, agora);
    }
    capasAntes.current = { ...capasOn };
  }, [capasOn, verterCapa]);

  /**
   * O que se está a caer, vertido no mapa.
   *
   * Non pasa por `verterCapa` porque non vén de `capas.json`: vén do
   * ficheiro de estado, e cada punto leva a súa gravidade dentro para que
   * a pinte a propia capa.
   */
  useEffect(() => {
    const m = mapa.current;
    const src = m?.getSource("cp-risco") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    if (!riscoOn || !estadoPat) {
      src.setData({ type: "FeatureCollection", features: [] });
      return;
    }
    src.setData({
      type: "FeatureCollection",
      features: estadoPat.pezas.map((p) => ({
        type: "Feature" as const,
        properties: {
          n: p.n || "(sen nome)",
          // A cartela do rato le `s`: dise o tipo e o estado, que é o que
          // se veu buscar. Sen o estado sería a mesma cartela ca calquera
          // outra capa e a capa non diría o que vén dicir.
          s: [p.tipo, p.cons === "Moi malo" ? "en moi mal estado" : "en mal estado",
              p.maleza === "Si" ? "con maleza enriba" : null]
            .filter(Boolean).join(" · "),
          c: p.cons === "Moi malo" ? RISCO.moi.cor : RISCO.malo.cor,
          moi: p.cons === "Moi malo",
        },
        geometry: { type: "Point" as const, coordinates: [p.lon, p.lat] },
      })),
    });
  }, [riscoOn, estadoPat, listo]);

  /**
   * Acender isto apaga o demais, e ao revés.
   *
   * Non é comodidade: é o que fai que a cor poida ser a que ten que ser.
   * As nove capas ocupan todo o rango cálido e a porta de cor tumbou oito
   * tons de aviso seguidos. Se nunca están á vez, o problema desaparece,
   * e ademais é o correcto: isto non é unha capa máis, é outra pregunta.
   */
  const acenderRisco = useCallback(async () => {
    if (!estadoPat) {
      const d = await fetch("/datos/estado-patrimonio.json")
        .then((r) => (r.ok ? r.json() : null)).catch(() => null);
      if (d) setEstadoPat(d as EstadoPatrimonio);
    }
    setRiscoOn((v) => {
      if (!v) setCapasOn({});
      return !v;
    });
  }, [estadoPat]);

  /** Acender calquera outra capa apaga o que se cae. */
  useEffect(() => {
    if (riscoOn && Object.values(capasOn).some(Boolean)) setRiscoOn(false);
  }, [capasOn, riscoOn]);

  /** Ao chegar os datos hai que verter o que xa estaba aceso agardando. */
  useEffect(() => {
    for (const id of Object.keys(CAPAS)) if (capasOn[id] && capasDat[id]) verterCapa(id, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [capasDat]);

  /* O anel segue ao punto escollido, e vaise con el. O fito da historia
     tamén o leva: é o símbolo que di ONDE pasou o que se está a ler. */
  useEffect(() => {
    const src = mapa.current?.getSource("sel") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    const lg = cat === "historia"
      ? fitoSel?.lugares?.find((l) => l.lon != null && l.lat != null) : null;
    const marca: { pos: [number, number]; cor: string } | null =
      punto?.lonlat ? { pos: punto.lonlat, cor: punto.cor }
        : lg ? { pos: [lg.lon!, lg.lat!], cor: HISTORIA_COR } : null;
    src.setData({
      type: "FeatureCollection",
      features: marca ? [{
        type: "Feature" as const,
        properties: { c: marca.cor },
        geometry: { type: "Point" as const, coordinates: marca.pos },
      }] : [],
    });
  }, [punto, fitoSel, cat]);

  /* ── lendas e persoas ────────────────────────────────────────────────── */
  useEffect(() => {
    const src = mapa.current?.getSource("lendas") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    if (cat !== "lendas") { src.setData({ type: "FeatureCollection", features: [] }); return; }
    const feats = lendas.filter(([k]) => lendasOn[k]).map(([k, n, lon, lat]) => ({
      type: "Feature" as const,
      properties: { n, s: "topónimo real · RAG", c: LENDAS_COR[k] },
      geometry: { type: "Point" as const, coordinates: [lon, lat] } }));
    src.setData({ type: "FeatureCollection", features: feats });
  }, [cat, lendas, lendasOn]);

  /* O coach sae unha vez. Quen volve non ten que volver despedilo, e quen
     o pechou a medias tampouco: pechar é decidir. */
  useEffect(() => {
    if (!listo || incrustado) return;
    try {
      if (!window.localStorage.getItem("gos-coach")) setCoach(0);
    } catch { /* sen localStorage non hai coach, e non pasa nada */ }
  }, [listo, incrustado]);

  const despedirCoach = useCallback(() => {
    setCoach(-1);
    try { window.localStorage.setItem("gos-coach", "visto"); } catch { }
  }, []);

  /* ── O estado vive na URL ──────────────────────────────────────────────
     
     Sen isto non se podería enviar a ninguén o que estás a ver. Abrías
     Lendas en Ourense en 1936 e o que podías compartir era a portada, e
     quen o abrise vía o mapa de inicio.
     
     Iso non é un detalle de comodidade: **unha afirmación que non se pode
     sinalar non se pode discutir**. Un atlas cuxas pantallas non teñen
     enderezo é un atlas que non se pode citar.
     
     `pushState` para o que é unha decisión (a lente, o lugar, o modo) e
     `replaceState` para o que se arrastra (o ano), que se non o botón de
     volver atrás acaba tendo cincocentas paradas dun arrastre. */
  const primeira = useRef(true);
  const restaurado = useRef(false);
  useEffect(() => {
    if (typeof window === "undefined" || !restaurado.current) return;
    const u = new URLSearchParams();
    if (cat !== "terra") u.set("lente", cat);
    if (escolla) u.set("lugar", escolla);
    if (ano !== 2026) u.set("ano", String(ano));
    if (base !== "vector") u.set("mapa", base);
    const nova = u.toString() ? `?${u}` : window.location.pathname;
    if (nova === window.location.search || (!u.toString() && !window.location.search)) return;
    // O ano arrástrase: substitúese en vez de apilarse.
    window.history[primeira.current ? "replaceState" : "pushState"]({}, "", nova);
    primeira.current = false;
  }, [cat, escolla, ano, base]);

  /* E ao abrir, restáurase. Sen isto a URL escríbese e non serve para
     nada, que é peor ca non tela: promete algo que non cumpre. */
  useEffect(() => {
    if (typeof window === "undefined" || !listo) return;
    const aplicar = () => {
      restaurado.current = true;
      const u = new URLSearchParams(window.location.search);
      const l = u.get("lente");
      if (l && CATEGORIAS.some((c) => c.id === l)) {
        irA(l as Categoria); setSecAberta(true);
      }
      const b = u.get("mapa");
      if (b && ["vector", "satelite", "relevo"].includes(b)) {
        setBase(b); setOrto(b === "satelite"); setRelevo(b === "relevo");
      }
      const a = Number(u.get("ano"));
      if (a >= 1 && a <= 2026) setAno(a);
      const lu = u.get("lugar");
      if (lu && /^\d{5}$/.test(lu)) escoller(lu);
    };
    aplicar();
    window.addEventListener("popstate", aplicar);
    return () => window.removeEventListener("popstate", aplicar);
  }, [listo]);

  /* ── O segundo mapa: só 1956, e é o que se recorta ────────────────────
     
     MapLibre debuxa todas as capas nun só lenzo, así que non hai maneira de
     recortar unha soa: probeino cunha máscara CSS e o que desapareceu foi
     media Galicia enteira, non media capa.
     
     Así que o voo vai nun mapa aparte que non leva nada máis, sen
     interacción, e sincronízase co principal en cada movemento. Como
     comparten centro, zoom e proxección, os dous lados do divisor son o
     mesmo encadre ata o píxel. Sen iso non é unha comparación, son dúas
     fotos parecidas. */
  useEffect(() => {
    const m = mapa.current;
    const c = contedor56.current;
    if (!m || !listo || !c) return;
    if (!compara) {
      mapa56.current?.remove();
      mapa56.current = null;
      return;
    }
    /* A capa da outra beira do corte sae da escolla: a carta de Fontán vén
       do servizo da Xunta e todo o demais do WMS histórico do IGN, onde só
       cambia o nome da capa. O Fontán renderízase ao voo no servidor, así
       que pídese en teselas grandes e só dentro do cadro da carta: menos
       peticións é a diferenza entre velo e mirar un mapa a medio chegar. */
    const éFontán = compara === "fontan";
    const teselas = éFontán ? FONTAN : IGN_HISTORICO(compara);
    const atribucion = éFontán ? ATRIB_FONTAN
      : compara === "AMS_1956-1957" ? ATRIB_VOO56 : ATRIB_IGN_HISTORICO;
    const s = new maplibregl.Map({
      container: c,
      style: {
        version: 8, sources: {}, layers: [],
        glyphs: m.getStyle().glyphs,
      },
      center: m.getCenter(), zoom: m.getZoom(),
      bearing: m.getBearing(), pitch: m.getPitch(),
      interactive: false, attributionControl: false,
    });
    s.setPadding(m.getPadding());
    s.on("load", () => {
      s.addLayer({ id: "voo", type: "raster",
        source: {
          type: "raster", tiles: [teselas],
          tileSize: éFontán ? 512 : 256, maxzoom: éFontán ? 16 : 18,
          ...(éFontán ? { bounds: FONTAN_CADRO } : {}),
          attribution: atribucion,
        },
        paint: { "raster-resampling": "linear" } });
    });
    /* ## O RECHEO tamén hai que copialo, e é o que faltaba
       O mapa principal leva recheo: cando hai unha ficha aberta á dereita,
       `encadrar()` ponlle 470 px por ese lado para que o país non quede
       debaixo do panel. Ese recheo NON move o lenzo: move o centro dentro
       del. Así que `getCenter()` devolve un punto que o principal debuxa
       desprazado e o clon, sen recheo, debuxaba no medio.
       O resultado eran dous mapas do mesmo sitio cun desfase de medio
       recheo, e víase perfectamente: unha estrada chegaba ao divisor e
       seguía uns centos de metros máis arriba do outro lado.
       Con el copiado, os dous teñen a mesma proxección e o corte é un
       corte de verdade. */
    const seguir = () => {
      s.setPadding(m.getPadding());
      s.jumpTo({ center: m.getCenter(), zoom: m.getZoom(),
        bearing: m.getBearing(), pitch: m.getPitch() });
    };
    seguir();
    m.on("move", seguir);
    mapa56.current = s;
    return () => { m.off("move", seguir); s.remove(); mapa56.current = null; };
  }, [compara, listo]);

  /* ── Os destacados ─────────────────────────────────────────────────────
     O raio sae do chanzo da declaración: `r` vai de 0 (sen declaración) a 1
     (Patrimonio da Humanidade), e é o mesmo número que ordena a lista. Un
     mapa onde o tamaño diga unha cousa e a lista diga outra son dous mapas. */
  useEffect(() => {
    const src = mapa.current?.getSource("destacados") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    if (cat !== "destacados" || !destacados) {
      src.setData({ type: "FeatureCollection", features: [] }); return;
    }
    const chanzos = destacados.chanzos.length;
    const feats = destacados.lugares
      .filter((x) => destOn[x.fam])
      .map((x) => ({
        type: "Feature" as const,
        properties: {
          n: x.n, s: [x.dec, x.clase].filter(Boolean).join(" · "),
          c: DESTACADOS[x.fam]?.cor ?? DESTACADOS.declarado.cor,
          r: x.chanzo === null ? 0 : (chanzos - x.chanzo) / chanzos,
          q: x.q,
        },
        geometry: { type: "Point" as const, coordinates: [x.lon, x.lat] } }));
    src.setData({ type: "FeatureCollection", features: feats });
  }, [cat, destacados, destOn]);

  useEffect(() => {
    const src = mapa.current?.getSource("persoas") as maplibregl.GeoJSONSource | undefined;
    if (!src) return;
    if (cat !== "xente") { src.setData({ type: "FeatureCollection", features: [] }); return; }
    const feats = persoas.filter((p) => oficiosOn[p[4]]).map(([lon, lat, n, o, fam, a, ref]) => ({
      type: "Feature" as const,
      properties: { n, s: o + (a ? ` · ${a}` : ""), c: OFICIOS[fam].cor, u: ref ?? "" },
      geometry: { type: "Point" as const, coordinates: [lon, lat] } }));
    src.setData({ type: "FeatureCollection", features: feats });
  }, [cat, persoas, oficiosOn]);

  /* ── A MANCHA da despoboación ────────────────────────────────────────
     A forma «mancha» do plan de contidos: unha superficie tinguida por un
     valor. Aquí o valor é canto perdeu cada concello desde o seu propio
     máximo histórico, que é a única comparación xusta: un concello de mil
     veciños que perdeu o oitenta por cento conta o mesmo ca unha cidade. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!despoboacion || !demo) {
      if (m.getLayer("despob")) m.setPaintProperty("despob", "fill-opacity", 0);
      return;
    }
    if (!m.getLayer("despob")) {
      m.addLayer({ id: "despob", type: "fill", source: "concellos",
        paint: { "fill-opacity": 0 } }, "cc-bordo");
      m.setPaintProperty("despob", "fill-opacity-transition", { duration: 600 });
    }
    // A escala vai do azul (medra ou mantense) ao óxido (baleirouse).
    const paradas: (string | number)[] = [];
    for (const [ine, v] of Object.entries(demo.por_concello)) {
      paradas.push(ine, corDaPerda(v.perda));
    }
    m.setPaintProperty("despob", "fill-color",
      ["match", ["id"], ...paradas, "#e6edf3"] as never);
    m.setPaintProperty("despob", "fill-opacity", .82);
  }, [despoboacion, demo, listo]);

  /* ── A MANCHA da poboación actual ─────────────────────────────────────
     A outra pregunta sobre a mesma superficie: non canto perdeu, senón
     canta xente hai hoxe. A escala é logarítmica porque Galicia vai de
     Negueira (200 veciños) a Vigo (300.000): en escala lineal todo o país
     sería da cor de Negueira e dúas manchas da de Vigo.
     
     E é de grises, non dunha cor: a regra da casa é que a coropleta usa a
     escala neutra medida e a cor queda para o que significa outra cousa. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!pobOn) {
      if (m.getLayer("pobmap")) m.setPaintProperty("pobmap", "fill-opacity", 0);
      return;
    }
    if (!m.getLayer("pobmap")) {
      m.addLayer({ id: "pobmap", type: "fill", source: "concellos",
        paint: { "fill-opacity": 0 } }, "cc-bordo");
      m.setPaintProperty("pobmap", "fill-opacity-transition", { duration: 600 });
    }
    const paradas: (string | number)[] = [];
    for (const [ine, e] of Object.entries(st)) {
      const v = e.pob?.[1];
      if (!v) continue;
      paradas.push(ine, grisPob(v));
    }
    if (paradas.length) {
      m.setPaintProperty("pobmap", "fill-color",
        ["match", ["id"], ...paradas, "#e6edf3"] as never);
      m.setPaintProperty("pobmap", "fill-opacity", .78);
    }
  }, [pobOn, st, listo]);

  /* ── A mancha dunha denominación de orixe ─────────────────────────────
     Premer «Ribeiro» no panel pinta os seus concellos. A zona é a lista
     de concellos do prego oficial, que se comprobou contra a fonte
     transcrita en `data/manual/dop-ixp-concellos.csv`: as vinte e unha
     denominacións serven exactamente os concellos que o prego di. */
  const dopAntes = useRef<string[]>([]);
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    /* Por `feature-state` e non por filtro: é o mesmo mecanismo que xa
       acende o concello baixo o rato e o seleccionado, e non depende de
       como cada versión de MapLibre interprete un filtro con listas. */
    if (!m.getLayer("dop-zona")) {
      m.addLayer({ id: "dop-zona", type: "fill", source: "concellos",
        paint: { "fill-color": DOP_COR.recheo,
          "fill-opacity": ["case",
            ["boolean", ["feature-state", "dop"], false], .5, 0] } }, "cc-bordo");
      m.addLayer({ id: "dop-lin", type: "line", source: "concellos",
        paint: { "line-color": DOP_COR.bordo, "line-width": 1.6,
          "line-opacity": ["case",
            ["boolean", ["feature-state", "dop"], false], .9, 0] } }, "cc-bordo");
    }
    for (const ine of dopAntes.current) {
      m.setFeatureState({ source: "concellos", id: ine }, { dop: false });
    }
    const ines = dopSel
      ? Object.entries(st)
          .filter(([, s]) => (s.dop || []).includes(dopSel)).map(([i]) => i)
      : [];
    for (const ine of ines) {
      m.setFeatureState({ source: "concellos", id: ine }, { dop: true });
    }
    dopAntes.current = ines;
  }, [dopSel, st, listo]);

  /** Acender unha denominación apaga o resto da lente, coma sempre. */
  const acenderDop = useCallback((dn: string) => {
    setCapasOn({}); setViñaOn(false); setCamiños(false);
    setDopSel((v) => (v === dn ? null : dn));
  }, []);

  /* ── a parroquia acesa ────────────────────────────────────────────────
     Ao abrir un concello cárganse os seus lindes parroquiais, que son 26 kB
     de mediana. Debúxanse moi fráxiles, case invisibles, ata que se escolle
     unha: entón acéndese ela soa. Unha lista de nomes non di onde está
     nada, e o que quere quen le «Santaia de Abegondo» é ver o anaco de
     terra do que se está a falar. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!escolla) {
      if (m.getLayer("pq-lin")) {
        m.setPaintProperty("pq-lin", "line-opacity", 0);
        m.setPaintProperty("pq-sel", "fill-opacity", 0);
        m.setPaintProperty("pq-sel-lin", "line-opacity", 0);
      }
      return;
    }
    let vivo = true;
    fetch(`/datos/parroquias/${escolla}.geojson`)
      .then((r) => (r.ok ? r.json() : null))
      .then((gj) => {
        if (!vivo || !gj || !mapa.current) return;
        const mm = mapa.current;
        if (!mm.getSource("parroquias")) {
          mm.addSource("parroquias", { type: "geojson", data: gj });
          mm.addLayer({ id: "pq-lin", type: "line", source: "parroquias",
            paint: { "line-color": "#165c88", "line-width": .7,
              "line-opacity": 0, "line-dasharray": [2, 2] } }, "cc-bordo");
          mm.addLayer({ id: "pq-sel", type: "fill", source: "parroquias",
            filter: ["==", ["get", "uri"], ""],
            paint: { "fill-color": "#3b98d8", "fill-opacity": 0 } }, "cc-bordo");
          mm.addLayer({ id: "pq-sel-lin", type: "line", source: "parroquias",
            filter: ["==", ["get", "uri"], ""],
            paint: { "line-color": "#165c88", "line-width": 2.2,
              "line-opacity": 0 } }, "cc-bordo");
          for (const c of ["pq-lin", "pq-sel-lin"]) {
            mm.setPaintProperty(c, "line-opacity-transition", { duration: 400 });
          }
          mm.setPaintProperty("pq-sel", "fill-opacity-transition", { duration: 400 });
        } else {
          (mm.getSource("parroquias") as maplibregl.GeoJSONSource).setData(gj);
        }
        mm.setPaintProperty("pq-lin", "line-opacity", .35);
      })
      .catch(() => {});
    return () => { vivo = false; };
  }, [escolla, listo]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo || !m.getLayer("pq-sel")) return;
    m.setFilter("pq-sel", ["==", ["get", "uri"], parroquiaSel ?? ""]);
    m.setFilter("pq-sel-lin", ["==", ["get", "uri"], parroquiaSel ?? ""]);
    m.setPaintProperty("pq-sel", "fill-opacity", parroquiaSel ? .28 : 0);
    m.setPaintProperty("pq-sel-lin", "line-opacity", parroquiaSel ? .9 : 0);
  }, [parroquiaSel, listo]);

  /* ── o mapa da fala ───────────────────────────────────────────────────
     Cincuenta e tres puntos, cada un coa cor da forma que alí se dixo. As
     isoglosas non se debuxan: aparecen soas cando as cores se agrupan, que
     é a única maneira honesta de amosalas, porque unha liña sobre o mapa
     sería nosa e estes puntos son deles. */
  const formasDo = useCallback((c: ConceptoAlpi | null) => {
    if (!c) return [] as { forma: string; n: number; cor: string }[];
    const conta = new Map<string, number>();
    for (const fs of Object.values(c.r)) {
      // Un punto que dá dúas formas conta unha vez por cada unha: alí
      // dise das dúas maneiras e agochar unha sería escoller por eles.
      for (const [orto] of fs) if (orto) conta.set(orto, (conta.get(orto) ?? 0) + 1);
    }
    return [...conta.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "gl"))
      .map(([forma, n], i) => ({ forma, n, cor: CORES_FALA[i] ?? COR_FALA_RESTO }));
  }, []);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    const c = alpi?.conceptos.find((x) => x.c === concepto) ?? null;
    if (!m.getSource("alpi")) {
      m.addSource("alpi", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({ id: "alpi-halo", type: "circle", source: "alpi",
        paint: { "circle-color": ["get", "cor"], "circle-opacity": .18,
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 11, 10, 20] } });
      m.addLayer({ id: "alpi", type: "circle", source: "alpi",
        paint: { "circle-color": ["get", "cor"],
          "circle-radius": ["interpolate", ["linear"], ["zoom"], 7, 6.5, 10, 11],
          "circle-stroke-color": "#fff", "circle-stroke-width": 2.5 } });
      m.on("mousemove", "alpi", (e) => {
        const f = e.features?.[0]; const cx = cartela.current;
        if (!f || !cx) return;
        const pr = f.properties as Record<string, string>;
        (cx.querySelector(".n") as HTMLElement).textContent = pr.forma;
        /* A transcrición vai rotulada: sen o «fonética» diante, os signos
           do enquisador parecen unha avaría de codificación. */
        (cx.querySelector(".s") as HTMLElement).textContent =
          `${pr.afi ? "fonética " + pr.afi + " · " : ""}${pr.onde}`;
        cx.style.borderLeftColor = pr.cor;
        cx.style.left = `${Math.min(e.point.x + 14, window.innerWidth - 260)}px`;
        cx.style.top = `${e.point.y - 46}px`;
        cx.classList.add("vivo");
        m.getCanvas().style.cursor = "pointer";
      });
      m.on("mouseleave", "alpi", () => {
        cartela.current?.classList.remove("vivo");
        m.getCanvas().style.cursor = "";
      });
      /* O clic ancora a etiqueta, coma en calquera outra capa de puntos:
         sen isto, premer nun punto da fala só abría a ficha do concello
         que houbese debaixo, que non é o que se premeu. */
      m.on("click", "alpi", (e) => {
        const f = e.features?.[0];
        if (!f) return;
        const pr = f.properties as Record<string, string>;
        setPunto({
          n: pr.forma,
          s: `${pr.afi ? "fonética " + pr.afi + " · " : ""}${pr.onde}`,
          cor: pr.cor, capa: "O mapa da fala",
          lonlat: (f.geometry as GeoJSON.Point).coordinates as [number, number],
        });
        setAviso(`${pr.forma}. ${pr.onde}.`);
      });
    }
    const src = m.getSource("alpi") as maplibregl.GeoJSONSource;
    if (!alpi || (!c && !falaOn)) {
      src.setData({ type: "FeatureCollection", features: [] });
      return;
    }
    /* Coa capa acesa e sen concepto escollido debúxanse os puntos de
       enquisa, en gris. Antes o mapa quedaba baleiro ata escoller unha
       palabra, e a capa parecía rota: o que hai que ensinar primeiro é
       onde foron preguntar, que xa é o dato. */
    if (!c) {
      src.setData({
        type: "FeatureCollection",
        features: alpi.puntos.map((p) => ({
          type: "Feature" as const,
          geometry: { type: "Point" as const, coordinates: [p.lon, p.lat] },
          properties: {
            forma: p.onde, afi: "", cor: COR_FALA_RESTO,
            onde: "punto de enquisa · escolle unha palabra para acendelo",
          },
        })),
      });
      return;
    }
    const cor = new Map(formasDo(c).map((f) => [f.forma, f.cor]));
    const porPunto = new Map(alpi.puntos.map((p) => [p.punto, p]));
    src.setData({
      type: "FeatureCollection",
      features: Object.entries(c.r).flatMap(([id, formas]) => {
        const p = porPunto.get(id);
        if (!p) return [];
        const [orto, afi] = formas[0];
        return [{
          type: "Feature" as const,
          geometry: { type: "Point" as const, coordinates: [p.lon, p.lat] },
          properties: {
            // Dúas respostas iguais no mesmo punto dicían «xogar ó
            // escondido · xogar ó escondido»: o conxunto quita o eco e
            // deixa só as formas DISTINTAS.
            forma: [...new Set(formas.map((f) => f[0]).filter(Boolean))]
              .join(" · ") || "(sen resposta)",
            afi, cor: cor.get(orto) ?? COR_FALA_RESTO,
            onde: `${p.onde}${p.certeza === "segura" ? "" : " (situación probable)"}`,
          },
        }];
      }),
    });
  }, [alpi, concepto, falaOn, listo, formasDo]);

  /* ── As escolas da emigración, e as liñas que cruzan o Atlántico ──────
     
     Esta é a única capa deste atlas que se sae de Galicia, e ten que
     saírse: a metade da historia está na outra beira. Unha escola en
     Callobre pagouse na Habana, e debuxar só o punto de Callobre é contar
     media cousa.
     
     Non todas teñen liña. Só as 36 nas que o nome da sociedade di de que
     cidade era («Hijos de Callobre en La Habana»). Onde a fonte non o di,
     hai punto e non hai liña, e iso tamén se le: unha liña inventada sería
     peor ca ningunha.
     
     A liña non é recta: dobra cara ao norte. Unha recta entre Galicia e
     Bos Aires nesta proxección pasa por dentro de África, e ademais doce
     liñas rectas saíndo do mesmo sitio son un abano ilexible. Cunha
     curva, cada unha colle o seu carril. */
  const nLiñas = escolas
    ? Object.values(escolas.por_concello).flat()
      .filter((x) => (x.promotores ?? []).some((p) => p.cidade)).length
    : 0;

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!escolasOn || !escolas) {
      for (const c of ["escolas-liña", "escolas-punto", "escolas-cidade"]) {
        if (m.getLayer(c)) {
          m.setPaintProperty(c, c.endsWith("liña") ? "line-opacity"
            : "circle-opacity", 0);
        }
      }
      return;
    }
    const todas = Object.values(escolas.por_concello).flat();
    // A curva: tres puntos e unha interpolación simple. Non fai falla máis,
    // porque isto non é unha ruta: é un xesto que une dous sitios.
    const arco = (a: [number, number], b: [number, number]) => {
      const pts: [number, number][] = [];
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      const dx = b[0] - a[0], dy = b[1] - a[1];
      const cx = mx - dy * 0.18, cy = my + dx * 0.18;
      for (let t = 0; t <= 1.0001; t += 0.02) {
        const u = 1 - t;
        pts.push([u * u * a[0] + 2 * u * t * cx + t * t * b[0],
                  u * u * a[1] + 2 * u * t * cy + t * t * b[1]]);
      }
      return pts;
    };
    const liñas = todas.flatMap((x) => {
      const cidade = (x.promotores ?? []).map((p) => p.cidade)
        .find(Boolean) as string | undefined;
      const dest = cidade ? escolas.cidades[cidade] : null;
      if (!dest || x.coord_dubidosa) return [];
      return [{
        type: "Feature" as const,
        properties: { n: x.n, cidade },
        geometry: { type: "LineString" as const,
          coordinates: arco([x.lon, x.lat], dest) },
      }];
    });
    const puntos = todas
      .filter((x) => !x.coord_dubidosa)
      .map((x) => ({
        type: "Feature" as const,
        properties: { n: x.n, s: [x.ano, x.agora].filter(Boolean).join(" · ") },
        geometry: { type: "Point" as const, coordinates: [x.lon, x.lat] },
      }));
    const cidades = [...new Set(liñas.map((l) => l.properties.cidade))]
      .filter(Boolean)
      .map((c) => ({
        type: "Feature" as const,
        properties: { n: c, s: "de aquí viñeron os cartos" },
        geometry: { type: "Point" as const,
          coordinates: escolas.cidades[c as string] },
      }));

    const poñer = (id: string, datos: unknown) => {
      const src = m.getSource(id) as maplibregl.GeoJSONSource | undefined;
      if (src) src.setData(datos as never);
      else m.addSource(id, { type: "geojson", data: datos as never });
    };
    poñer("escolas-liñas", { type: "FeatureCollection", features: liñas });
    poñer("escolas-puntos", { type: "FeatureCollection", features: puntos });
    poñer("escolas-cidades", { type: "FeatureCollection", features: cidades });

    if (!m.getLayer("escolas-liña")) {
      m.addLayer({ id: "escolas-liña", type: "line", source: "escolas-liñas",
        paint: { "line-color": ESCOLA.cor, "line-width": 1.1,
          "line-opacity": 0, "line-blur": 0.3 } });
      m.setPaintProperty("escolas-liña", "line-opacity-transition",
        { duration: 700 });
      m.addLayer({ id: "escolas-cidade", type: "circle",
        source: "escolas-cidades",
        paint: { "circle-radius": 6, "circle-color": ESCOLA.halo,
          "circle-stroke-width": 1.5, "circle-stroke-color": "#fff",
          "circle-opacity": 0 } });
      m.addLayer({ id: "escolas-punto", type: "circle",
        source: "escolas-puntos",
        paint: { "circle-radius": 3.4, "circle-color": ESCOLA.cor,
          "circle-stroke-width": 1, "circle-stroke-color": "#fff",
          "circle-opacity": 0 } });
      for (const c of ["escolas-punto", "escolas-cidade"]) {
        m.setPaintProperty(c, "circle-opacity-transition", { duration: 700 });
        m.on("mousemove", c, (e) => {
          const f = e.features?.[0]; const ca = cartela.current;
          if (!f || !ca) return;
          const pr = f.properties as Record<string, string>;
          (ca.querySelector(".n") as HTMLElement).textContent = pr.n || "";
          (ca.querySelector(".s") as HTMLElement).textContent = pr.s || "";
          ca.style.opacity = "1";
          ca.style.transform =
            `translate(${e.point.x + 14}px, ${e.point.y + 14}px)`;
        });
        m.on("mouseleave", c, () => {
          if (cartela.current) cartela.current.style.opacity = "0";
        });
      }
    }
    m.setPaintProperty("escolas-liña", "line-opacity", 0.55);
    m.setPaintProperty("escolas-punto", "circle-opacity", 0.95);
    m.setPaintProperty("escolas-cidade", "circle-opacity", 0.95);
  }, [escolasOn, escolas, listo]);

  /* As sendas. Debúxanse con halo, coma os camiños, porque unha liña fina
     soa sobre o relevo desaparece. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!sendasOn || !sendas) {
      for (const c of ["sendas-halo", "sendas"]) {
        if (m.getLayer(c)) m.setPaintProperty(c, "line-opacity", 0);
      }
      return;
    }
    if (!m.getSource("sendas")) {
      m.addSource("sendas", { type: "geojson", data: sendas.xeo as never });
      m.addLayer({ id: "sendas-halo", type: "line", source: "sendas",
        paint: { "line-color": SENDA.halo, "line-width": 7, "line-blur": 7,
          "line-opacity": 0 } });
      m.setPaintProperty("sendas-halo", "line-opacity-transition", { duration: 600 });
      m.addLayer({ id: "sendas", type: "line", source: "sendas",
        paint: { "line-color": SENDA.cor, "line-width": 1.8, "line-opacity": 0 } });
      m.setPaintProperty("sendas", "line-opacity-transition", { duration: 600 });
      m.on("mousemove", "sendas", (e) => {
        const f = e.features?.[0]; const c = cartela.current;
        if (!f || !c) return;
        const pr = f.properties as Record<string, string>;
        (c.querySelector(".n") as HTMLElement).textContent = pr.n || "senda";
        (c.querySelector(".s") as HTMLElement).textContent =
          `${pr.km} km · ${pr.pendente} % de pendente media`;
        c.style.borderLeftColor = SENDA.cor;
        c.style.left = `${Math.min(e.point.x + 14, window.innerWidth - 250)}px`;
        c.style.top = `${e.point.y - 42}px`;
        c.classList.add("vivo");
        m.getCanvas().style.cursor = "pointer";
      });
      m.on("mouseleave", "sendas", () => {
        cartela.current?.classList.remove("vivo");
        m.getCanvas().style.cursor = "";
      });
    }
    m.setPaintProperty("sendas-halo", "line-opacity", .5);
    m.setPaintProperty("sendas", "line-opacity", .9);
  }, [sendasOn, sendas, listo]);

  /* O viñedo. Mancha por concello, en hectáreas. A escala vai por raíz
     cadrada e non lineal: Cambados ten dez veces máis viña ca moitos, e
     unha escala recta deixaría o resto do país en branco como se non
     tivese ningunha, que non é certo. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!viñaOn || !viña) {
      if (m.getLayer("viña")) m.setPaintProperty("viña", "fill-opacity", 0);
      return;
    }
    if (!m.getLayer("viña")) {
      m.addLayer({ id: "viña", type: "fill", source: "concellos",
        paint: { "fill-opacity": 0 } }, "cc-bordo");
      m.setPaintProperty("viña", "fill-opacity-transition", { duration: 600 });
    }
    const teito = Math.max(...Object.values(viña.por_concello).map((v) => v.ha));
    const paradas: (string | number)[] = [];
    for (const [ine, v] of Object.entries(viña.por_concello)) {
      const t = Math.sqrt(v.ha / teito);
      paradas.push(ine, `rgb(${Math.round(240 - t * 130)},${Math.round(238 - t * 150)},${Math.round(246 - t * 90)})`);
    }
    m.setPaintProperty("viña", "fill-color",
      ["match", ["id"], ...paradas, "#eef2f6"] as never);
    m.setPaintProperty("viña", "fill-opacity", .85);
  }, [viñaOn, viña, listo]);

  /* ── capas do mapa base ──────────────────────────────────────────────── */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    /* O relevo é o SEU fondo, non o satélite con outro nome: sen ortofoto
       debaixo e co sombreado a plena forza desde calquera zoom. Sobre a
       lámina normal o sombreado segue sendo o acento sutil de sempre, que
       só acorda ao achegarse. */
    const enRelevo = base === "relevo";
    m.setLayoutProperty("sombra", "visibility",
      relevo || enRelevo ? "visible" : "none");
    m.setLayerZoomRange("sombra", enRelevo ? 0 : 7.4, 24);
    m.setPaintProperty("sombra", "hillshade-exaggeration", enRelevo
      ? ["interpolate", ["linear"], ["zoom"], 5, .52, 9, .62, 12, .5]
      : ["interpolate", ["linear"], ["zoom"], 7.4, 0, 9, .28, 11, .45]);
    m.setLayoutProperty("cc-bordo", "visibility", lindes ? "visible" : "none");
    m.setPaintProperty("sat", "raster-opacity", orto ? 1 : 0);
    m.setPaintProperty("pnoa", "raster-opacity", orto ? 1 : 0);
    /* O voo debúxao sempre o segundo mapa: esta capa do estilo queda
       apagada desde que o deslizador do «mesmo sitio» morreu. */
    m.setPaintProperty("voo56", "raster-opacity", 0);
    // Co satélite aceso, o veo branco dos concellos apágase: senón vese a
    // ortofoto a través dunha néboa e non se aprecia nada.
    m.setPaintProperty("cc-recheo", "fill-opacity", orto ? .18 : .68);
    /* E o veo do de fóra tamén. Sobre a lámina serve para recortar o país;
       sobre unha fotografía aérea o único que fai é lavar media ría, e a
       fotografía É o contido. Queda a liña da silueta, que xa marca onde
       acaba Galicia sen tocar a imaxe. */
    m.setPaintProperty("mask", "fill-opacity", camiños ? 0 : orto
      ? 0
      : ["interpolate", ["linear"], ["zoom"], 10, 0.74, 12.5, 0]);
    for (const id of ["nome-cidade", "nome-vila", "nome-resto"]) {
      // Este efecto repintaba os nomes de azul cada vez que se acendía ou
      // apagaba a ortofoto, e desfacía o cambio de cor do mapa gris. Sobre
      // a foto aérea van brancos; sobre a lámina, coa tinta do mapa.
      m.setPaintProperty(id, "text-halo-color", orto ? "rgba(20,20,20,.72)" : "#f4f4f3");
      m.setPaintProperty(id, "text-color", orto ? "#ffffff"
        : id === "nome-cidade" ? "#2f2f2e" : "#4c4c4b");
    }
    /* Coa lenda a resaltar un camiño, o resto non se apaga do todo: baixa
       a un rastro moi feble. Apagalos de vez faría perder o contexto (por
       onde vai ese camiño respecto dos demais), e deixalos igual sería non
       resaltar nada. */
    const vivo = (base: number) => (camiños
      ? (camiñoSo
          ? (["case", ["==", ["get", "c"], camiñoSo], base,
              base * 0.12] as unknown as number)
          : base)
      : 0);
    m.setPaintProperty("caminos", "line-opacity", vivo(.95));
    m.setPaintProperty("caminos-halo", "line-opacity", vivo(.85));
    m.setPaintProperty("caminos-eu", "line-opacity", vivo(.9));
    m.setPaintProperty("caminos-eu-casco", "line-opacity", vivo(.6));
    // O camiño escollido tamén engorda: a cor soa non abonda para
    // seguilo entre outros mil quilómetros de liña.
    m.setPaintProperty("caminos-eu", "line-width", camiñoSo
      ? (["case", ["==", ["get", "c"], camiñoSo],
          ["interpolate", ["linear"], ["zoom"], 3, 3, 7, 4, 12, 5.5],
          ["interpolate", ["linear"], ["zoom"], 3, 1.2, 7, 1.5, 12, 2]
         ] as unknown as number)
      : (["interpolate", ["linear"], ["zoom"], 3, 1.7, 7, 2.2, 12, 3
         ] as unknown as number));
  }, [relevo, lindes, orto, camiños, camiñoSo, base, listo]);

  /** Os camiños báixanse a primeira vez que alguén os acende, e non antes. */
  const camiñosPedidos = useRef(false);
  useEffect(() => {
    const m = mapa.current;
    if (!m || !camiños || camiñosPedidos.current) return;
    camiñosPedidos.current = true;
    fetch("/datos/caminos.geojson").then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (!d) return;
        // O expediente di «BIC CAMIÑO FRANCES» e a cor quere unha clase:
        // dedúcese do nome, coa mesma táboa que pinta a rede europea.
        for (const f of d.features ?? []) {
          f.properties = { ...f.properties,
            c: claseDoTrazado(String(f.properties?.n ?? "")) };
        }
        (m.getSource("caminos") as maplibregl.GeoJSONSource | undefined)?.setData(d);
      })
      .catch(() => { camiñosPedidos.current = false; });
    // A rede oficial, do IGN. Só baixa cando alguén quere ver de onde
    // veñen os camiños.
    fetch("/datos/caminos-europa.geojson").then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (!d) return;
        (m.getSource("caminos-eu") as maplibregl.GeoJSONSource | undefined)?.setData(d);
        // Que camiños hai de verdade, e cales quedaron sen cartografar:
        // a lenda le disto para non prometer unha cor que non existe.
        setCamiñosHai((d.features ?? []).map(
          (f: GeoJSON.Feature) => String(f.properties?.c ?? "")));
        // Os quilómetros de cada camiño veñen medidos da colleita. A ficha
        // do panel lélos de aquí: escritos a man envellecerían á primeira.
        setCamiñosKm(Object.fromEntries((d.features ?? []).map(
          (f: GeoJSON.Feature) => [String(f.properties?.c ?? ""),
                                   Number(f.properties?.km ?? 0)])));
        setCamiñosFaltan((d.sen_cartografar ?? []).map(
          (x: { c: string }) => x.c));
      })
      .catch(() => {});
  }, [camiños]);

  /* Quen ocupa a folla da dereita, e canto hai que apartar o mapa por el.
     Vai aquí arriba, e non xunto á folla, porque o encadre dos camiños e
     o de repouso teñen que ler o mesmo número no mesmo intre. */
  const inquilino: "lugar" | "fito" | "seccion" | null =
    escolla ? "lugar"
      : cat === "historia" && fitoSel ? "fito"
        : secAberta ? "seccion" : null;

  /* Canto se aparta o mapa á dereita para deixarlle sitio á folla aberta.
     Dise UNHA vez: mentres houbo dúas contas parecidas en dous sitios,
     unha dicía 420 e a outra 0 para o mesmo intre e o país saía corrido. */
  const ocoDereita = typeof window !== "undefined" && window.innerWidth > 860
    && (inquilino === "seccion" || inquilino === "fito" || !!evidencia)
    ? 420 : 0;

  /* ── O monte comunal e o lume ─────────────────────────────────────────
     
     Píntanse un debaixo do outro: o monte en mancha verde apagada e o lume
     en contorno vermello por riba. A orde importa e non é decorativa: se o
     lume fose mancha taparía o monte, e o que se quere ver é onde
     coinciden.
     
     **E non se conclúe nada.** Que un perímetro caia sobre un monte
     veciñal é un feito; por que caeu, non o di este mapa, e a lenda dío
     con esas palabras. */
  const [comunalMeta, setComunalMeta] = useState<
    { n: number; hectareas: number; nota_lume: string;
      anos?: string } | null>(null);
  const [lumes, setLumes] = useState<
    { features: { properties?: { a?: number } }[] } | null>(null);
  /* ## Que ano estou a ver
   *
   * Cada ano arde algo distinto e hai que saber de que ano é o que se
   * ve. E non se podía saber: a capa
   * amontoaba tres campañas sen dicilo en ningures.
   *
   * Agora a lenda di os anos, contados do propio dato, e esta escolla
   * deixa ver un só. `null` é todos. */
  const [anoLume, setAnoLume] = useState<number | null>(null);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!comunalOn) {
      if (m.getLayer("comunal")) {
        m.setPaintProperty("comunal", "fill-opacity", 0);
        m.setPaintProperty("comunal-bordo", "line-opacity", 0);
      }
      return;
    }
    // Dous megas e medio: só se piden ao acender a capa, nunca de saída.
    if (!m.getSource("comunal")) {
      fetch("/datos/montes.geojson").then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (!d || !mapa.current) return;
          const mm = mapa.current;
          if (mm.getSource("comunal")) return;
          setComunalMeta({ n: d.n, hectareas: d.hectareas,
                           nota_lume: d.nota_lume,
                           // O ano da clasificación de cada monte, contado
                           // das propias xeometrías.
                           anos: anosDe((d.features ?? []).map(
                             (f: { properties?: { d?: string } }) =>
                               f.properties?.d)) });
          mm.addSource("comunal", { type: "geojson", data: d });
          mm.addLayer({ id: "comunal", type: "fill", source: "comunal",
            paint: { "fill-color": COMUNAL.cor, "fill-opacity": 0 } },
            "cc-bordo");
          mm.addLayer({ id: "comunal-bordo", type: "line", source: "comunal",
            paint: { "line-color": COMUNAL.bordo, "line-width": 0.6,
              "line-opacity": 0 } }, "cc-bordo");
          for (const c of ["comunal", "comunal-bordo"]) {
            mm.setPaintProperty(c, c === "comunal" ? "fill-opacity-transition"
              : "line-opacity-transition", { duration: 500 });
          }
          mm.setPaintProperty("comunal", "fill-opacity", 0.42);
          mm.setPaintProperty("comunal-bordo", "line-opacity", 0.5);
        }).catch(() => {});
      return;
    }
    m.setPaintProperty("comunal", "fill-opacity", 0.42);
    m.setPaintProperty("comunal-bordo", "line-opacity", 0.5);
  }, [comunalOn, listo]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!lumeOn) {
      if (m.getLayer("lume-bordo")) {
        m.setPaintProperty("lume-bordo", "line-opacity", 0);
        m.setPaintProperty("lume-recheo", "fill-opacity", 0);
      }
      return;
    }
    if (!m.getSource("lume")) {
      fetch("/datos/lume.geojson").then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (!d || !mapa.current) return;
          const mm = mapa.current;
          if (mm.getSource("lume")) return;
          setLumes(d);
          mm.addSource("lume", { type: "geojson", data: d });
          // Recheo moi feble e contorno firme: así vese onde ardeu sen
          // tapar o que hai debaixo, que é o monte.
          mm.addLayer({ id: "lume-recheo", type: "fill", source: "lume",
            paint: { "fill-color": LUME.relleno, "fill-opacity": 0 } });
          mm.addLayer({ id: "lume-bordo", type: "line", source: "lume",
            paint: { "line-color": LUME.cor, "line-width": 1,
              "line-opacity": 0 } });
          mm.setPaintProperty("lume-recheo", "fill-opacity-transition",
            { duration: 500 });
          mm.setPaintProperty("lume-bordo", "line-opacity-transition",
            { duration: 500 });
          mm.setPaintProperty("lume-recheo", "fill-opacity", 0.16);
          mm.setPaintProperty("lume-bordo", "line-opacity", 0.75);
          mm.on("mousemove", "lume-recheo", (e) => {
            const f = e.features?.[0]; const ca = cartela.current;
            if (!f || !ca) return;
            const pr = f.properties as Record<string, string>;
            (ca.querySelector(".n") as HTMLElement).textContent =
              `Incendio de ${pr.d ?? pr.a ?? ""}`;
            (ca.querySelector(".s") as HTMLElement).textContent =
              pr.ha ? `${pr.ha} hectáreas` : "";
            ca.style.opacity = "1";
            ca.style.transform =
              `translate(${e.point.x + 14}px, ${e.point.y + 14}px)`;
          });
          mm.on("mouseleave", "lume-recheo", () => {
            if (cartela.current) cartela.current.style.opacity = "0";
          });
        }).catch(() => {});
      return;
    }
    m.setPaintProperty("lume-recheo", "fill-opacity", 0.16);
    m.setPaintProperty("lume-bordo", "line-opacity", 0.75);
  }, [lumeOn, listo]);

  /* O filtro do ano. Vai nun efecto propio e non dentro do de arriba
     porque cambiar de ano non ten que volver baixar dous megas de
     perímetros: a capa xa está, o que muda é o que se ensina dela. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo || !m.getLayer("lume-recheo")) return;
    const f: maplibregl.FilterSpecification | null =
      anoLume === null ? null : ["==", ["get", "a"], anoLume];
    m.setFilter("lume-recheo", f);
    m.setFilter("lume-bordo", f);
  }, [anoLume, listo, lumeOn, lumes]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (!concentraOn) {
      if (m.getLayer("concentra")) {
        m.setPaintProperty("concentra", "fill-opacity", 0);
        m.setPaintProperty("concentra-bordo", "line-opacity", 0);
      }
      return;
    }
    if (!m.getSource("concentra")) {
      fetch("/datos/concentracion.geojson").then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (!d || !mapa.current) return;
          const mm = mapa.current;
          if (mm.getSource("concentra")) return;
          setConcentraMeta({ n: d.n, hectareas: d.hectareas,
            parcelas_antes: d.parcelas_antes,
            fincas_despois: d.fincas_despois,
            // O ano do acordo firme, contado das zonas.
            anos: anosDe((d.features ?? []).map(
              (f: { properties?: { a?: string } }) => f.properties?.a)) });
          mm.addSource("concentra", { type: "geojson", data: d });
          mm.addLayer({ id: "concentra", type: "fill", source: "concentra",
            paint: { "fill-color": CONCENTRA.cor, "fill-opacity": 0 } },
            "cc-bordo");
          mm.addLayer({ id: "concentra-bordo", type: "line",
            source: "concentra",
            paint: { "line-color": CONCENTRA.bordo, "line-width": 0.7,
              "line-opacity": 0 } }, "cc-bordo");
          mm.setPaintProperty("concentra", "fill-opacity-transition",
            { duration: 500 });
          mm.setPaintProperty("concentra-bordo", "line-opacity-transition",
            { duration: 500 });
          mm.setPaintProperty("concentra", "fill-opacity", 0.38);
          mm.setPaintProperty("concentra-bordo", "line-opacity", 0.6);
          mm.on("mousemove", "concentra", (e) => {
            const f = e.features?.[0]; const ca = cartela.current;
            if (!f || !ca) return;
            const pr = f.properties as Record<string, string>;
            (ca.querySelector(".n") as HTMLElement).textContent = pr.n || "";
            (ca.querySelector(".s") as HTMLElement).textContent =
              [pr.a ? `acordo firme en ${pr.a}` : "",
               pr.p && pr.f ? `${pr.p} parcelas pasaron a ser ${pr.f}` : ""]
                .filter(Boolean).join(" · ");
            ca.style.opacity = "1";
            ca.style.transform =
              `translate(${e.point.x + 14}px, ${e.point.y + 14}px)`;
          });
          mm.on("mouseleave", "concentra", () => {
            if (cartela.current) cartela.current.style.opacity = "0";
          });
        }).catch(() => {});
      return;
    }
    m.setPaintProperty("concentra", "fill-opacity", 0.38);
    m.setPaintProperty("concentra-bordo", "line-opacity", 0.6);
  }, [concentraOn, listo]);

  /* ── As bateas ────────────────────────────────────────────────────────
     Un ficheiro e tres capas: o polígono de cultivo debaixo, as
     cuadrículas libres enriba e as ocupadas as últimas, que son as que
     interesan. Sepáranse polo tipo de xeometría e pola propiedade `o`,
     que é o que trae o dato.

     O radio vai por zoom e non fixo. A escala de país son cinco mil
     puntos nunha franxa de costa: a dous píxeles é unha mancha azul que
     xa di algo certo (aquí hai isto, alí non hai nada), e ao achegarse
     ábrese ata verse a cuadrícula unha por unha. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    const capas = ["bateas-area", "bateas-libre", "bateas-pide",
      "bateas-punto"];
    if (!bateasOn) {
      for (const c of capas) {
        if (!m.getLayer(c)) continue;
        m.setPaintProperty(c, c === "bateas-area" ? "fill-opacity"
          : "circle-opacity", 0);
      }
      if (m.getLayer("bateas-area-bordo")) {
        m.setPaintProperty("bateas-area-bordo", "line-opacity", 0);
      }
      return;
    }
    const acender = (mm: maplibregl.Map) => {
      mm.setPaintProperty("bateas-area", "fill-opacity", 0.16);
      mm.setPaintProperty("bateas-area-bordo", "line-opacity", 0.55);
      mm.setPaintProperty("bateas-libre", "circle-opacity", 0.5);
      mm.setPaintProperty("bateas-pide", "circle-opacity", 0.85);
      mm.setPaintProperty("bateas-punto", "circle-opacity", 0.92);
    };
    if (!m.getSource("bateas")) {
      fetch("/datos/bateas.geojson").then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (!d || !mapa.current) return;
          const mm = mapa.current;
          if (mm.getSource("bateas")) return;
          setBateasMeta({ total: d.total, concesion: d.concesion,
            solicitadas: d.solicitadas, libres: d.libres });
          mm.addSource("bateas", { type: "geojson", data: d });
          mm.addLayer({ id: "bateas-area", type: "fill", source: "bateas",
            filter: ["==", ["geometry-type"], "Polygon"],
            paint: { "fill-color": BATEA.area, "fill-opacity": 0 } },
            "cc-bordo");
          mm.addLayer({ id: "bateas-area-bordo", type: "line",
            source: "bateas",
            filter: ["==", ["geometry-type"], "Polygon"],
            paint: { "line-color": BATEA.bordo, "line-width": 0.7,
              "line-opacity": 0 } }, "cc-bordo");
          const radio: maplibregl.ExpressionSpecification = ["interpolate",
            ["linear"], ["zoom"], 7, 1.1, 9, 1.8, 11, 3, 14, 5.5];
          mm.addLayer({ id: "bateas-libre", type: "circle", source: "bateas",
            filter: ["all", ["==", ["geometry-type"], "Point"],
              ["==", ["get", "e"], "libre"]],
            paint: { "circle-radius": radio, "circle-color": BATEA.libre,
              "circle-opacity": 0 } });
          /* A pedida vai oca: un aro co seu bordo e sen recheo, que é como
             se debuxa neste atlas o que aínda non existe. Son corenta e
             dúas e o visor márcaas igual ca as boas. */
          mm.addLayer({ id: "bateas-pide", type: "circle", source: "bateas",
            filter: ["all", ["==", ["geometry-type"], "Point"],
              ["==", ["get", "e"], "solicitada"]],
            paint: { "circle-radius": radio, "circle-color": "transparent",
              "circle-stroke-color": BATEA.pide, "circle-stroke-width": 1.3,
              "circle-opacity": 0, "circle-stroke-opacity": 0 } });
          mm.addLayer({ id: "bateas-punto", type: "circle", source: "bateas",
            filter: ["all", ["==", ["geometry-type"], "Point"],
              ["==", ["get", "e"], "concesion"]],
            paint: { "circle-radius": radio, "circle-color": BATEA.cor,
              "circle-opacity": 0 } });
          for (const c of ["bateas-libre", "bateas-pide", "bateas-punto"]) {
            mm.setPaintProperty(c, "circle-opacity-transition",
              { duration: 500 });
          }
          mm.setPaintProperty("bateas-area", "fill-opacity-transition",
            { duration: 500 });
          acender(mm);
          /* A cartela di o nome da batea, e as libres non teñen: unha
             cuadrícula baleira é un sitio autorizado sen ocupar, e
             chamarlle algo sería inventalo. Dise o que é. */
          for (const c of ["bateas-punto", "bateas-pide", "bateas-libre"]) {
            mm.on("mousemove", c, (e) => {
              const f = e.features?.[0]; const ca = cartela.current;
              if (!f || !ca) return;
              const pr = f.properties as Record<string, string | number>;
              (ca.querySelector(".n") as HTMLElement).textContent =
                (pr.n as string)
                || (pr.e === "solicitada" ? "cuadrícula pedida"
                  : "cuadrícula libre");
              (ca.querySelector(".s") as HTMLElement).textContent =
                [pr.p ? `polígono ${pr.p}` : "",
                 pr.c ? `cuadrícula ${pr.c}` : "",
                 (pr.s as string) || ""].filter(Boolean).join(" · ");
              ca.style.opacity = "1";
              ca.style.transform =
                `translate(${e.point.x + 14}px, ${e.point.y + 14}px)`;
            });
            mm.on("mouseleave", c, () => {
              if (cartela.current) cartela.current.style.opacity = "0";
            });
          }
        }).catch(() => {});
      return;
    }
    acender(m);
  }, [bateasOn, listo]);

  /* As escolas pídense cando fan falla, e fan falla en dous momentos: ao
     abrir a ficha dun concello e ao acender a capa. Estaban só no primeiro,
     e a capa acendíase, o mapa abríase ao Atlántico e non se debuxaba nada:
     o dato aínda non chegara e nunca ía chegar. */
  useEffect(() => {
    if (escolas || (!escolasOn && !escolla)) return;
    let vivo = true;
    fetch("/datos/escolas.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setEscolas(d as Escolas); })
      .catch(() => {});
    return () => { vivo = false; };
  }, [escolasOn, escolla, escolas]);

  /* O reconto de bateas da ficha vai nun ficheiro á parte e non na capa:
     a capa son novecentos kilobytes de puntos e a ficha só precisa saber
     cantas hai diante. Pídese ao abrir un concello. */
  const [bateas, setBateas] = useState<Bateas | null>(null);
  useEffect(() => {
    if (bateas || !escolla) return;
    let vivo = true;
    fetch("/datos/bateas.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setBateas(d as Bateas); })
      .catch(() => {});
    return () => { vivo = false; };
  }, [escolla, bateas]);

  /* E o encadre. Coa capa acesa hai que poder ver as dúas beiras, así que
     se solta o límite que ata Galicia, coma na vista dos camiños de
     Europa. Ao apagala, todo volve ao seu sitio. */
  const escolasAntes = useRef(false);
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo || escolasOn === escolasAntes.current) return;
    escolasAntes.current = escolasOn;
    if (escolasOn) {
      m.setMaxBounds(null as never);
      m.setMinZoom(1.8);
      encadrar(m, [[-88, -38], [2, 48]],
        { top: 60, bottom: 60, left: 60, right: 60 + ocoDereita },
        reducido ? 0 : 2400);
    } else {
      m.setMinZoom(6.4);
      m.setMaxBounds(LINDEIRO);
      encadrar(m, CADRO, marxe(), reducido ? 0 : 1600);
    }
  }, [escolasOn, listo, ocoDereita, reducido]);

  /* Cos camiños acesos, o mapa ábrese a Europa enteira: un camiño que vén
     de Francia non se pode ensinar recortado en Galicia. Ao apagalos, o
     curro volve ser o de sempre e o encadre tamén. */
  const camiñosAntes = useRef(false);
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo || camiños === camiñosAntes.current) return;
    camiñosAntes.current = camiños;
    /* O veo que apaga o de fóra de Galicia apágase el: na vista europea o
       de fóra É o contido, e ademais o polígono da máscara acaba nun
       bordo recto que, visto desde o alto, cortaba o continente en dous. */
    m.setPaintProperty("mask", "fill-opacity", camiños ? 0 : orto
      ? 0
      : ["interpolate", ["linear"], ["zoom"], 10, 0.74, 12.5, 0]);
    m.setPaintProperty("sil", "line-opacity", camiños ? 0.35 : 0.9);
    /* Se a folla da dereita está aberta, o encadre déixalle o seu sitio:
       senón Europa aparecía centrada na xanela enteira e a metade leste
       quedaba debaixo do panel. O oco vén de `ocoDereita` e non dunha
       conta propia: cando cada sitio contaba o seu, este daba 420 cunha
       ficha de concello aberta e o repouso daba 0, e o mapa quedaba
       encadrado para unha marxe e pintado con outra. */
    const extra = ocoDereita;
    if (camiños) {
      m.setMaxBounds(null as never);
      m.setMinZoom(2.6);
      // O curro é o da rede oficial, medido: Iberia e Francia, de Faro a
      // Vézelay. Antes chegaba ata o meridiano 21 para acoller os
      // Jakobswege alemáns; sen eles, aquel curro deixaba media pantalla
      // de Europa baleira e os camiños pequeniños nun recuncho.
      encadrar(m, [[-10.2, 35.6], [5.6, 48.2]],
        { top: 60, bottom: 60, left: 60, right: 60 + extra },
        reducido ? 0 : 2400);
    } else {
      m.setMinZoom(6.4);
      m.setMaxBounds(LINDEIRO);
      const base = marxe();
      encadrar(m, CADRO, { ...base, right: base.right + extra },
        reducido ? 0 : 1600);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [camiños, listo, reducido]);

  /* ── microtoponimia: só cando alguén se achega ───────────────────────── */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    let pedido = false;
    const mirar = () => {
      if (pedido || m.getZoom() < 10) return;
      pedido = true;
      pedir<{ total: number; pts: [number, number, string][] }>("micro").then((d) => {
        const src = m.getSource("micro") as maplibregl.GeoJSONSource | undefined;
        src?.setData({ type: "FeatureCollection", features: d.pts.map(([lon, lat, n]) => ({
          type: "Feature" as const, properties: { n },
          geometry: { type: "Point" as const, coordinates: [lon, lat] } })) });
        setMicro(d);
      });
    };
    // A capa acende soa ao achegarse, sen que ninguén a pida, e ata agora
    // aparecía sen lenda e sen dicir que era unha mostra do 4,8 %. Unha
    // capa que aparece soa e non se explica lese como se fose todo.
    const acender = () => { setMicroOn(m.getZoom() >= 10.5); mirar(); };
    m.on("zoomend", acender);
    return () => { m.off("zoomend", acender); };
  }, [listo]);

  /* O catalexo de 1845 morreu aquí. Era unha lupa que perseguía o rato
     cun segundo mapa dentro, custaba atopala e custaba usala: a carta de
     Fontán vese agora como calquera outra época, co divisor do botón do
     mapa, que é o mesmo trato que ten o voo americano. */

  /* ── escoller un lugar ───────────────────────────────────────────────── */
  const escoller = useCallback((ine: string) => {
    const m = mapa.current;
    if (!m || !st[ine]) return;
    if (escolla) m.setFeatureState({ source: "concellos", id: escolla }, { sel: false });
    m.setFeatureState({ source: "concellos", id: ine }, { sel: true });
    setEscolla(ine);
    setPunto(null);
    const d = st[ine];
    setAviso(`${d.n}${d.pr ? `, provincia de ${d.pr}` : ""}. `
      + (d.pob ? `${d.pob[1].toLocaleString("gl-ES")} veciños en ${d.pob[0]}. ` : "")
      + "Ficha aberta.");
    const c = cent[ine];
    // O marco reservábase sempre para a tarxeta lateral, e a tarxeta lateral
    // só existe a partir de 860 px. Nun teléfono de 360 pedíanse 400 px de
    // marxe dereita nunha xanela de 360: o concello que se acababa de
    // escoller quedaba empurrado fóra da vista. Nunha pantalla estreita a
    // ficha sobe desde abaixo, así que o oco vai abaixo, non á dereita.
    const ancho = typeof window === "undefined" ? 1440 : window.innerWidth;
    const marco = ancho >= 860
      ? { right: 400, top: 60 }
      : { bottom: Math.round(window.innerHeight * .5), top: 60 };
    if (c) m.flyTo({ center: c, zoom: 11.6, duration: reducido ? 0 : 2200,
      curve: 1.35, essential: true, padding: marco });
  }, [st, cent, escolla, reducido]);

  const pecharTarxeta = useCallback(() => {
    const m = mapa.current;
    if (escolla && m) m.setFeatureState({ source: "concellos", id: escolla }, { sel: false });
    setEscolla(null);
    const base = marxe();
    encadrar(m, CADRO, { ...base, right: base.right + ocoDereita },
      reducido ? 0 : 1700);
  }, [escolla, reducido, ocoDereita]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    const premer = (e: maplibregl.MapMouseEvent & { features?: maplibregl.MapGeoJSONFeature[] }) => {
      // Se hai un punto debaixo do dedo, manda o punto. MapLibre dispara os
      // dous manexadores e sen isto premer nun muíño abría a ficha do
      // concello, que non é o que se premeu. A xanela de doce píxeles é
      // para o dedo: un punto de tres píxeles de radio non se acerta.
      const enriba = m.queryRenderedFeatures(
        [[e.point.x - 12, e.point.y - 12], [e.point.x + 12, e.point.y + 12]],
        { layers: ["lendas", "persoas", "destacados", "cp-risco",
                   "alpi", "alpi-halo",
                   ...Object.keys(CAPAS).map((k) => `cp-${k}`)]
            .filter((id) => m.getLayer(id)) },
      );
      if (enriba.length) return;
      const f = e.features?.[0];
      if (f) escoller(String(f.id));
    };
    m.on("click", "cc-recheo", premer);
    return () => { m.off("click", "cc-recheo", premer); };
  }, [escoller, listo]);

  /**
   * Que hai que explicar agora mesmo.
   *
   * Só unha lenda á vez, e a da capa que máis manda no que se está a ver.
   * Dúas lendas competindo pola mesma esquina son peor que ningunha, e o
   * mapa dialectal xa leva a súa dentro do panel.
   */
  /* Os concellos que a mancha da despoboación non pode tinguir. Cóntanse
     dos datos e non se escriben a man: se algún día o INE publica a serie
     que falta, a lenda deixa de nomealo soa. */
  const semSerie = demo
    ? Object.keys(st).filter((i) => !demo.por_concello[i]).sort(
        (a, b) => (st[a]?.n ?? "").localeCompare(st[b]?.n ?? "", "gl"))
    : [];

  /* Os dous rótulos da lenda da despoboación, lidos do dato e non
     escritos: o ano no que máis concellos tocaron teito, e o ano no que a
     serie chega ao seu máximo. Estaban os dous a man e os dous mentían. */
  const cumeDosPicos: [string, number] = demo
    ? Object.entries(demo.picos_por_ano).reduce((a, b) => (b[1] > a[1] ? b : a))
    : ["", 0];
  const teitoDaSerie: [number, number] = demo?.galicia?.length
    ? demo.galicia
      .filter((p) => !(demo.estimados ?? []).includes(p[0]))
      .reduce((a, b) => (b[1] > a[1] ? b : a), [0, 0] as [number, number])
    : [0, 0];

  /* ── A lenda de cada capa ────────────────────────────────────────────
     Toda lenda di catro cousas: QUE é o que se ve, POR QUE importa, de
     CANDO é e, se hai perigo de lelo mal, COMO non hai que lelo. Máis a
     fonte, que non se escribe aquí: sáese da folla de fontes pola peza.

     Isto non é un capricho de redacción. A lenda da concentración
     parcelaria dicía «841 zonas con acordo firme sobre 412.329 hectáreas»
     e así non se entendía. A frase é certa
     e dá por sabido o principal, que é que unha concentración parcelaria é
     un reparto novo do chan. Unha cifra sen a cousa que conta non informa.

     Os anos non se escriben: cóntanse do propio dato sempre que o dato os
     teña. */
  const lenda: LendaDoMapa | null = (() => {
    if (concepto && alpi) return null;   // a súa lenda vai no panel
    if (despoboacion && demo) {
      return {
        peza: "despoboacion",
        titulo: "Canto perdeu cada concello desde o seu máximo",
        // A mesma táboa que pinta o mapa, non unha copia dela.
        escala: PERDA_ESCALA.map(({ cor, texto }) => ({ cor, texto })),
        que: "Cada concello píntase segundo canto perdeu do seu propio "
          + "máximo histórico.",
        porque: "É o que máis mudou este país nun século, e non sae en "
          + "ningunha foto.",
        anos: demo.galicia?.length
          ? `censos de ${demo.galicia[0][0]} a `
            + `${demo.galicia[demo.galicia.length - 1][0]}`
          : undefined,
        // A lista dos concellos sen tinguir vive na ficha do panel, que é
        // onde hai sitio para nomealos: aquí dise que os hai.
        aviso: "Compárase cada un consigo mesmo, non cos demais. Os "
          + "concellos novos quedan sen tinguir: non teñen máximo propio.",
      };
    }
    if (pobOn) {
      return {
        peza: "poboacion",
        titulo: "Cantos veciños ten hoxe cada concello",
        // As seis paradas píntanse coa mesma fórmula que pinta o mapa. Unha
        // lenda coas cores escritas á parte é unha lenda que pode mentir.
        escala: [200, 1000, 5000, 25000, 100000, 300000].map((v) => ({
          cor: grisPob(v), texto: gl(v),
        })),
        que: "A poboación de hoxe, concello a concello, do máis claro ao "
          + "máis escuro.",
        porque: "Hai quen perdeu o oitenta por cento e aínda ten máis xente "
          + "ca outros que non perderon nada.",
        anos: demo?.galicia?.length
          ? String(demo.galicia[demo.galicia.length - 1][0]) : undefined,
        aviso: "A escala é logarítmica: de Negueira a Vigo hai tres ordes "
          + "de magnitude.",
      };
    }
    if (dopSel) {
      const n = Object.values(st).filter((s) => (s.dop || []).includes(dopSel)).length;
      const que = gastroTipos[dopSel];
      return {
        peza: "gastronomia",
        titulo: que ? `${dopSel} · ${que.t} de ${que.p}` : dopSel,
        puntos: [{ cor: DOP_COR.recheo, texto: `${n} concellos na zona do prego` }],
        que: "A zona amparada por esta denominación, tal como a delimita o "
          + "seu prego oficial.",
        porque: "É un límite legal: dentro pódese chamar así ao produto e "
          + "fóra non.",
        aviso: "Once delimítanse por parroquia e aquí píntase o concello "
          + "enteiro: a mancha é maior ca a zona.",
      };
    }
    if (viñaOn && viña) {
      return {
        peza: "vinedo",
        titulo: "Hectáreas de viñedo rexistrado",
        // Estas cinco cores non se escollen: calcúlanse coa mesma fórmula
        // que pinta o mapa, senón a lenda diría unha cousa e o mapa outra.
        escala: [
          { cor: "#f0eef6", texto: "0" },
          { cor: "#d2cbe1", texto: "100" },
          { cor: "#b4a9cd", texto: "400" },
          { cor: "#9686b8", texto: "900" },
          { cor: "#6e589c", texto: "1.890" },
        ],
        que: "As hectáreas de viña declaradas en cada concello.",
        porque: "É a viña que hai, non a que nomea a denominación: non "
          + "sempre coinciden.",
        aviso: "A escala vai por raíz cadrada, senón case todo o país "
          + "quedaría en branco.",
      };
    }
    if (riscoOn && estadoPat) {
      return {
        peza: "estado_patrimonio",
        titulo: "O que se está a caer",
        puntos: [
          { cor: RISCO.malo.cor, texto: RISCO.malo.nome },
          { cor: RISCO.moi.cor, texto: RISCO.moi.nome },
        ],
        que: "Bens catalogados que quen foi ata alí describiu como en mal "
          + "ou moi mal estado.",
        porque: "Un catálogo di o que hai; isto di o que está a piques de "
          + "deixar de haber.",
        // `gl()` e non `toLocaleString` escrito aquí: a norma do millar
        // escríbese nun só sitio.
        aviso: `Debúxanse ${gl(estadoPat.en_risco_situados)} de `
          + `${gl(estadoPat.en_risco)}: o resto son xacementos sen situar.`,
      };
    }
    if (camiños) {
      /* Só se listan os camiños que o mapa ESTÁ a debuxar: unha lenda que
         nomea unha cor que non aparece en ningures é unha promesa falsa. */
      const hai = new Set(camiñosHai);
      return {
        peza: "caminos",
        titulo: "Os camiños de Santiago",
        puntos: Object.entries(CAMIÑOS_EUROPA)
          .filter(([k]) => hai.has(k))
          .map(([k, c]) => ({
            cor: c.cor, forma: "liña" as const, texto: c.nome,
            clave: k, nota: c.nota,
          })),
        que: "Os trazados oficiais, etapa a etapa, desde Galicia ata onde "
          + "arrancan en Francia.",
        porque: "Mil anos movendo xente e cartos polos mesmos sitios.",
        // O que non se pode dicir noutro sitio: cales NON se debuxan. O
        // resto da explicación vive na ficha do panel.
        aviso: camiñosFaltan.length
          ? `Sen trazado oficial publicado: ${camiñosFaltan
              .map((k) => CAMIÑOS_EUROPA[k]?.nome ?? k).join(", ")}.`
          : "Só se debuxa o rexistro oficial do IGN.",
      };
    }
    if (sendasOn && sendas) {
      return {
        peza: "sendas",
        titulo: "Sendas oficiais",
        puntos: [{ cor: "#1f7a68", forma: "liña" as const,
                   texto: `${sendas.n} etapas · ${sendas.km.toLocaleString("gl-ES")} km` }],
        que: "Os itinerarios declarados de interese paisaxístico, coa súa "
          + "lonxitude e o seu desnivel.",
        porque: "É o territorio que a administración recoñece como digno de "
          + "andarse, e mantén.",
      };
    }
    const acesas = Object.keys(capasOn).filter((k) => capasOn[k] && CAPAS[k]);
    if (acesas.length) {
      const p = CAPAS[acesas[0]];
      return {
        peza: acesas[0],
        titulo: acesas.length === 1 ? p.nome : "Capas acesas",
        puntos: acesas.map((k) => ({ cor: CAPAS[k].cor, texto: CAPAS[k].nome })),
        que: p.que,
        porque: p.porque,
        aviso: p.aviso,
      };
    }
    if (cat === "destacados" && destacados) {
      const ks = Object.keys(DESTACADOS).filter((k) => destOn[k]);
      if (ks.length) {
        return {
          peza: "destacados",
          titulo: "Lugares destacados",
          puntos: ks.map((k) => ({ cor: DESTACADOS[k].cor, texto: DESTACADOS[k].nome })),
          que: "Catedrais, mosteiros, castelos, faros e praias con "
            + "declaración oficial ou atención documentada.",
          porque: "É a resposta á primeira pregunta de quen abre un mapa: e "
            + "que hai que ver.",
          // A nota di o que a cor NON significa, que é o que a xente
          // asumiría se non se dixese.
          aviso: "A cor di que é o lugar. O tamaño di se ten declaración e "
            + "de que rango, non canto vale.",
        };
      }
    }
    if (cat === "lendas") {
      const ks = Object.keys(lendasOn).filter((k) => lendasOn[k]);
      if (ks.length) {
        return {
          peza: "lendas",
          titulo: "Lugares cunha lenda no nome",
          puntos: ks.map((k) => ({ cor: LENDAS_COR[k], texto: LENDAS_NOME[k] })),
          que: "Topónimos que levan dentro unha criatura ou unha crenza: "
            + "mouras, trasnos, mámoas.",
          porque: "O nome é o rastro máis vello que queda dunha crenza, e ás "
            + "veces o único.",
          aviso: "Non son lendas recollidas: son nomes de lugar. O nome non "
            + "é un relato.",
        };
      }
    }
    if (cat === "terra" && microOn) {
      return {
        peza: "micro",
        titulo: "Os nomes da terra",
        puntos: [{ cor: "#7b93a6", texto: "topónimo recollido" }],
        que: "O nome de cada leira, penedo e regato, recollido casa por "
          + "casa.",
        porque: "É a memoria máis fina que hai e a que máis rápido se "
          + "perde: morre con quen a usaba.",
        aviso: micro
          ? `Unha mostra ao chou de ${micro.pts.length.toLocaleString("gl-ES")} `
            + `dos ${micro.total.toLocaleString("gl-ES")} recollidos.`
          : undefined,
      };
    }
    if (bateasOn) {
      return {
        peza: "bateas",
        titulo: "O mar repartido",
        puntos: [
          { cor: BATEA.cor, texto: "batea con concesión" },
          { cor: BATEA.pide, texto: "pedida e aínda non concedida" },
          { cor: BATEA.libre, texto: "cuadrícula libre" },
          { cor: BATEA.area, texto: "polígono de cultivo" },
        ],
        que: "A auga das rías está dividida en polígonos e cuadrículas "
          + "numeradas, cada unha co seu permiso.",
        porque: "É un reparto do mar coa mesma lóxica ca un reparto de "
          + "leiras. De aí sae o mexillón.",
        anos: bateasMeta ? "concesións en vigor hoxe" : undefined,
        aviso: bateasMeta
          ? `${glMil(bateasMeta.concesion)} con concesión e `
            + `${glMil(bateasMeta.libres)} libres. Unha concesión é un `
            + "permiso, non unha batea vista hoxe."
          : undefined,
      };
    }
    if (concentraOn) {
      return {
        peza: "concentracion",
        titulo: "Cando as leiras deixaron de ser mil",
        escala: [{ cor: CONCENTRA.cor, texto: "zona concentrada" }],
        que: "Un reparto novo do chan: as leiras pequenas dunha zona "
          + "xúntanse e devólvense feitas poucas fincas grandes.",
        porque: concentraMeta
          ? `A maior mudanza da paisaxe do século XX: de `
            + `${glMil(concentraMeta.parcelas_antes)} parcelas a `
            + `${glMil(concentraMeta.fincas_despois)}.`
          : "É a maior transformación da paisaxe galega do século XX.",
        anos: concentraMeta?.anos,
        aviso: "O ano é o do acordo firme, cando a leira vella deixa de "
          + "existir de dereito.",
      };
    }
    if (comunalOn || lumeOn) {
      const anosLume = anosDe((lumes?.features ?? []).map(
        (f) => f.properties?.a));
      // Cantos incendios ten cada ano. Cóntanse do dato para que a
      // pastilla poida dicilo e para que non apareza un ano baleiro.
      const porAno = new Map<number, number>();
      for (const f of lumes?.features ?? []) {
        const a = f.properties?.a;
        if (typeof a === "number") porAno.set(a, (porAno.get(a) ?? 0) + 1);
      }
      return {
        peza: comunalOn ? "montes" : "lume",
        titulo: comunalOn ? "O monte veciñal en man común" : "O que ardeu",
        puntos: [
          ...(comunalOn ? [{ cor: COMUNAL.cor,
            texto: comunalMeta
              ? `${gl(comunalMeta.n)} montes · `
                + `${gl(comunalMeta.hectareas)} hectáreas`
              : "monte veciñal en man común" }] : []),
          ...(lumeOn ? [{ cor: LUME.cor, texto: "perímetro de incendio" }] : []),
        ],
        que: comunalOn
          ? "Non é público nin privado: é dunha comunidade de veciños, e "
            + "non se pode vender nin dividir."
          : "Cada contorno é o perímetro dun incendio rexistrado, coa súa "
            + "data e a súa superficie.",
        porque: comunalOn
          ? "É preto dun cuarto de Galicia rexido por unha figura case "
            + "única en Europa."
          : "É o proceso que máis territorio move cada ano neste país.",
        anos: comunalOn ? comunalMeta?.anos : anosLume,
        anosEscolma: lumeOn && porAno.size > 1
          ? {
            anos: [...porAno.entries()].sort((a, b) => a[0] - b[0])
              .map(([ano, n]) => ({ ano, n })),
            sel: anoLume,
            onSel: setAnoLume,
          }
          : undefined,
        aviso: lumeOn
          ? "Só as campañas que o rexistro publicou con perímetro: un ano "
            + "que falta non é un ano sen lume."
          : undefined,
      };
    }
    if (escolasOn && escolas) {
      return {
        peza: "escolas",
        titulo: "As escolas que pagou a emigración",
        puntos: [
          { cor: ESCOLA.cor, texto: "unha escola en Galicia" },
          { cor: ESCOLA.halo, texto: "a cidade de onde viñeron os cartos" },
        ],
        que: "Escolas levantadas na aldea cos cartos dos emigrantes. A liña "
          + "vai á cidade de onde viñeron.",
        porque: "É a emigración contada ao revés: o que os que marcharon "
          + "mandaron de volta.",
        aviso: `A liña só se debuxa nas ${gl(nLiñas)} nas que a fonte di de `
          + "que cidade era a sociedade.",
      };
    }
    if (cat === "xente") {
      const ks = Object.keys(oficiosOn).filter((k) => oficiosOn[k]);
      if (ks.length) {
        return {
          peza: "persoas",
          titulo: "Persoas con biografía, polo seu oficio",
          puntos: ks.map((k) => ({ cor: OFICIOS[k].cor, texto: OFICIOS[k].nome })),
          que: "Xente nada aquí con biografía publicada, situada no concello "
            + "onde naceu.",
          porque: "Ensina de que sitios saíu quen escribiu, pintou ou "
            + "gobernou, e non é igual en todo o país.",
          aviso: "Sitúanse onde naceron, non onde viviron. E só as que teñen "
            + "biografía escrita.",
        };
      }
    }
    if (cat === "terra" && lindes) {
      return {
        peza: "lindes",
        titulo: "Os límites administrativos",
        puntos: [{ cor: LINDE, forma: "liña" as const,
          texto: "linde de concello" }],
        que: "Os 313 concellos coas súas liñas oficiais, e dentro deles as "
          + "parroquias.",
        porque: "A parroquia segue sendo a unidade coa que a xente di de "
          + "onde é, e non é o concello.",
        aviso: "As parroquias que se contan son as do decreto; as que se "
          + "debuxan, as do IDEG: unhas poucas máis.",
      };
    }
    return null;
  })();

  const lendaVista = lenda;

  /* ── cambiar de categoría ────────────────────────────────────────────── */
  /**
   * Cambiar de tema, non de aplicación.
   *
   * As seis categorías presentábanse como temas e funcionaban como modos
   * exclusivos: o clic no concello estaba tapado por un `if (cat !==
   * "terra") return`, e entrar en calquera tema pechaba a ficha e voaba de
   * volta a Galicia enteira. Así que en cinco das seis categorías o obxecto
   * central do produto, a ficha coas vinte e tres fontes do lugar, non
   * existía. Agora a categoría di que capas se acenden e a escolla di que
   * lugar se mira, que son dúas cousas distintas e non teñen por que
   * apagarse unha á outra.
   */
  const irA = useCallback(async (id: Categoria) => {
    setCat(id);
    setCapasOn({}); setOficiosOn({}); setCamiños(false); setCamiñoSo(null);
    setCapasPregadas(false);
    setSendasOn(false); setViñaOn(false); setDopSel(null); setConcepto(null);
    setFitoSel(null);
    // A despoboación tamén se apaga, e non é un detalle. O seu botón vive
    // no panel de A Nosa Terra, que se retira ao cambiar de categoría: se
    // quedaba acesa, o mapa seguía pintado de laranxa en Cultura, a lenda
    // seguía a explicar a despoboación e non había maneira de apagala sen
    // volver a A Nosa Terra. Unha capa que non se pode apagar desde onde
    // se ve non é unha capa, é unha mancha.
    if (id !== "terra") setDespoboacion(false);
    setPunto(null);
    setAviso(`${CATEGORIAS.find((c) => c.id === id)?.nome}. `
      + `${VERBA[id]}: ${(cifras?.categorias?.[id]?.[0] ?? 0).toLocaleString("gl-ES")}.`);
    if (id === "cultura" || id === "gastro") {
      await pedirCapa("eolico"); await pedirCapa("eolico_tram");
    }
    if (id === "gastro" && !viña) setViña(await pedir<Vinedo>("vinedo"));
    if (id === "gastro" && !gastroPedido.current) {
      gastroPedido.current = true;
      fetch("/datos/gastronomia.json").then((r) => (r.ok ? r.json() : null))
        .then((g) => {
          if (!g?.por_concello) return;
          const m: Record<string, { t: string; p: string }> = {};
          for (const lista of Object.values(g.por_concello) as
              { n: string; t: string; p: string }[][]) {
            for (const d of lista) m[d.n] = { t: d.t, p: d.p };
          }
          setGastroTipos(m);
          if (Array.isArray(g.toda_galicia)) setGastroPais(g.toda_galicia);
          if (Array.isArray(g.no_mar)) setGastroMar(g.no_mar);
        }).catch(() => { gastroPedido.current = false; });
    }
    if (id === "lendas" && !lendas.length) setLendas(await pedir<Lenda[]>("lendas"));
    if (id === "lendas" && !seresPedidos.current) {
      seresPedidos.current = true;
      fetch("/datos/lendas-seres.json").then((r) => (r.ok ? r.json() : null))
        .then((d) => { if (d?.seres) setSeres(d.seres as SerMitico[]); })
        .catch(() => { seresPedidos.current = false; });
    }
    if (id === "xente") {
      if (!persoas.length) setPersoas(await pedir<Persoa[]>("persoas"));
      setOficiosOn({ letras: true });
    }
    if (id === "destacados") {
      const d = destacados ?? await fetch("/datos/destacados.json")
        .then((r) => (r.ok ? r.json() : null)).catch(() => null);
      if (d) { setDestacados(d as Destacados); }
      // Unha soa clase acesa: a máis numerosa, que é a que enche o mapa.
      setDestOn({ declarado: true });
    }
    if (id === "historia" && !mapas.length) setMapas(await pedir<MapaAntigo[]>("mapas"));
    if (id === "cultura") setCapasOn({ patrimonio: true });
  }, [pedirCapa, lendas.length, persoas.length, mapas.length, viña, pecharTarxeta]);

  /* ── o foco do buscador ───────────────────────────────────────────────
     O campo tiña `autoFocus={buscaAberta}`, e iso en React só actúa cando o
     elemento se monta. O diálogo non se desmonta nunca: só se agocha co
     CSS. Así que ao abrilo o foco quedaba no botón, ou no corpo se se usara
     o atallo, e escribir non facía nada. O buscador era a única alternativa
     ao rato para escoller un concello, así que sen el non había maneira de
     usar isto co teclado. */
  useEffect(() => {
    if (buscaAberta) {
      quenAbriu.current = document.activeElement as HTMLElement;
      // Un fotograma de marxe: mentres a caixa está en visibility hidden,
      // o navegador non lle dá o foco a nada de dentro.
      const id = requestAnimationFrame(() => campoBusca.current?.focus());
      return () => cancelAnimationFrame(id);
    }
    // Ao pechar, o foco volve de onde saíu. Se non, cae no corpo e quen
    // navega co teclado ten que percorrer a páxina enteira outra vez.
    quenAbriu.current?.focus();
    quenAbriu.current = null;
  }, [buscaAberta]);

  /* ── teclado ─────────────────────────────────────────────────────────── */
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault(); setBuscaAberta((v) => !v);
      } else if (e.key === "Escape") {
        if (salaIdx !== null) setSalaIdx(null);
        else if (buscaAberta) setBuscaAberta(false);
        else { pecharTarxeta(); setCat("terra"); }
      } else if (salaIdx !== null && mapas.length) {
        if (e.key === "ArrowLeft") setSalaIdx((i) => ((i! - 1) + mapas.length) % mapas.length);
        if (e.key === "ArrowRight") setSalaIdx((i) => (i! + 1) % mapas.length);
      }
    };
    addEventListener("keydown", tecla);
    return () => removeEventListener("keydown", tecla);
  }, [buscaAberta, salaIdx, mapas.length, pecharTarxeta]);

  /* ── a busca ─────────────────────────────────────────────────────────── */
  /**
   * As aldeas píobense en canto se escriben tres letras.
   *
   * A portada promete «sinala calquera lugar de Galicia» e o buscador
   * coñecía 4.098: os 313 concellos e as 3.785 parroquias. As 36.190
   * entidades de poboación estaban colleitadas, servidas e sen usar, así
   * que a metade dos nomes cos que a xente di de onde é non se atopaban.
   *
   * Van á parte porque son dous megas, e non se lle poden cargar de saída a
   * quen só quere ver o mapa. Tres letras é onde a lista deixa de ser
   * ruído.
   */
  useEffect(() => {
    if (aldeas || chan(q).length < 3) return;
    let vivo = true;
    fetch("/datos/entidades-indice.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setAldeas(d as Aldea[]); })
      .catch(() => {});
    return () => { vivo = false; };
  }, [q, aldeas]);

  /* E as persoas tamén: quen busca «Castelao» non busca unha aldea. Van á
     parte polo mesmo motivo ca as aldeas: só se piden cando alguén escribe. */
  useEffect(() => {
    if (persoas.length || chan(q).length < 3) return;
    let vivo = true;
    pedir<Persoa[]>("persoas")
      .then((d) => { if (vivo) setPersoas(d); })
      .catch(() => {});
    return () => { vivo = false; };
  }, [q, persoas.length]);

  const froitos = (() => {
    const qn = chan(q);
    if (qn.length < 2) return [] as Busca[];
    const cs: Busca[] = [], ps: Busca[] = [];
    for (const b of busca) {
      if (!chan(b[0]).includes(qn)) continue;
      (b[2] === "c" ? cs : ps).push(b);
      if (cs.length >= 6 && ps.length >= 8) break;
    }
    const orde = (a: Busca, b: Busca) => chan(a[0]).indexOf(qn) - chan(b[0]).indexOf(qn);
    const as: Busca[] = [];
    if (qn.length >= 3 && aldeas) {
      for (const a of aldeas) {
        if (!a[1].includes(qn)) continue;
        as.push([a[0], a[3], "a"]);
        if (as.length >= 8) break;
      }
    }
    // As persoas van co índice da lista no canto do INE: o buscador leva
    // ata elas igual que ata un lugar, que para iso están no mapa.
    const xs: Busca[] = [];
    if (qn.length >= 3 && persoas.length) {
      for (let i = 0; i < persoas.length; i++) {
        if (!chan(persoas[i][2]).includes(qn)) continue;
        xs.push([persoas[i][2], String(i), "x"]);
        if (xs.length >= 6) break;
      }
    }
    return [...cs.sort(orde).slice(0, 6), ...ps.sort(orde).slice(0, 8),
            ...as.sort(orde), ...xs.sort(orde)];
  })();

  /** Escoller unha persoa do buscador: a lente da xente co seu oficio
   *  aceso, o voo ata o seu concello e o anel enriba do seu punto. */
  const escollerPersoa = useCallback((i: number) => {
    const p = persoas[i];
    if (!p) return;
    const [lon, lat, n, oficio, fam, ano, ref] = p;
    setSecAberta(true);
    void irA("xente").then(() => {
      setOficiosOn({ [fam]: true });
      setPunto({
        n, s: oficio + (ano ? ` · ${ano}` : ""),
        cor: (OFICIOS[fam] ?? OFICIOS.letras).cor,
        capa: "Persoa con biografía", lonlat: [lon, lat],
        url: ligazonPersoa(ref),
      });
      setAviso(`${n}. ${oficio}.`);
    });
    mapa.current?.flyTo({ center: [lon, lat], zoom: 11.5,
      duration: reducido ? 0 : 1800, essential: true });
  }, [persoas, irA, reducido]);

  /* A historia pídese ao entrar en «A Nosa Historia», nin antes nin
   * despois.
   *
   * Estivo dúas veces no sitio equivocado e as dúas custaron algo. Primeiro
   * dentro do efecto que se dispara ao escoller un concello, e alí non
   * chegaba a tempo: a barra dos mil anos vive na portada e amosaba os nove
   * fitos vellos ata que alguén premía nun concello.
   *
   * Ao arranxalo pasou ao arranque, e daquela **medíuse**: son 0,56 MB que
   * baixaban en TODAS as visitas, incluídas as de quen nunca abre a
   * historia. Iso é o 15 % da carga inicial regalado.
   *
   * O sitio bo é o terceiro: cando alguén entra na categoría que a usa. A
   * barra do tempo só existe alí, e o bloque da ficha lévao consigo.
   */
  useEffect(() => {
    if (cat !== "historia" || historia) return;
    let vivo = true;
    fetch("/datos/historia.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (!vivo || !d?.lista?.length) return;
        setHistoria(d.lista as FitoHistorico[]);
      })
      .catch(() => {});
    // O índice fito → concello, para que premer un fito poida voar ao seu
    // lugar. Son 60 kB e só baixan ao entrar na lente da historia.
    if (!historiaAquí) {
      fetch("/datos/historia-concellos.json").then((r) => (r.ok ? r.json() : null))
        .then((d) => { if (vivo && d?.por_concello) setHistoriaAquí(d.por_concello); })
        .catch(() => {});
    }
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cat, historia]);

  /** Abrir un fito: a súa tarxeta, o seu ano, e o voo ao seu sitio se o
   *  ten. O de antes (buscar o concello por ano e título nun índice que
   *  lista os fitos en varios concellos) abría a ficha de Pontevedra para
   *  unha mámoa de Rodeiro: agora as coordenadas van DENTRO do fito. */
  const abrirFito = useCallback((f: FitoHistorico) => {
    setAno(f.ano);
    setFitoSel(f);
    const lg = f.lugares?.find((l) => l.lon != null && l.lat != null);
    if (lg) {
      mapa.current?.flyTo({ center: [lg.lon!, lg.lat!], zoom: 10.4,
        duration: reducido ? 0 : 1800, essential: true });
    }
    setAviso(`${f.titulo}. ${lg ? `No concello de ${lg.nome}.` : ""}`);
  }, [reducido]);

  /* As épocas do WMS histórico cárganse ao arrincar, non ao escoller un
     concello: son as opcións do botón do mapa, e o botón está sempre. */
  useEffect(() => {
    let vivo = true;
    fetch("/datos/epocas.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d?.epocas) setEpocas(d.epocas as Epoca[]); })
      .catch(() => {});
    return () => { vivo = false; };
  }, []);

  useEffect(() => {
    if (!escolla || cobertura) return;
    let vivo = true;
    fetch("/datos/cobertura.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setCobertura(d as Cobertura); })
      .catch(() => {});
    fetch("/datos/aldeas-baleiras.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setBaleiras(d as AldeasBaleiras); })
      .catch(() => {});
    // Os que marcharon. Cen quilobytes cos 313 concellos.
    fetch("/datos/emigracion.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setEmigra(d as Emigracion); })
      .catch(() => {});
    // Só o índice por concello: 60 kB fronte aos 549 do corpus enteiro.
    fetch("/datos/historia-concellos.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d?.por_concello) setHistoriaAquí(d.por_concello); })
      .catch(() => {});
    fetch("/datos/patrimoniogalego.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setVeciñal(d as PatrimonioVeciñal); })
      .catch(() => {});
    fetch("/datos/estado-patrimonio.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setEstadoPat(d as EstadoPatrimonio); })
      .catch(() => {});
    fetch("/datos/destaques.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setDestaques(d as Destaques); })
      .catch(() => {});
    fetch("/datos/europeana-imaxes.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setRetratos(d as Retratos); })
      .catch(() => {});
    fetch("/datos/montes-resumo.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setMontes(d as Comunal<Monte>); })
      .catch(() => {});
    fetch("/datos/concentracion-resumo.json").then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d) setConcentra(d as Comunal<ZonaConcentrada>); })
      .catch(() => {});
    return () => { vivo = false; };
  }, [escolla, cobertura]);

  const dat = escolla ? st[escolla] : null;
  const serie = escolla ? censos[escolla] : undefined;

  /* A poboación total de Galicia, sumada do padrón concello a concello.
     Vai no chip da capa, onde se acende. */
  const pobTotal = useMemo(
    () => Object.values(st).reduce((s, c) => s + (c.pob?.[1] ?? 0), 0), [st]);
  /* ── Quen ocupa o detalle ─────────────────────────────────────────────

     A lei que máis arranxa: **cabe unha cousa**. E a orde decídese aquí, nun
     sitio só, en vez de en cada peza por separado, que é o que facía que
     catro tarxetas se abrisen á vez e unha quedase baleira debaixo doutra.

     Un punto premido gaña sobre un concello aberto, porque premer é o máis
     recente que fixo alguén. E un concello gaña sobre a sección, porque a
     sección é onde se está e o concello é o que se preguntou. */
  /* O punto xa non abre o dossier.
  
     Abría unha folla de 420 px por 900 para ensinar tres liñas de texto, e
     o resto era un rectángulo gris baleiro. Unha tarxeta que se abre para
     non dicir nada é peor ca non abrirse: ocupa media pantalla, tapa o
     mapa e obriga a pechala.
  
     Agora premer un punto leva o mapa ata el e ensina o seu nome nunha
     etiqueta pequena ancorada, co botón para ir á fonte se a ten. */
  const tituloDetalle = escolla ? (st[escolla]?.n ?? "O lugar")
      : inquilino === "fito" && fitoSel ? fitoSel.titulo
        : (CATEGORIAS.find((c) => c.id === cat)?.nome ?? "Sección");

  /* ── O mapa apártase cando abre a folla da dereita ────────────────────
     O que se está a mirar non pode quedar debaixo do que o explica. O
     recheo é da cámara (`easeTo` con padding), así que persiste: calquera
     voo posterior xa conta con el, e ao pechar a folla o mapa recupera o
     seu sitio.

     Só para a folla de SECCIÓN e a evidencia: a ficha dun lugar xa trae o
     seu propio encadre en `escoller`, e apartar aquí tamén cancelaríalle
     o voo a medio camiño. Nunha pantalla estreita nada: alí a folla sobe
     desde abaixo e non tapa o costado. */
  /* O primeiro encadre pasa polo mesmo sitio que todos os demais.

     O construtor do mapa xa encadra, pero faino cunha cámara que aínda
     non ten recheo, e o recheo de repouso chega despois e move o país.
     Quen entraba vía un encadre e quen pechaba unha ficha vía outro,
     medio grao máis ao leste e un pouco máis pequeno. */
  const xaEncadrado = useRef(false);
  useEffect(() => {
    if (!listo || xaEncadrado.current) return;
    xaEncadrado.current = true;
    encadrar(mapa.current, CADRO, marxe(), 0);
  }, [listo]);

  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    if (typeof window !== "undefined" && window.innerWidth <= 860) return;
    if (inquilino === "lugar") return;   // o encadre do lugar manda el
    /* O recheo de repouso NON é cero: é o mesmo `marxe()` co que
       `encadrar` enmarca todo o demais. Dous recheos distintos para a
       mesma cámara déixana sempre corrida, e con cero o país marchaba
       cento cincuenta píxeles á esquerda cada vez que se pechaba algo. */
    const base = marxe();
    m.easeTo({
      padding: { ...base, right: base.right + ocoDereita },
      duration: reducido ? 0 : 700,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ocoDereita, listo, reducido]);

  // Pechar retira o de arriba e deixa ver o de abaixo. Non pecha todo: quen
  // premeu un muíño estando nun concello quere volver ao concello.
  /* A escala sae dos metros por píxel do propio mapa.
     
     MapLibre dáos coa latitude e o zoom do momento, que é o que importa:
     nun mapa de Mercator un quilómetro en Ribadeo e un quilómetro en Tui
     non miden o mesmo na pantalla. Escóllese o chanzo redondo (1, 2, 5,
     10…) que máis se achegue a douscentos píxeles. */
  useEffect(() => {
    const m = mapa.current;
    if (!m || !listo) return;
    const medir = () => {
      const c = m.getCenter();
      const mpp = 156543.03392 * Math.cos(c.lat * Math.PI / 180)
        / Math.pow(2, m.getZoom());
      /* A barra apunta a douscentos píxeles nun escritorio e a cento
         dez nun teléfono. Non se recorta con CSS a propósito: unha
         escala que di douscentos quilómetros e mide menos do que di é
         unha escala que mente, e a saída correcta é escoller un chanzo
         máis pequeno, non acurtar a barra. */
      const obxectivo = typeof window !== "undefined" && window.innerWidth <= 860
        ? 110 : 200;
      const cru = mpp * obxectivo;
      const orde = Math.pow(10, Math.floor(Math.log10(cru)));
      const paso = [1, 2, 5, 10].find((k) => cru <= k * orde) ?? 10;
      const metros = paso * orde;
      setEscala({ m: metros, px: Math.round(metros / mpp) });
    };
    medir();
    m.on("move", medir);
    return () => { m.off("move", medir); };
  }, [listo]);

  /* A cor da lente acesa mándalle a `--accent`, que é o que tinta o
     contador, a marca e o resplandor. Vai no elemento e non nunha folla
     porque cambia sete veces e non trinta. */
  useEffect(() => {
    const e = document.documentElement;
    e.style.setProperty("--accent", `var(--lente-${cat})`);
    // A que le, que non é a mesma. O verde da terra a 22 px sobre cristal
    // daba 4,11:1, e con branco enriba 4,27:1.
    e.style.setProperty("--accent-forte", `var(--lente-${cat}-forte)`);
  }, [cat]);

  /* ── As capas de cada lente ───────────────────────────────────────────
     O handoff trae unha táboa `LAYERS` cunha lista por lente, e as notas
     desa táboa son boas: din o que a capa NON é, que é o que fai falta
     saber antes de acendela («301 · aínda non son reais»).

     Pero as cifras da táboa son de xullo: di «9 fitos históricos» e hoxe
     son 122, e «361 gravacións orais» cando son 2.094. Así que os nomes e
     as formas veñen da táboa e **as cifras do ficheiro**, sempre.

     A forma non é decoración: é como se debuxa a capa. Un anel quere dicir
     que aínda non é real, e por iso os eólicos en tramitación van en anel
     e non en punto. */
  const capasDaLente: CapaLente[] = (() => {
    const n = (k: string) => cifras?.capas?.[k];
    const conta = (v: number | undefined, sufixo: string) =>
      v === undefined ? "" : `${gl(v)} ${sufixo}`;
    if (cat === "terra") return [
      { id: "lindes", nome: "límites administrativos", forma: "liña",
        cor: LINDE,
        nota: cifras ? `313 concellos · ${gl(cifras.parroquias)} parroquias` : "",
        conta: 313, acesa: lindes },
      { id: "despob", nome: "despoboación", forma: "mancha", cor: "#8c3b22",
        nota: "canto perdeu cada concello do seu propio máximo",
        conta: demo?.perden, acesa: despoboacion },
      { id: "pob", nome: "poboación actual", forma: "mancha", cor: "#6e6e6d",
        nota: "cantos veciños ten hoxe cada concello, en grises",
        conta: pobTotal || undefined, acesa: pobOn },
      { id: "risco", nome: "o que se cae", forma: "punto", cor: "#c2703a",
        nota: "o patrimonio da veciñanza, e como está hoxe",
        conta: estadoPat?.en_risco_situados, acesa: riscoOn },
      { id: "eolico", nome: "aeroxeradores", forma: "punto", cor: "#508098",
        nota: conta(n("eolico"), "muíños en funcionamento"),
        conta: n("eolico"), acesa: !!capasOn.eolico },
      { id: "eolicot", nome: "eólicos en tramitación", forma: "anel",
        cor: "#f0b058",
        nota: `${conta(n("eolico_tram"), "")}· aínda non son reais`,
        conta: n("eolico_tram"), acesa: !!capasOn.eolico_tram },
      /* A cor do chip é a da liña que se debuxa. Levaba o verde das árbores
         senlleiras e a capa píntase noutro: un chip que non di a verdade é
         peor ca un chip gris. */
      /* O monte comunal e o lume, un debaixo do outro. Estaban os dous
         colleitados e ningún se vía no mapa: 3.290 montes que son preto
         dun cuarto de Galicia, e 4.376 perímetros de incendio. */
      { id: "comunal", nome: "monte veciñal en man común", forma: "mancha",
        cor: COMUNAL.cor,
        nota: comunalMeta
          ? `${gl(comunalMeta.n)} montes · ${gl(comunalMeta.hectareas)} `
            + "hectáreas, case un cuarto do país"
          : "nin público nin privado: dunha comunidade de veciños",
        conta: comunalMeta?.n, acesa: comunalOn },
      { id: "lume", nome: "o que ardeu", forma: "anel", cor: LUME.cor,
        nota: "perímetros de incendio rexistrados polo SIRFOG",
        conta: lumes?.features?.length, acesa: lumeOn },
      { id: "concentra", nome: "concentración parcelaria", forma: "mancha",
        cor: CONCENTRA.cor,
        nota: concentraMeta
          ? `${gl(concentraMeta.n)} zonas · ${glMil(concentraMeta.parcelas_antes)} `
            + `parcelas pasaron a ser ${glMil(concentraMeta.fincas_despois)}`
          : "onde se refixo o mapa das leiras",
        conta: concentraMeta?.n, acesa: concentraOn },
      /* As bateas van nesta lente porque son territorio: unha concesión
         de cultivo é un anaco de ría con dono e con número, igual ca unha
         leira. E vai despois da concentración a propósito: as dúas contan
         o mesmo, que alguén repartiu unha superficie. */
      { id: "bateas", nome: "bateas", forma: "punto", cor: BATEA.cor,
        nota: bateasMeta
          ? `${glMil(bateasMeta.concesion)} cuadrículas con concesión e `
            + `${glMil(bateasMeta.libres)} libres`
          : "as concesións de cultivo nas rías",
        conta: bateasMeta?.concesion, acesa: bateasOn },
      { id: "sendas", nome: "sendas", forma: "liña", cor: SENDA.cor,
        nota: sendas ? `${sendas.n} etapas · ${gl(sendas.km)} km` :
          "itinerarios de interese paisaxístico",
        conta: sendas ? `${gl(Math.round(sendas.km))} km` : undefined,
        acesa: sendasOn },
    ];
    if (cat === "destacados") return Object.entries(DESTACADOS).map(([id, d]) => ({
      id, nome: d.nome, forma: "punto" as const, cor: d.cor,
      nota: "lugares con declaración ou atención",
      conta: destacados
        ? destacados.lugares.filter((x) => x.fam === id).length : undefined,
      acesa: !!destOn[id],
    }));
    if (cat === "cultura") return [
      { id: "patrimonio", nome: "patrimonio catalogado", forma: "punto",
        cor: CAPAS.patrimonio.cor, nota: CAPAS.patrimonio.nota,
        conta: capasConta?.capas.patrimonio, acesa: !!capasOn.patrimonio },
      { id: "ocultas", nome: "galicia agochada", forma: "punto",
        cor: CAPAS.ocultas.cor, nota: CAPAS.ocultas.nota,
        conta: capasConta?.capas.ocultas, acesa: !!capasOn.ocultas },
      { id: "bic", nome: "bens de interese cultural", forma: "punto",
        cor: CAPAS.bic.cor, nota: conta(n("bic"), "declarados no DOG"),
        conta: n("bic"), acesa: !!capasOn.bic },
      { id: "senlleiras", nome: "árbores senlleiras", forma: "punto",
        cor: CAPAS.senlleiras.cor, nota: CAPAS.senlleiras.nota,
        conta: capasConta?.capas.senlleiras, acesa: !!capasOn.senlleiras },
      { id: "museos", nome: "museos", forma: "punto", cor: CAPAS.museos.cor,
        nota: conta(n("museos"), "no rexistro oficial"),
        conta: n("museos"), acesa: !!capasOn.museos },
      { id: "oral", nome: "gravacións orais", forma: "punto", cor: CAPAS.oral.cor,
        nota: CAPAS.oral.nota, conta: capasConta?.capas.oral,
        acesa: !!capasOn.oral },
      { id: "camiños", nome: "camiños de Santiago", forma: "liña",
        cor: CAMIÑO.cor, nota: "a rede oficial do IGN, cos trazados BIC",
        acesa: camiños },
      /* A fala tamén é unha capa, e antes non o era: vivía escondida nunha
         sección do panel, así que había que abrir a folla e baixar para
         descubrir que existía. Acéndese coma as demais e o mapa acende
         cos puntos de enquisa; o concepto escóllese na folla. */
      { id: "fala", nome: "o mapa da fala", forma: "punto",
        cor: CORES_FALA[0] ?? COR_FALA_RESTO,
        nota: alpi ? `${alpi.puntos.length} puntos de enquisa · `
              + `${gl(alpi.conceptos.length)} palabras` : "como se dicía cada cousa",
        conta: alpi?.conceptos.length, acesa: falaOn },
    ];
    /* A gastronomía non ten tarxeta de capas: alí quen pinta o mapa é o
       panel da dereita, coas denominacións, a viña e as lonxas como
       filas. Ten lóxica: as zonas son a lista. */
    if (cat === "gastro") return [];
    if (cat === "lendas") return Object.keys(LENDAS_NOME).map((k) => ({
      id: k, nome: LENDAS_NOME[k], forma: "punto" as const, cor: LENDAS_COR[k],
      nota: "sempre «lenda», nunca un feito",
      conta: lendas.length
        ? lendas.filter(([kk]) => kk === k).length : undefined,
      acesa: !!lendasOn[k],
    }));
    if (cat === "xente") return [
      ...Object.entries(OFICIOS).map(([k, o]) => ({
        id: k, nome: o.nome, forma: "punto" as const, cor: o.cor,
        nota: "persoas con biografía, no concello onde naceron",
        conta: persoas.length
          ? persoas.filter((p) => p[4] === k).length : undefined,
        acesa: !!oficiosOn[k],
      })),
      /* As escolas van nesta lente e non noutra porque son xente: non é
         patrimonio construído, é o que uns emigrantes decidiron facer coa
         súa aldea desde a outra beira do Atlántico. */
      { id: "escolas", nome: "as escolas da emigración", forma: "liña" as const,
        cor: ESCOLA.cor,
        nota: escolas
          ? `${gl(escolas.total)} escolas · ${gl(nLiñas)} din de que cidade `
            + "de América viñeron os cartos"
          : "escolas pagadas polos emigrantes desde América",
        conta: escolas?.total, acesa: escolasOn },
    ];
    return [];
  })();

  /* Enfocar por desenfoque, non por recadro.

     Antes o paso debuxaba un rectángulo arredor da peza, e coa escena
     enteira (o mapa) non había rectángulo que valese: sinalaba un anaco
     de Galicia ao chou, que non era nada. Agora non se rodea nada:
     esbórranse as pezas que NON se están a contar. Para iso vaise desde
     a peza ata a raíz e, en cada chanzo, esbórranse os seus irmáns; o
     que queda nítido é ela e o camiño que leva ata ela. */
  useEffect(() => {
    const sel = coach < 0 ? null : PASOS_COACH[coach]?.sinal;
    const raiz = document.querySelector("main.atlas");
    if (coach < 0 || !raiz) return;

    /* ## Marcar unha peza non é sempre marcar ESA peza
     *
     * Moitas veces había partes sen desenfocar que non se sinalaban. E
     * non era unha peza que
     * se escapase: eran as dúas máis grandes, e en seis dos once pasos.
     *
     * O motivo é `display: contents`. Esta pantalla ten dous envoltorios
     * así, e non por capricho: `.ins-esquerda` no teléfono e `.ins-baixo`
     * no escritorio existen para que as mesmas pezas cambien de sitio
     * sen mover nada no DOM. Un elemento con `display: contents` **non
     * xera caixa**: os seus fillos píntanse como se fosen do avó. E o que
     * non xera caixa non se pode esborrar, porque `filter` e `opacity`
     * necesitan unha caixa que filtrar. A clase poñíase, o navegador
     * aceptábaa, e non pasaba nada: no teléfono a barra da marca e a
     * folla das capas quedaban nítidas en case todos os pasos.
     *
     * Non se pode arranxar quitando os envoltorios, que están aí por unha
     * razón boa. Arránxase baixando: se o que hai que esborrar non ten
     * caixa, esbórranse os seus fillos, e así ata atopar quen si a teña.
     */
    const marcar = (e: Element, fóra: Element[]) => {
      if (e.classList.contains("ins-coach")
        || e.classList.contains("so-lectores")) return;
      if (getComputedStyle(e).display === "contents") {
        for (const f of Array.from(e.children)) marcar(f, fóra);
      } else fóra.push(e);
    };

    const esvaer = () => {
      /* A primeira que se VEXA. Cada paso lista unha peza por disposición
         (a do escritorio e a do teléfono) e a que non toca está apagada:
         collendo a primeira que existe esbórrase a pantalla arredor dunha
         caixa que non está á vista, e o titorial sinala a nada. */
      const alvo = sel
        ? sel.split(",").map((x) => document.querySelector(x.trim()))
          .find((e) => !!e && e.getBoundingClientRect().height > 0)
        : null;
      const fóra: Element[] = [];
      /* ## Sen peza que sinalar, esbórrase todo
       * Os dous últimos pasos falan da ficha dun concello, que na primeira
       * visita aínda non está aberta: non hai a que apuntar. Antes iso
       * resolvíase non esborrando nada, e o resultado era peor ca o
       * problema: despois de nove pasos coa pantalla esvaecida, os dous
       * últimos víanse enteiros e nítidos, que é exactamente o aspecto de
       * algo que deixou de funcionar. Esborrar todo non sinala nada, e
       * non ten por que: di que agora o que hai que ler é a tarxeta. */
      if (!alvo) {
        for (const fillo of Array.from(raiz.children)) marcar(fillo, fóra);
        fóra.forEach((e) => e.classList.add("esvaído"));
        return fóra;
      }
      let n: Element | null = alvo;
      while (n && n !== raiz && n.parentElement) {
        for (const irmán of Array.from(n.parentElement.children)) {
          if (irmán !== n) marcar(irmán, fóra);
        }
        n = n.parentElement;
      }
      fóra.forEach((e) => e.classList.add("esvaído"));
      return fóra;
    };
    // Un respiro: o paso acaba de cambiar e pode que a peza aínda non
    // estea no seu sitio (a folla que se abre, a lista que se prega).
    let postos: Element[] = [];
    const t = setTimeout(() => { postos = esvaer(); }, 60);
    return () => {
      clearTimeout(t);
      postos.forEach((e) => e.classList.remove("esvaído"));
      raiz.querySelectorAll(".esvaído")
        .forEach((e) => e.classList.remove("esvaído"));
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [coach]);

  /**
   * Unha soa capa acesa por lente.
   *
   * A razón é de deseño: dúas nubes de
   * puntos á vez tápanse unha á outra, e a lenda tiña que explicar
   * mesturas que ninguén pedira. Premer unha capa acéndea e apaga a que
   * estivese; premer a acesa apágaa e non queda ningunha.
   */
  /** Se a lista de capas está pregada. Prégase soa ao acender unha capa
   *  e desprégase ao apagala ou ao cambiar de lente. */
  const [capasPregadas, setCapasPregadas] = useState(false);
  /** Se a lenda está aberta polo seu andar de abaixo. Péchase soa ao
   *  cambiar de capa: o texto longo é sempre doutra cousa. */
  const [lendaAberta, setLendaAberta] = useState(false);
  const pezaVista = lenda?.peza ?? null;
  useEffect(() => { setLendaAberta(false); }, [pezaVista]);

  const acenderCapa = useCallback((id: string) => {
    /* ## Unha capa acesa, e só unha
     *
     * A regra é da casa desde a ronda dez e volveuse romper: o monte
     * comunal, o lume, a concentración e as bateas quedaran como
     * interruptores independentes «porque o mapa bo é o das dúas xuntas».
     * Non o é. Con dúas capas de mancha acesas non se ven dúas cousas,
     * vese unha mestura na que non se sabe que é cada mancha, e a lenda
     * ten que explicar dúas capas de golpe nun sitio no que non caben.
     *
     * Así que aquí non hai excepcións: acender unha apaga a anterior, en
     * todas as lentes. Premer a que está acesa apágaa e non queda ningunha.
     */
    if (cat === "terra") {
      const acesa: Record<string, boolean> = {
        lindes, despob: despoboacion, pob: pobOn, risco: riscoOn,
        eolico: !!capasOn.eolico, eolicot: !!capasOn.eolico_tram,
        sendas: sendasOn, comunal: comunalOn, lume: lumeOn,
        concentra: concentraOn, bateas: bateasOn,
      };
      setLindes(false); setDespoboacion(false); setPobOn(false);
      setRiscoOn(false); setSendasOn(false); setCapasOn({});
      setComunalOn(false); setLumeOn(false); setConcentraOn(false);
      setBateasOn(false);
      if (acesa[id]) return;   // premer a acesa é apagala
      if (id === "lindes") return setLindes(true);
      if (id === "despob") {
        if (!demo) pedir<Demografia>("demografia").then(setDemo);
        return setDespoboacion(true);
      }
      if (id === "pob") {
        /* A curva de Galicia vive en `demografia.json`, e antes só se
           baixaba ao acender a despoboación: quen acendía a poboación
           directamente vía o mapa pintado e o panel sen gráfica. */
        if (!demo) pedir<Demografia>("demografia").then(setDemo);
        return setPobOn(true);
      }
      if (id === "risco") return acenderRisco();
      if (id === "sendas") {
        if (!sendas) pedir<Sendas>("sendas").then(setSendas);
        return setSendasOn(true);
      }
      if (id === "eolico") return setCapasOn({ eolico: true });
      if (id === "eolicot") return setCapasOn({ eolico_tram: true });
      if (id === "comunal") return setComunalOn(true);
      if (id === "lume") return setLumeOn(true);
      if (id === "concentra") return setConcentraOn(true);
      if (id === "bateas") return setBateasOn(true);
      return;
    }
    if (cat === "destacados")
      return setDestOn((v) => (v[id] ? {} : { [id]: true }));
    if (cat === "lendas") {
      // A clase acesa manda tamén no panel: o ser dela pasa a ser o que
      // se conta, así que a escolla manual anterior retírase.
      setSerSel(null);
      setSecAberta(true);
      return setLendasOn((v) => (v[id] ? {} : { [id]: true }));
    }
    if (cat === "xente") {
      // As escolas tampouco son unha excepción: entran no mesmo grupo
      // exclusivo ca os oficios. Eran seis mil puntos de persoas máis
      // trescentos de escolas máis as liñas a América, todo á vez.
      const eraEscolas = escolasOn;
      const eraOficio = !!oficiosOn[id];
      setEscolasOn(false); setOficiosOn({});
      if (id === "escolas") return eraEscolas ? undefined : setEscolasOn(true);
      if (eraOficio) return;
      return setOficiosOn({ [id]: true });
    }
    // Cultura e gastronomía comparten o mesmo peto de capas.
    const estaba = id === "camiños" ? camiños
      : id === "fala" ? falaOn
        : id === "viña" ? viñaOn : !!capasOn[id];
    setCamiños(false); setViñaOn(false); setCapasOn({}); setDopSel(null);
    if (id !== "fala") { setFalaOn(false); setConcepto(null); }
    if (estaba) { setFalaOn(false); setConcepto(null); return; }
    if (id === "camiños") return setCamiños(true);
    if (id === "fala") {
      /* Báixanse AS DÚAS obras, non unha. Antes o mapa abría e o libro
         quedaba de porta pechada ao lado, e a folla lía coma se unha das
         dúas cousas non estivese lista: son as dúas metades da mesma
         pregunta e teñen que abrir xuntas. Pésanse, e por iso non se
         baixan ata que alguén acende a capa. */
      if (!alpi) pedir<Alpi>("alpi").then(setAlpi);
      if (!fala) pedir<Fala>("fala").then(setFala);
      setSecAberta(true);        // a escolla do concepto vive na folla
      return setFalaOn(true);
    }
    if (id === "viña") return setViñaOn(true);
    setCapasOn({ [id]: true });
  }, [cat, lindes, despoboacion, pobOn, riscoOn, capasOn, sendasOn,
      comunalOn, lumeOn, concentraOn, bateasOn, escolasOn, oficiosOn,
      camiños, viñaOn, falaOn, alpi, fala, demo, sendas, acenderRisco]);

  /* Quen di o que a capa acesa di.
     
     A obriga de citar non se cumpre cunha páxina de fontes ao final: unha
     fonte lida a tres pantallas da cousa que sostén é un adorno. Vai pegada
     ao mapa, e cambia coa capa. */
  /* Quen dá o que se está a ver: a capa acesa e mais o fondo.

     O fondo entra aquí e non no pé de MapLibre porque aquí pódese dicir
     só cando toca. Se está posta a lámina non se acredita nin o satélite
     nin o relevo, porque non se está a usar ningún dos dous. */
  const quenDaCapa = (() => {
    const q = lenda?.peza && fontes ? citar(fontes, lenda.peza) : [];
    const partes = q.map((f) => f.atribucion);
    if (relevo) partes.push(ATRIB_TERRARIUM);
    if (orto) partes.push(ATRIB_GIBS, ATRIB_PNOA);
    if (compara === "AMS_1956-1957") partes.push(ATRIB_VOO56);
    else if (compara === "fontan") partes.push(ATRIB_FONTAN);
    else if (compara) partes.push(ATRIB_IGN_HISTORICO);
    const únicas = [...new Set(partes)];
    if (!únicas.length) return "Arquivo NÓS · as fontes, no rexistro";
    return únicas.join(" · ");
  })();

  const pecharDetalle = useCallback(() => {
    if (escolla) pecharTarxeta();
    else if (fitoSel) setFitoSel(null);
    else setSecAberta(false);
  }, [escolla, fitoSel, pecharTarxeta]);

  /* O rótulo da época escollida, para o divisor e para o selo do modo
     enteiro: un rótulo fixo mentiría en todas as épocas menos nunha. */
  /* Pregar é unha resposta a un CLIC, non un estado derivado.
     Probeino derivado de «hai algunha capa acesa» e recibía a quen chega
     cunha lista dunha soa fila: ao entrar, e ao mudar de lente, xa hai
     unha capa acesa por defecto, así que a lista nacía pregada e non se
     vía que había debaixo. Prégase cando alguén preme unha capa, e
     desprégase ao apagala ou ao mudar de lente. */
  const premerCapa = useCallback((id: string) => {
    const estaba = capasDaLente.find((c) => c.id === id)?.acesa;
    acenderCapa(id);
    setCapasPregadas(!estaba);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [acenderCapa, capasDaLente]);

  /* A capa acesa, que é o que a ficha do panel conta. Sae da mesma lista
     que pinta a columna esquerda: dúas listas paralelas acabarían dicindo
     capas distintas. */
  const capaAcesa = capasDaLente.find((c) => c.acesa)?.id ?? null;
  const datosFicha: DatosFicha = {
    capas: cifras?.capas ?? null,
    patrimonio: cifras?.patrimonio,
    demo,
    camiños: camiñosKm,
    parroquias: cifras?.parroquias,
    concellos: Object.keys(st).length || undefined,
  };

  /* O rótulo do divisor. Nos anos nos que o PNOA non cubriu Galicia
     enteira dise alí mesmo: se non, quen mire unha zona sen voo pensa que
     falta unha imaxe nosa, e o que falta é o voo. */
  const epocaEscollida = epocas.find((e) => e.capa === compara);
  const etiquetaEpoca =
    compara === "fontan" ? "1845 · carta de Fontán"
      : compara === "AMS_1956-1957" ? "1956 · voo americano"
        : compara === "SIGPAC" ? "2003 · voo SIGPAC"
          : `${epocaEscollida?.ano ?? ""} · ortofoto PNOA`
            + ((epocaEscollida?.cobertura ?? 1) < 1 ? " · voo parcial" : "");

  /* As tarxetas que ensinan a pantalla.
   *
   * Cada unha SINALA a peza da que fala: o resto da pantalla esbórrase e a
   * peza queda nítida. «Na columna da esquerda» non lle di nada a quen
   * acaba de chegar e aínda non sabe cal é a columna da esquerda. O `sinal`
   * é un selector e mídese no momento de amosalo, así que se unha peza
   * cambia de sitio o foco vai detrás dela sen tocar nada aquí.
   *
   * ## O ton
   *
   * Directo e sen bromas. A versión anterior explicaba a busca cun exemplo
   * («Rosalía lévate a Santiago») e chamáballe «dado» ao botón do lugar ao
   * chou. Quen abre isto por primeira vez non quere que lle fagan graza:
   * quere saber que hai e como se chega. Cada tarxeta di **que fai** unha
   * peza e **onde está**, e nada máis.
   *
   * ## As cifras non se escriben
   *
   * Sáense de `conta.json` e de `epocas.json`, coma en todo o demais. A
   * versión anterior tiña «trescentos trece concellos» escrito a man na
   * primeira tarxeta, que é xusto o que esta casa non fai. */
  const nEpocas = epocas.length;
  /* Os dous últimos pasos non levan `sinal` a propósito: falan de cousas
     que aínda non están na pantalla na primeira visita (a ficha está
     baleira e a lingüeta só sae despois de pechala). Esborrar media
     pantalla para apuntar a un panel baleiro sinala menos ca non apuntar
     a nada. */
  const PASOS_COACH: { titulo: string; corpo: string; sinal?: string }[] = [
    { titulo: "Que é o Arquivo NÓS",
      corpo: "Un atlas da memoria territorial de Galicia. "
        + (cifras
          /* `glMil` e non `gl`: a norma omite o punto nos números de
             catro cifras, e «3785 parroquias» lese coma un ano seguido
             dunha palabra. É a mesma razón pola que existe ese
             formatador. */
          ? `${glMil(Object.keys(st).length)} concellos, `
            + `${glMil(cifras.parroquias)} parroquias e `
            + `${glMil(cifras.patrimonio.catalogado)} pezas de patrimonio, `
          : "")
        + "reunidos de fontes públicas e servidos nun só mapa. Cada dato "
        + "leva a fonte da que sae e pódese abrir.",
      sinal: ".ins-marca" },

    { titulo: "Preme calquera concello",
      corpo: "Ábrese a súa ficha á dereita: canta xente ten e canta tivo, "
        + "as súas parroquias, o patrimonio catalogado, quen naceu alí, os "
        + "incendios, o clima e as imaxes históricas. Cada bloque ten un "
        + "«de onde vén» que leva á fonte.",
      sinal: ".escena" },

    { titulo: "As sete lentes",
      corpo: "A mesma terra mirada de sete maneiras: A Nosa Terra, Os "
        + "Destacados, A Nosa Historia, Cultura, Gastronomía, Lendas e A "
        + "Nosa Xente. Cambiar de lente cambia o que se pinta no mapa e o "
        + "panel que o acompaña. Ábrense premendo aquí.",
      sinal: ".ins-lente-actual" },

    { titulo: "As capas de cada lente",
      corpo: "Dentro da lente hai capas, e cada unha di cantos elementos "
        + "trae antes de acendela. Ao acender unha, o mapa píntase e "
        + "aparece a lenda co que significa cada cor ou cada tamaño. Pódense "
        + "acender varias á vez.",
      /* `.ins-baixo` primeiro: no teléfono as capas viven nunha folla e o
         que hai que deixar nítido é a folla enteira, coa súa cabeceira e a
         súa grella. No escritorio esa envoltura é `display: contents` e
         non ten caixa, así que alí colle a seguinte. */
      sinal: ".ins-baixo, .ins-capas, .ins-capas-pregada" },

    /* O texto non di onde está o carril nin nomea o zoom. Dicía «abaixo á
       dereita» e «ao lado están o zoom e o botón que devolve o norte», e
       no teléfono as dúas cousas son falsas desde a ronda 26: o carril
       está no medio da beira dereita e os botóns de máis e menos non
       existen, porque alí para iso está beliscar. Un titorial que describe
       unha pantalla que non é a que se está a ver fai máis dano ca non
       telo. */
    { titulo: "O fondo do mapa",
      corpo: "Tres fondos, no carril da dereita. Lámina é o país en grises "
        + "e é o que mellor deixa ver os datos. Satélite é a ortofoto do "
        + "PNOA. Relevo engade o sombreado das serras e as rías.",
      sinal: ".ins-fondo" },

    { titulo: "Viaxar no tempo",
      corpo: "O mapa de hoxe pódese comparar coa carta de Fontán de 1845, o "
        + "primeiro mapa científico de Galicia; co voo americano de 1956, "
        + "anterior á concentración parcelaria; e coas ortofotos do PNOA"
        + (nEpocas ? ` de ${nEpocas} anos distintos` : "") + ". "
        + "Escóllese neste botón.",
      sinal: ".ins-mapa" },

    { titulo: "Dividida ou enteira",
      corpo: "A comparación ten dous modos. Dividida deixa hoxe a un lado e "
        + "a época ao outro, cun divisor que se arrastra co rato ou coas "
        + "frechas do teclado; os dous lados van sempre no mesmo encadre. "
        + "O mesmo sitio pon a época enriba do mapa enteiro.",
      sinal: ".ins-mapa" },

    { titulo: "Buscar",
      corpo: "A caixa de arriba busca concellos, parroquias, aldeas e "
        + "persoas. Con tres letras abonda. Ao escoller un resultado, o "
        + "mapa vai a el e ábrese a súa ficha. Tamén se abre con Ctrl e K.",
      sinal: ".ins-busca" },

    { titulo: "De onde sae cada dato",
      corpo: "A liña de abaixo á esquerda nomea as fontes do que se está a "
        + "ver, e ao premela ábrese o rexistro completo: cada fonte coa súa "
        + "licenza, a data da colleita e a ligazón ao orixinal. O interrogante "
        + "de arriba á dereita volve amosar esta explicación.",
      sinal: ".ins-escala" },

    { titulo: "Cada concello ten a súa páxina",
      corpo: "Ao pé da ficha hai unha ligazón á páxina do concello. É unha "
        + "páxina propia, con enderezo estable, que se pode gardar ou "
        + "mandar, e que di o mesmo que a ficha en texto." },

    { titulo: "O que non sabemos tamén se di",
      corpo: "Cada ficha distingue tres cousas: o que hai, o que se buscou "
        + "e non existe, e o que aínda non se mirou. Os xacementos "
        + "arqueolóxicos gárdanse sen coordenada para non facilitar o "
        + "espolio, e as datas discutidas van marcadas coa razón ao lado." },
  ];

  return (
    // A categoría vai na raíz porque hai capas do mapa que cambian de cor
    // con ela.
    <main className={`atlas cat-${cat}${inquilino ? " recollido" : ""}`
      + (swipe ? " comparando" : "")}
      style={{
        // No modo «o mesmo sitio» o corte vai a cero: a época cobre todo.
        "--corte": swipe && modoCompara === "enteiro" ? "0%" : `${swipeX}%`,
      } as React.CSSProperties}>
      <h1 className="so-lectores">ARQUIVO NÓS, atlas de Galicia</h1>

      {/* ── Arriba á esquerda: a marca, a lente acesa e as súas capas ──
          Unha fila (ARQUIVO NÓS + lente na súa cor + tres raias) e debaixo
          as capas da lente coa súa lenda. A lista de lentes déitase por
          riba das capas mentres está aberta. */}
      <Marca activa={cat}
        aberto={lentesAbertas}
        /* A marca é o botón de casa: devolve todo ao estado de entrada,
           que é o que fai calquera logo dunha web. */
        onCasa={() => {
          void irA("terra");
          setSecAberta(false);
          setLentesAbertas(false);
          setCompara(null);
          setBase("vector"); setOrto(false); setRelevo(false);
          setEvidencia(null); setRexistroAberto(false);
          setPerdidoAberto(false);
          setBuscaAberta(false); setSalaIdx(null);
          if (escolla) pecharTarxeta();
          // volver á casa pecha todo o que aparta o mapa, así que a
          // marxe de destino é a de repouso, sen oco ningún.
          else encadrar(mapa.current, CADRO, marxe(), reducido ? 0 : 1200);
        }}
        onAbrir={() => setLentesAbertas((v) => !v)}
        lentes={CATEGORIAS.map((c) => ({
          id: c.id, nome: c.nome,
          cor: `var(--lente-${c.id}-forte)`,
        }))}
        onLente={(id) => {
          irA(id as Categoria); setSecAberta(true); setLentesAbertas(false);
        }}>
        <Capas lente={CATEGORIAS.find((c) => c.id === cat)?.nome ?? ""}
          capas={capasDaLente} onCapa={premerCapa}
          /* Coa capa acesa a lista prégase soa: a lenda que a explica adoita
             ser longa e deixaba a columna das capas espremida nunha fila.
             Despregar apaga a capa, que é o que un espera de volver á
             lista: volver ao punto de partida. */
          /* No teléfono a lista NON se prega: as capas van nunha fila
             que rola de lado e xa caben todas, así que pregala só
             obrigaría a dous toques para cambiar de capa. */
          pregada={capasPregadas && !movil}
          onDespregar={() => {
            const acesa = capasDaLente.find((c) => c.acesa);
            setCapasPregadas(false);
            if (acesa) acenderCapa(acesa.id);   // apágaa
          }} />
        {/* A lenda vai debaixo das capas: explícase xusto onde se acende. */}
        <LendaMapa lenda={lendaVista}
          fontes={lendaVista ? citar(fontes, lendaVista.peza) : []}
          /* Ao abrir a lenda préganse as capas: son as dúas cousas que
             viven nesta columna, e abertas as dúas non collen. A lista
             volve cando se pecha. */
          aberta={lendaAberta}
          onAbrir={(v) => { setLendaAberta(v); if (v) setCapasPregadas(true); }}
          escollida={camiñoSo} onEscoller={setCamiñoSo} />
      </Marca>

      {/* ── Arriba á dereita: as utilidades ───────────────────────────── */}
      <Utilidades
        apartado={!!inquilino || !!evidencia}
        onBusca={() => setBuscaAberta(true)}
        /* O dado estaba MORTO ao arrincar, e por iso non se sabía para
           que valía: tiraba de `destaques`, que só se baixa despois de
           premer nun concello. Quen acababa de entrar premíao e non
           pasaba nada. Agora, se a roleta aínda non chegou, escóllese un
           concello calquera dos 313 que xa están cargados: o botón fai o
           que promete desde o primeiro segundo. */
        onSorte={() => {
          const roleta = destaques?.roleta ?? [];
          const onde = roleta.length
            ? roleta[Math.floor(Math.random() * roleta.length)]
            : (() => {
                const ines = Object.keys(st);
                return ines.length
                  ? ines[Math.floor(Math.random() * ines.length)] : null;
              })();
          if (onde) escoller(onde);
        }}
        onAxuda={() => setCoach(0)}
        onQuen={() => setQuenAberto(true)} />

      {/* ── Abaixo á dereita: os controis do mapa ───────────────────────
          Un só botón goberna o que o mapa amosa: o fondo e a época coa que
          se compara. Eran dous controis e era a mesma decisión partida. */}
      <Controis
        onZoom={(d) => mapa.current?.[d > 0 ? "zoomIn" : "zoomOut"]()}
        apartado={!!inquilino || !!evidencia}
        onNorte={() => encadrar(mapa.current, CADRO,
          { ...marxe(), right: marxe().right + ocoDereita },
          reducido ? 0 : 1200)}
        fondo={{
          activo: base,
          opcions: [
            { id: "vector", nome: "lámina", nota: "o país en grises, para os datos" },
            { id: "satelite", nome: "satélite", nota: "a ortofoto do PNOA" },
            { id: "relevo", nome: "relevo", nota: "as serras e as rías, sombreadas" },
          ],
          onEscoller: (b) => {
            setBase(b);
            // Só o satélite acende a ortofoto: o relevo é sombreado sobre
            // a lámina, non a foto aérea con outro nome.
            setOrto(b === "satelite");
            setRelevo(b === "relevo");
          },
        }}
        compara={{
          activa: compara,
          modo: modoCompara,
          onModo: setModoCompara,
          destacadas: [
            { id: "fontan", ano: "1845", nome: "Carta de Fontán",
              nota: "o primeiro mapa científico de Galicia, debuxado" },
            ...epocas.filter((e) => !e.capa.startsWith("PNOA")).map((e) => ({
              id: e.capa, ano: String(e.ano),
              nome: e.capa === "AMS_1956-1957" ? "Voo americano" : e.etiqueta,
              nota: e.capa === "AMS_1956-1957"
                ? "antes da concentración parcelaria, coas aldeas cheas"
                : "a primeira ortofoto dixital completa",
            })),
          ],
          anos: epocas.filter((e) => e.capa.startsWith("PNOA")).map((e) => ({
            id: e.capa, ano: String(e.ano),
            nota: e.cobertura < 1
              ? `PNOA ${e.ano} · voo parcial: aquel ano non se voou Galicia enteira`
              : `PNOA ${e.ano}`,
          })),
          onEscoller: (id) => {
            setCompara(id);
            // Comparar esixe ter a foto de hoxe debaixo. Se non hai
            // ortofoto, acéndese: pedir a comparación e non ver nada é
            // peor ca non ter o botón.
            if (id) { setOrto(true); setBase("satelite"); }
          },
        }} />

      {/* ── A escena ────────────────────────────────────────────────────
          O mapa e o que o mapa mesmo precisa. O detalle ponse enriba e non
          o encolle: o que se move é o centro. */}
      <div className="escena">
        <div className="mapa" ref={contedor} />
        {/* O voo de 1956, no seu propio lenzo para poder recortalo. */}
        <div className="mapa-1956" ref={contedor56} aria-hidden="true" />

        {/* O deslizador «O mesmo sitio» morreu: ver
            outra época no mesmo encadre é agora un MODO da comparación,
            escollido na folla de viaxar no tempo. */}

        {/* O punto premido: unha etiqueta, non unha ficha baleira. */}
        <EtiquetaPunto punto={punto} onPechar={() => setPunto(null)}
          onFonte={() => setEvidencia(
            cat === "destacados" ? "retratos"
              : cat === "lendas" ? "lendas"
                : cat === "xente" ? "persoas" : "patrimonio")} />

        {/* O divisor. Vai dentro da escena porque recorta o mapa. Só sae
            no modo dividido: co mapa enteiro cuberto pola época non hai
            nada que arrastrar, e o que se ve dise cun selo. */}
        <Divisor x={swipeX} onX={setSwipeX}
          aceso={swipe && modoCompara === "dividida"}
          etiqueta={etiquetaEpoca} />
        {swipe && modoCompara === "enteiro" && (
          <span className="ins-epoca-selo">{etiquetaEpoca}</span>
        )}

        <div className="cartela" ref={cartela}><div className="n" /><div className="s" /></div>

        {/* A barra do tempo morreu: no seu sitio vai
            un cadro co ano e o feito escollido. A navegación pola historia
            é a lista de épocas do panel; o cadro é o rótulo do que o mapa
            está a amosar, e vaise co feito. */}
        {cat === "historia" && fitoSel && (
          <aside className="cadro-fito" aria-live="polite">
            <b className="cadro-ano">{tramo(fitoSel.ano, fitoSel.ata)}</b>
            <span className="cadro-feito">{fitoSel.titulo}</span>
          </aside>
        )}
      </div>

      {/* A lingüeta que devolve a folla pechada. Pechala era unha porta
          dun só sentido: para volver había que adiviñar que se abría
          cambiando de lente. Só sae coa folla pechada, e só cando hai
          algo que reabrir (a sección da lente sempre o é). */}
      {!inquilino && (
        <Lingueta titulo={CATEGORIAS.find((c) => c.id === cat)?.nome ?? "A sección"}
          onAbrir={() => setSecAberta(true)} />
      )}

      {/* ── O detalle ───────────────────────────────────────────────────
          Un inquilino. Nunca dous. */}
      <Dossier aberto={!!inquilino} titulo={tituloDetalle} onPechar={pecharDetalle}>
        {inquilino === "lugar" && dat && (
          <TarxetaConcello ine={escolla!} dat={dat} serie={serie}
            onEvidencia={setEvidencia}
            cobertura={cobertura} baleiras={baleiras} veciñal={veciñal}
            emigra={emigra} escolas={escolas}
            estado={estadoPat}
            destaque={(escolla && destaques?.por_concello?.[escolla]) || null}
            retratos={(escolla && retratos?.por_concello?.[escolla]?.pezas) || null}
            fitos={(escolla && historiaAquí?.[escolla]) || null}
            montes={montes} concentra={concentra} bateas={bateas}
            orto={orto} onOrto={() => setOrto((v) => !v)} onVoltar={pecharTarxeta}
            parroquiaSel={parroquiaSel}
            onParroquia={(uri, cadro) => {
              setParroquiaSel(uri);
              // O mapa non salta ao centro: encaixa o cadro da parroquia
              // deixando sitio para o detalle, que se non tapa xusto o que
              // se acaba de acender. O marco calcúlase contra o lenzo e non
              // se escribe fixo: estaba en 540 px nunha xanela de 360, e
              // MapLibre non pode resolver un marco máis ancho ca o mapa,
              // así que avisaba por consola e non facía nada.
              if (uri && cadro && mapa.current) {
                const lenzo = mapa.current.getCanvas();
                const ancho = lenzo.clientWidth, alto = lenzo.clientHeight;
                const marco = ancho >= 860
                  ? { top: 40, bottom: 40, left: 60, right: 470 }
                  : { top: 40, bottom: Math.round(alto * .64), left: 24, right: 24 };
                encadrar(mapa.current,
                  [[cadro[0], cadro[1]], [cadro[2], cadro[3]]],
                  marco, reducido ? 0 : 900, 13);
              }
            }} />
        )}

        {/* A tarxeta dun suceso: o que pasou, por que importa, onde. */}
        {inquilino === "fito" && fitoSel && (
          <div className="panel">
            <PanelFito fito={fitoSel} onVoltar={() => setFitoSel(null)} />
          </div>
        )}

        {/* Os inquilinos de sección van dentro dun `.panel` porque hai
            cincuenta regras colgadas dese nome. Xa non coloca nada: iso
            faino o armazón. Só sostén os estilos de dentro. */}
        <div className="panel" hidden={inquilino !== "seccion"}>
        {/* ── A Nosa Terra ──────────────────────────────────────────────
            As capas do mapa eran sete botóns flotando arriba á dereita e as
            tres cifras eran tres tarxetas apiladas abaixo á esquerda, que se
            vían unhas a través doutras. Son a mesma cousa: o que acende unha
            capa e o que esa capa resulta ser. Aquí van xuntos, e a cifra sae
            debaixo do botón que a produce. */}
        {inquilino === "seccion" && cat === "terra" && (
          <>
            <PanelTerra capa={capaAcesa} datos={datosFicha}
              onEvidencia={setEvidencia} folla={fontes} />

            {despoboacion && demo && (
              <div className="cifras">
                <p className="micro">O país que se moveu</p>
                {/* «están no seu teito» dicía o que non conta: eses 42 son
                    os que andan a menos do 2 % do seu máximo. No teito
                    mesmo, en 2021, hai 31. */}
                <p className="titular">De {demo.concellos} concellos con serie longa,
                  <b> {demo.perden}</b> perderon máis do 8 % do seu máximo. Só
                  <b> {demo.manteñen}</b> andan preto del.</p>
                <div className="escada">
                  {Object.entries(demo.picos_por_ano).map(([a, n]) => (
                    <div key={a} className="barra-ano"
                      title={`${n} concellos tocaron teito en ${a}`}>
                      <i style={{ height: `${Math.min(100, n * 1.7)}%` }} />
                      <span>{a.slice(2)}</span>
                    </div>
                  ))}
                </div>
                {/* O cume lese do dato, non se escribe: se algún día a
                    serie cambia, o rótulo cámbiao ela. */}
                <p className="pe-cifra">Ano no que cada concello tocou o seu máximo.
                  O cume é <b>{cumeDosPicos[0]}</b>, con {cumeDosPicos[1]}.</p>
                {/* Nin «Galicia enteira» nin «desde 1960». A serie é a suma
                    dos concellos de hoxe con serie longa, así que nos anos
                    vellos fáltanlle os que despois se extinguiron por
                    anexión; e o teito da serie non é 1960 senón 1981, que
                    é o que devolve o propio dato. */}
                {/* E o punto de partida é o primeiro que se contou, non o
                    primeiro da serie: 1842 contou fogares e multiplicou por
                    un coeficiente, así que «pasaron de X a Y» collía como X
                    unha cifra que ninguén contou. */}
                {(() => {
                  const est = demo.estimados ?? [];
                  const dende = demo.galicia.find((p) => !est.includes(p[0]))
                    ?? demo.galicia[0];
                  return (
                    <p className="titular" style={{ marginTop: 10 }}>Sumados, pasaron de
                      <b> {dende[1].toLocaleString("gl-ES")}</b> en {dende[0]} a
                      <b> {demo.galicia[demo.galicia.length - 1][1].toLocaleString("gl-ES")}</b> hoxe,
                      co teito en <b>{teitoDaSerie[0]}</b>. A xente non desapareceu: mudouse.</p>
                  );
                })()}
              </div>
            )}

            {capasOn.eolico && capasConta && (
              <div className="cifras">
                <p className="micro">O país que xira</p>
                <p className="titular">
                  <b>{gl(capasConta.capas.eolico ?? 0)}</b> aeroxeradores
                  xiran hoxe en Galicia. Outros
                  <b> {gl(capasConta.capas.eolico_tram ?? 0)}</b> están
                  en tramitación, e por iso van noutra cor: aínda non están decididos.</p>
                <p className="pe-cifra">Rexistro de instalacións eólicas de Galicia. Non
                  se contan aquí as torres de medición nin as subestacións, que si
                  figuran na capa de orixe.</p>
              </div>
            )}

            {sendasOn && sendas && (
              <div className="cifras">
                <p className="micro">O país que se anda</p>
                <p className="titular"><b>{sendas.n}</b> etapas oficiais que suman
                  <b> {sendas.km.toLocaleString("gl-ES")} km</b>. Pasa por riba de
                  calquera para ver canto mide e canto sobe.</p>
                <p className="pe-cifra">Itinerarios de interese paisaxístico da Xunta.</p>
              </div>
            )}
          </>
        )}

        {inquilino === "seccion" && cat === "destacados" && (
          <PanelDestacados dat={destacados}
            /* Premer un lugar da lista leva o mapa ata el e abre a súa ficha,
               que é o mesmo que premelo no mapa: dous camiños ao mesmo sitio
               e non dúas cousas distintas. */
            onLugar={(x) => {
              /* A familia do lugar acéndese: sen isto o anel voaba ata un
                 sitio onde non había punto ningún, porque a súa clase
                 estaba apagada. */
              setDestOn({ [x.fam]: true });
              mapa.current?.flyTo({ center: [x.lon, x.lat], zoom: 14,
                duration: reducido ? 0 : 1400 });
              setPunto({ n: x.n, s: [x.dec, x.clase].filter(Boolean).join(" · "),
                capa: "Os Destacados",
                lonlat: [x.lon, x.lat],
                cor: DESTACADOS[x.fam]?.cor ?? DESTACADOS.declarado.cor });
            }} />
        )}

        {inquilino === "seccion" && cat === "historia" && (
          <PanelHistoria mapas={mapas} ano={ano}
            fitos={historia ?? FITOS.map((f) => ({ ano: f[0], titulo: f[1] }))}
            onFontan={() => {
              // A carta de Fontán co mesmo trato que o voo americano: o
              // divisor, coa foto de hoxe debaixo.
              setCompara("fontan");
              setOrto(true); setBase("satelite");
            }}
            onFito={abrirFito}
            onMapa={setSalaIdx}
            />
        )}

        {inquilino === "seccion" && cat === "cultura" && (
          <PanelCultura cifras={cifras} folla={fontes}
            capa={capaAcesa} datos={datosFicha} onEvidencia={setEvidencia}
            fala={fala} onFala={async () => setFala(await pedir<Fala>("fala"))}
            alpi={alpi} onAlpi={async () => setAlpi(await pedir<Alpi>("alpi"))}
            concepto={concepto}
            /* Acender un concepto apaga o patrimonio e mais os camiños. Non é
               por gusto: son catorce mil puntos laranxas e cincuenta e tres
               da fala, e enriba dos primeiros os segundos non se ven. Dous
               mapas á vez non son dous mapas, son ningún. */
            onConcepto={(c) => {
              setConcepto(c);
              if (c) { setCapasOn({}); setCamiños(false); }
            }}
            formas={formasDo(alpi?.conceptos.find((c) => c.c === concepto) ?? null)} />
        )}

        {inquilino === "seccion" && cat === "gastro" && (
          <PanelGastro st={st} viña={viña} viñaOn={viñaOn}
            onViña={() => acenderCapa("viña")}
            lonxasOn={!!capasOn.lonxas} onLonxas={() => acenderCapa("lonxas")}
            dopSel={dopSel} onDop={acenderDop} cifras={cifras}
            tipos={gastroTipos} pais={gastroPais} mar={gastroMar} />
        )}

        {inquilino === "seccion" && cat === "lendas" && (
          <PanelLendas lendas={lendas} seres={seres}
            activo={
              (serSel && seres.find((s) => s.id === serSel))
              || seres.find((s) => s.clases.some((c) => lendasOn[c]))
              || null
            }
            onSer={(s) => {
              /* Escoller un ser no panel acende os seus topónimos se os
                 ten; se non os ten (a Compaña non deixa topónimo), o mapa
                 apágase e queda o relato, que é o honesto. */
              setSerSel(s.id);
              setLendasOn(s.clases.length ? { [s.clases[0]]: true } : {});
            }} />
        )}

        {inquilino === "seccion" && cat === "xente" && (
          <PanelXente persoas={persoas} cifras={cifras}
            onPersoa={escollerPersoa} />
        )}
        </div>
      </Dossier>

      {/* A folla de fontes pídese ao abrir «quen fai isto»: o
          agradecemento nomea a quen sostén cada dato, e a lista sae dela e
          non dunha copia escrita a man que envellecería. */}
      <Quen aberto={quenAberto} onPechar={() => setQuenAberto(false)}
        fontes={fontes?.fontes ?? []} cifras={cifras} />

      {/* O coach, unha vez. */}
      {coach >= 0 && (
        <Coach paso={coach} total={PASOS_COACH.length}
          titulo={PASOS_COACH[coach].titulo} corpo={PASOS_COACH[coach].corpo}
          /* O mesmo selector co que se esborra o resto: a tarxeta úsao
             para apartarse da peza en vez de plantarse enriba dela. */
          sinal={PASOS_COACH[coach].sinal}
          onSeguinte={() => setCoach((v) => Math.min(v + 1, PASOS_COACH.length - 1))}
          onAtras={() => setCoach((v) => Math.max(v - 1, 0))}
          onPechar={despedirCoach} />
      )}

      {/* ── De onde vén ────────────────────────────────────────────────
          De calquera afirmación á súa fonte nun clic. O proxecto leva isto
          escrito desde o primeiro día e cumpríase a medias: había 36 fontes
          e 46 pezas que as citan, e ningún dos dezasete bloques da ficha
          dicía cal era a súa. */}
      <Evidencia peza={evidencia} onPechar={() => setEvidencia(null)}
        fontes={evidencia && fontes ? citar(fontes, evidencia) : null} />

      {/* ── Abaixo á esquerda: escala e atribución ─────────────────────
          O pé de R2 desaparece: das súas tres cousas, o reconto sobe ao
          contador da marca, a lenda pasa ao panel de capas (que é onde se
          acende cada cor) e a atribución queda aquí, que é onde a pon o
          handoff e onde non tapa nada. */}
      <Escala metros={escala?.m ?? null} ancho={escala?.px ?? 0}
        atribucion={quenDaCapa}
        onFontes={() => setRexistroAberto(true)} />

      {/* Todo cambia sen recargar a páxina, así que quen non ve a pantalla
          non se entera de nada: escoller un concello, cambiar de sección ou
          premer un punto non producían unha soa palabra. Aquí escríbese o
          que acaba de pasar. */}
      <p className="so-lectores" role="status" aria-live="polite">{aviso}</p>

      {/* `inert` mentres está pechado: se non, o campo e os resultados
          seguen na orde de tabulación aínda que non se vexan, e quen navega
          co teclado atópase escribindo nun diálogo invisible. */}
      <div className={`veo-busca${buscaAberta ? " vivo" : ""}`} role="dialog"
        aria-modal={buscaAberta} aria-label="Buscar un lugar en Galicia"
        inert={!buscaAberta}
        onMouseDown={(e) => { if (e.target === e.currentTarget) setBuscaAberta(false); }}>
        <div className="caixa-busca">
          <div className="cab">
            <Lupa />
            <input ref={campoBusca} value={q}
              placeholder="Un concello, unha parroquia, unha aldea, unha persoa"
              aria-label="Buscar un lugar ou unha persoa"
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && froitos[0]) {
                  setBuscaAberta(false);
                  if (froitos[0][2] === "x") escollerPersoa(+froitos[0][1]);
                  else escoller(froitos[0][1]);
                }
              }} />
          </div>
          <div className="froitos" role="listbox">
            {froitos.map((f, i) => {
              const ei = chan(f[0]).indexOf(chan(q));
              return (
                <button key={f[1] + i} className="froito" role="option" aria-selected={false}
                  onClick={() => {
                    setBuscaAberta(false);
                    if (f[2] === "x") escollerPersoa(+f[1]);
                    else escoller(f[1]);
                  }}>
                  <span className="n">
                    {ei >= 0 ? (<>{f[0].slice(0, ei)}<b>{f[0].slice(ei, ei + q.length)}</b>
                      {f[0].slice(ei + q.length)}</>) : f[0]}
                  </span>
                  <span className="c">{f[2] === "c"
                    ? st[f[1]]?.pr
                    : f[2] === "x"
                      ? `persoa · ${persoas[+f[1]]?.[3] ?? ""}`
                      : `${f[2] === "a" ? "aldea · " : ""}${st[f[1]]?.n ?? ""}`}</span>
                </button>
              );
            })}
            {q.length >= 2 && !froitos.length &&
              <div className="grupo micro">Nada con ese nome. Proba sen artigo.</div>}
          </div>
        </div>
      </div>

      {/* As catro superficies grandes. Son documentos e non detalles, así que
          se abren a pantalla completa por riba de todo e nunca se solapan. */}
      <OQueXaNonEsta dat={perdido} aberta={perdidoAberto}
        onPechar={() => setPerdidoAberto(false)} />
      <ORexistro dat={rexistro} aberta={rexistroAberto}
        onPechar={() => setRexistroAberto(false)} />
      <FollaDeFontes folla={fontes} aberta={follaAberta}
        onPechar={() => setFollaAberta(false)} />

      {salaIdx !== null && mapas[salaIdx] && (
        <SalaMapas mapas={mapas} idx={salaIdx} onIdx={setSalaIdx}
          onPechar={() => setSalaIdx(null)} />
      )}
    </main>
  );
}

/* ══════════════════════════════════════════════════════════════════════ */

/**
 * A folla de fontes enteira: que se ve, quen o di e con que licenza.
 *
 * Non é unha páxina legal ao pé, que é onde adoitan ir estas cousas para
 * que non as lea ninguén. Vai ordenada polo que se ve na pantalla, non pola
 * fonte, porque a pregunta que a xente fai non é «que licenza ten o IDEG»
 * senón «e isto que estou vendo, de onde saíu».
 */
function FollaDeFontes({ folla, aberta, onPechar }: {
  folla: FollaFontes | null; aberta: boolean; onPechar: () => void;
}) {
  const porOnde = new Map<string, [string, { que: string; fontes: string[] }][]>();
  for (const [k, p] of Object.entries(folla?.pezas ?? {})) {
    if (!porOnde.has(p.onde)) porOnde.set(p.onde, []);
    porOnde.get(p.onde)!.push([k, p]);
  }
  const por = new Map((folla?.fontes ?? []).map((f) => [f.id, f]));
  return (
    <div className={`veo-fontes${aberta ? " vivo" : ""}`} role="dialog"
      aria-modal={aberta} aria-label="As fontes do atlas" inert={!aberta}
      onMouseDown={(e) => { if (e.target === e.currentTarget) onPechar(); }}>
      <div className="caixa-fontes">
        <button className="peche" aria-label="Pechar" onClick={onPechar}>×</button>
        <h2>De onde sae cada cousa</h2>
        <p className="folla-nota">{folla?.nota}</p>
        {[...porOnde.entries()].map(([onde, pezas]) => (
          <section key={onde}>
            <h3>{onde}</h3>
            <ul className="folla-pezas">
              {pezas.map(([k, p]) => (
                <li key={k}>
                  <span className="que">{p.que}</span>
                  <span className="quen">
                    {p.fontes.map((id, i) => {
                      const f = por.get(id);
                      if (!f) return null;
                      return (
                        <span key={id}>
                          {i > 0 && " · "}
                          {f.url
                            ? <a href={f.url} target="_blank" rel="noreferrer">{f.autoridade || f.nome}</a>
                            : (f.autoridade || f.nome)}
                        </span>
                      );
                    })}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        ))}
        <section>
          <h3>As licenzas</h3>
          <ul className="folla-licenzas">
            {(folla?.fontes ?? []).map((f) => (
              <li key={f.id}>
                <b>{f.nome}</b>
                <span className="lic">{f.licenza}</span>
                <span className="atr">{f.atribucion}</span>
                {f.aviso && <span className="aviso-fonte">{f.aviso}</span>}
                {f.termos && (
                  <a href={f.termos} target="_blank" rel="noreferrer">termos</a>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════ */

/** A gris da poboación: log10 entre 2,3 (200 veciños) e 5,5 (300.000),
 *  entre o claro e a tinta. Está aquí, nun sitio só, porque a pinta o mapa
 *  e a di a lenda, e se cada un levase a súa fórmula acabarían dicindo
 *  cousas distintas. */
function grisPob(v: number): string {
  const k = Math.max(0, Math.min(1, (Math.log10(v) - 2.3) / 3.2));
  const luz = Math.round(238 - k * 168);
  return `rgb(${luz},${luz},${luz})`;
}

/** Do azul de quen aguanta ao óxido de quen se baleirou. A táboa vive en
 *  `PERDA_ESCALA`, que é a mesma que le a lenda. */
function corDaPerda(p: number): string {
  return (PERDA_ESCALA.find((x) => p <= x.ata) ?? PERDA_ESCALA[PERDA_ESCALA.length - 1]).cor;
}

function Lupa() {
  return (
    <svg width={15} height={15} viewBox="0 0 15 15" fill="none" aria-hidden="true"
      style={{ color: "#7c93a6", flex: "0 0 auto" }}>
      <circle cx="6.2" cy="6.2" r="4.6" stroke="currentColor" strokeWidth={1.6} />
      <path d="M9.8 9.8 L13.6 13.6" stroke="currentColor" strokeWidth={1.6} strokeLinecap="round" />
    </svg>
  );
}

/* A silueta como logo morreu: o logo é agora un debuxo a man (o mapa de
   Galicia feito cabeleira dunha cara con lentes) en public/simbolos. */
