/**
 * As figuras da tarxeta do concello.
 *
 * SVG a man e sen librería. Non é purismo: unha librería de gráficas trae
 * catrocentos kilobytes e un aspecto que non é o desta casa, e aquí non se
 * precisan eixes configurables nin vinte tipos de gráfico. Precísanse cinco
 * formas, todas coa mesma tipografía e as mesmas cores ca o resto.
 *
 * Tres regras comúns a todas:
 *
 * 1. **Cada figura ten un texto alternativo que se pode ler en voz alta.**
 *    Unha gráfica que só existe como debuxo déixalle fóra a quen non a ve.
 * 2. **Ningunha empeza o eixe fóra do cero** se representa cantidades. Cortar
 *    o eixe fai que unha subida do dous por cento pareza un despegue.
 * 3. **Números tabulares** en todo o que sexan cifras, para que as columnas
 *    non bailen.
 */

/**
 * As cores das figuras, nun sitio só.
 *
 * Estaban repartidas entre este ficheiro e once atributos `cor="#..."` do
 * compoñente do atlas, así que a mesma raia tiña sete cores segundo quen a
 * debuxase, e o ferruxe do patrimonio e o ferruxe do lume eran o mesmo ton
 * significando cousas distintas na mesma tarxeta.
 *
 * Aquí van as sete que se usan, cada unha co que quere dicir. Se fai falla
 * unha oitava, engádese aquí e non no sitio onde se debuxa.
 */
export const TINTA = {
  /** Poboación e series de tempo: o celeste da bandeira. */
  serie: "#3b98d8",
  /** O punto de hoxe, o remate, o que manda. */
  agora: "#165c88",
  /** O máximo histórico, o teito, o que xa non volveu. */
  cume: "#c9a03c",
  /** O que se conserva: patrimonio, pezas, arquivo. */
  garda: "#c87030",
  /** O que arde. Nunca se usa para outra cousa. */
  lume: "#bb3d24",
  /** O que vive: natureza, árbores, observacións. */
  vivo: "#2e8f7c",
  /** O papel: boletíns, disposicións, o que quedou escrito. */
  papel: "#5f7488",
  /** As persoas. */
  xente: "#507898",
} as const;

const CELESTE = TINTA.serie;
const PROFUNDO = TINTA.agora;
const OURO = TINTA.cume;
const OXIDO = TINTA.garda;

const gl = (n: number) => n.toLocaleString("gl-ES");
/** Un decimal, coa coma que se usa en galego e non co punto inglés. */
const dec = (n: number, d = 1) =>
  n.toLocaleString("gl-ES", { minimumFractionDigits: d, maximumFractionDigits: d });

/* ─────────────────────────────────────────────────────────────────────────
   1. A curva longa da poboación
   ───────────────────────────────────────────────────────────────────────── */

/**
 * A serie censal de 1842 a 2021, co máximo sinalado.
 *
 * É a figura que máis se mira, porque nun país que se baleirou a forma da
 * curva é a historia enteira: cando se encheu, cando tocou teito e canto
 * levou perdido desde entón.
 */
export function CurvaPoboacion({ serie, pico, hoxe, padron, estimados = [],
  alteracions = [], grande = false }: {
  serie: [number, number][];
  pico?: [number, number];
  hoxe?: [number, number];
  /** O padrón, ano a ano. Os censos rematan en 2021 e el chega a 2025. */
  padron?: [number, number][];
  /** Os anos que non se contaron. Hoxe é 1842: aquel censo contou fogares
   *  e a poboación saíu de multiplicar por un coeficiente provincial.
   *  Debúxanse, porque a forma da curva é o que se vén ver aquí, pero
   *  debúxanse marcados: se se pintan igual có resto, o primeiro punto
   *  parece un reconto e non o é. */
  estimados?: number[];
  /** Os anos nos que o termo municipal mudou. Márcanse na curva porque un
   *  chanzo por anexión e un chanzo por natalidade debúxanse igual. */
  alteracions?: { ano: number; texto: string }[];
  /** A curva de GALICIA enteira, que non é un adorno ao pé dunha cifra
   *  senón a cousa que se vén ver: máis alta e cos valores rotulados. A
   *  do concello segue igual. */
  grande?: boolean;
}) {
  if (serie.length < 2) return null;
  const W = 340, H = grande ? 168 : 92, M = 6;
  // A cola do padrón é o que faltaba. Escribíase no ficheiro desde o
  // principio e non se debuxaba en ningures: a curva remataba en 2021 e a
  // cifra grande de arriba dicía 2025, sen que nada unise as dúas cousas.
  // Vai en trazo fino porque non é a mesma medida: o censo cóntase e o
  // padrón declárase.
  const cola = (padron ?? []).filter(([a]) => a > serie[serie.length - 1][0]);
  const a0 = serie[0][0];
  const a1 = cola.length ? cola[cola.length - 1][0] : serie[serie.length - 1][0];
  const vmax = Math.max(...serie.map((p) => p[1]), ...cola.map((p) => p[1]));
  const X = (a: number) => M + ((a - a0) / (a1 - a0)) * (W - M * 2);
  const Y = (v: number) => H - 18 - (v / vmax) * (H - (grande ? 40 : 30));
  const pts = serie.map(([a, v]) => `${X(a).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");
  /* O tramo estimado píntase a parte, en trazo cortado. Só cabe ao
     principio da serie, que é onde está 1842: se algún día houbese un ano
     estimado polo medio, isto pintaríao ata el, que segue sendo certo pero
     sería máis do que fai falla. */
  const ceibos = serie.filter((p) => estimados.includes(p[0]));
  const primeiroReal = serie.findIndex((p) => !estimados.includes(p[0]));
  const tramoEstimado = ceibos.length && primeiroReal > 0
    ? serie.slice(0, primeiroReal + 1)
      .map(([a, v]) => `${X(a).toFixed(1)},${Y(v).toFixed(1)}`).join(" ")
    : null;
  const ptsFirmes = (tramoEstimado ? serie.slice(primeiroReal) : serie)
    .map(([a, v]) => `${X(a).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");
  const marcas = serie.filter((p) => p[0] % 40 === 0 || p[0] === a0 || p[0] === a1);
  const ini = serie[0][1];
  const fin = (padron ?? []).length
    ? padron![padron!.length - 1][1] : serie[serie.length - 1][1];
  const relato = (() => {
    const p = pico ?? serie.reduce((m, x) => (x[1] > m[1] ? x : m));
    const partes = [`Curva de poboación de ${a0} a ${a1}.`,
      `Empeza en ${gl(ini)} habitantes e remata en ${gl(fin)}.`];
    if (estimados.length) {
      partes.push(`O punto de ${estimados.join(" e ")} é unha estimación: `
        + "aquel censo contou fogares e a poboación saíu de multiplicar, "
        + "así que non entra nesta comparación.");
    }
    if (p[0] !== a1) {
      const caida = Math.round((1 - fin / p[1]) * 100);
      partes.push(`O máximo foi ${gl(p[1])} en ${p[0]},`
        + (caida > 0 ? ` e desde entón perdeu o ${caida} %.` : " e aí se mantén."));
    } else {
      partes.push("O máximo é agora.");
    }
    return partes.join(" ");
  })();

  return (
    <figure className="fig">
      {/* O texto alternativo dicía o máximo e xa está, que é xusto o que a
          cifra de arriba xa di. Quen non ve a figura quere saber a FORMA:
          se sobe, se baixa, e canto. */}
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={relato}>
        <defs>
          <linearGradient id="gcurva" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={CELESTE} stopOpacity=".26" />
            <stop offset="100%" stopColor={CELESTE} stopOpacity="0" />
          </linearGradient>
        </defs>
        <polyline points={`${M},${H - 18} ${pts} ${W - M},${H - 18}`}
          fill="url(#gcurva)" stroke="none" />
        <polyline points={ptsFirmes} fill="none" stroke={CELESTE} strokeWidth={1.9}
          strokeLinecap="round" strokeLinejoin="round" />
        {tramoEstimado && (
          <>
            <polyline points={tramoEstimado} fill="none" stroke={CELESTE}
              strokeWidth={1.6} strokeDasharray="2.5 2.5" opacity=".75"
              strokeLinecap="round" strokeLinejoin="round" />
            {ceibos.map(([a, v]) => (
              <circle key={a} cx={X(a)} cy={Y(v)} r={2.6} fill="#fff"
                stroke={CELESTE} strokeWidth={1.4} opacity=".9" />
            ))}
          </>
        )}
        {cola.length > 0 && (
          <polyline
            points={[serie[serie.length - 1], ...cola]
              .map(([a, v]) => `${X(a).toFixed(1)},${Y(v).toFixed(1)}`).join(" ")}
            fill="none" stroke={PROFUNDO} strokeWidth={1.3} strokeDasharray="3 2"
            strokeLinecap="round" strokeLinejoin="round" />
        )}
        {/* Os anos nos que mudou o termo. Unha raia de arriba abaixo, moi
            tenue, e un triángulo no eixe: o suficiente para que quen mire
            o chanzo saiba que ten unha nota debaixo. */}
        {alteracions.filter((x) => x.ano >= a0 && x.ano <= a1).map((x) => (
          <g key={`alt-${x.ano}`}>
            <line x1={X(x.ano)} y1={4} x2={X(x.ano)} y2={H - 18}
              stroke={OURO} strokeWidth={1} strokeDasharray="1.5 3"
              opacity=".55" />
            <path d={`M${X(x.ano) - 3},${H - 18} L${X(x.ano) + 3},${H - 18} `
              + `L${X(x.ano)},${H - 22} Z`} fill={OURO} opacity=".8" />
          </g>
        ))}
        {pico && (
          <>
            <line x1={X(pico[0])} y1={Y(pico[1])} x2={X(pico[0])} y2={H - 18}
              stroke={OURO} strokeWidth={1} strokeDasharray="2 2" opacity=".7" />
            <circle cx={X(pico[0])} cy={Y(pico[1])} r={3.2} fill="#fff"
              stroke={OURO} strokeWidth={2} />
          </>
        )}
        {/* Chamábase «hoxe» e debuxábase sempre no último punto da serie
            censal, que remata en 2021. O padrón chega a 2025: se o dato de
            hoxe está fóra do eixe, o punto vai ao bordo e dise no texto,
            pero non se finxe que a curva chega ata alí. */}
        {hoxe && (
          <circle cx={X(Math.min(hoxe[0], a1))} cy={Y(hoxe[1])}
            r={3.4} fill={PROFUNDO} stroke="#fff" strokeWidth={1.6} />
        )}
        {marcas.map(([a]) => (
          <text key={a} x={X(a)} y={H - 5} className="eixe"
            textAnchor={a === a0 ? "start" : a === a1 ? "end" : "middle"}>{a}</text>
        ))}
      </svg>
      {/* A advertencia vai debaixo da curva e non nunha folla de notas: quen
          mira o primeiro punto ten que poder saber alí mesmo que non é un
          reconto. */}
      {alteracions.length > 0 && (
        <figcaption className="fig-aviso">
          {alteracions.map((x) => x.texto).join(". ")}. O termo mudou, así
          que a curva non compara sempre o mesmo territorio. O dato non se
          corrixe: márcase.
        </figcaption>
      )}
      {estimados.length > 0 && (
        <figcaption className="fig-aviso">
          O punto de {estimados.join(" e ")} vai cortado porque é unha
          estimación: aquel censo contou fogares e a poboación saíu de
          multiplicar. Non se usa para o máximo nin para as porcentaxes.
        </figcaption>
      )}
    </figure>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   2. O concello fronte a Galicia
   ───────────────────────────────────────────────────────────────────────── */

/**
 * Dúas curvas en índice, cen no ano base.
 *
 * Esta é a figura que contesta a pregunta que a xente fai de verdade: «e
 * aquí foi peor ca no resto?». En cifras absolutas non se pode responder,
 * porque un concello de tres mil non se compara cun país de dous millóns.
 * Postos os dous a cen no mesmo ano, si.
 */
export function FronteAGalicia({ propio, galicia, nome, base = 1900 }: {
  propio: [number, number][]; galicia: [number, number][];
  nome: string; base?: number;
}) {
  if (propio.length < 3 || galicia.length < 3) return null;
  const W = 340, H = 104, M = 6;
  const anos = propio.map((p) => p[0]);
  const a0 = Math.min(...anos), a1 = Math.max(...anos);
  const gal = galicia.filter(([a]) => a >= a0 && a <= a1);
  // O eixe empeza no mínimo das dúas series e non en cero. Nun concello que
  // multiplicou por catro, o máximo é 400 e a liña de Galicia, que anda por
  // 137, quedaba esmagada contra a base xunto co texto do cen: as dúas
  // curvas que se querían comparar, unha enriba doutra e ilexibles.
  const todos = [...propio.map((p) => p[1]), ...gal.map((p) => p[1]), 100];
  const vmax = Math.max(...todos) * 1.06;
  const vmin = Math.min(Math.min(...todos) * 0.94, 90);
  const X = (a: number) => M + ((a - a0) / (a1 - a0)) * (W - M * 2);
  const Y = (v: number) =>
    H - 18 - ((v - vmin) / (vmax - vmin)) * (H - 32);
  const liña = (s: [number, number][]) =>
    s.map(([a, v]) => `${X(a).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");
  const fin = propio[propio.length - 1][1];
  const finGal = gal[gal.length - 1]?.[1] ?? 100;

  return (
    <figure className="fig">
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={`${nome} fronte a Galicia, base cen en ${base}. `
          + `En ${a1}, ${nome} está en ${fin} e Galicia en ${finGal}.`}>
        <line x1={M} y1={Y(100)} x2={W - M} y2={Y(100)}
          stroke="rgba(22,92,136,.22)" strokeWidth={1} strokeDasharray="3 3" />
        <text x={M} y={Y(100) - 4} className="eixe">100 en {base}</text>
        <polyline points={liña(gal)} fill="none" stroke="#9fb1bf" strokeWidth={1.6}
          strokeLinecap="round" strokeLinejoin="round" />
        <polyline points={liña(propio)} fill="none" stroke={PROFUNDO} strokeWidth={2.1}
          strokeLinecap="round" strokeLinejoin="round" />
        <text x={a0} y={0} />
        {[a0, a1].map((a) => (
          <text key={a} x={X(a)} y={H - 5} className="eixe"
            textAnchor={a === a0 ? "start" : "end"}>{a}</text>
        ))}
      </svg>
      <figcaption className="fig-pe">
        <span><i style={{ background: PROFUNDO }} />{nome}</span>
        <span><i style={{ background: "#9fb1bf" }} />Galicia</span>
      </figcaption>
    </figure>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   3. Barras horizontais, para cousas con nome
   ───────────────────────────────────────────────────────────────────────── */

/**
 * Ordenadas de máis a menos, cos nomes fóra da barra.
 *
 * Meter o texto dentro da barra obriga a que a barra sexa longa para que o
 * texto cadre, e entón a lonxitude deixa de significar a cantidade.
 */
export function BarrasNome({ itens, cor = CELESTE, unidade = "" }: {
  itens: [string, number][]; cor?: string; unidade?: string;
}) {
  if (!itens.length) return null;
  const vmax = Math.max(...itens.map((x) => x[1])) || 1;
  return (
    <ul className="barras-nome">
      {itens.map(([nome, v]) => (
        <li key={nome}>
          <span className="bn-nome" title={nome}>{nome}</span>
          <span className="bn-barra" aria-hidden="true">
            <i style={{ width: `${Math.max(3, (v / vmax) * 100)}%`, background: cor }} />
          </span>
          <b className="bn-cifra">{gl(v)}{unidade}</b>
        </li>
      ))}
    </ul>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   4. Barras por ano
   ───────────────────────────────────────────────────────────────────────── */

/**
 * Unha barra por ano, cos ocos respectados.
 *
 * O importante aquí é que os anos sen nada aparezan baleiros e non
 * desaparezan: nunha serie de incendios, un ano sen lume é información, e se
 * as barras se apertan unhas contra outras iso pérdese e o gráfico mente
 * dicindo que ardeu todos os anos.
 *
 * Iso valía para os ocos do medio. Os das puntas seguían desaparecendo,
 * porque o eixe collía o primeiro e o último ano **con dato** en vez do
 * primeiro e o último ano **cuberto pola fonte**. Nun concello que só ardeu
 * en 2021, o gráfico era unha barra soa ocupando o ancho enteiro, e non
 * había maneira de distinguir «arde un ano de sete» de «só hai dato dun
 * ano». Agora o rango vén de fóra, da cobertura da fonte, e a barra soa
 * queda entre seis ocos raiados, que é o que de verdade se sabe.
 *
 * E se ningún ano ten valor, non se debuxa nada. Un gráfico de sesenta e
 * dous píxeles de alto sen unha soa barra non é un gráfico baleiro: é un
 * gráfico roto, e ao pé dicía «o máximo foi 0», que é afirmar unha cousa
 * que estes datos non poden afirmar. En trece concellos o EFFIS rexistra
 * incendios cunha superficie por debaixo da súa resolución: hai lume, e o
 * que non se coñece é canto ardeu. Iso dío a frase, non a figura.
 */
export function BarrasAno({ itens, cor = OXIDO, sufixo = "", titulo,
                            desde, ata }: {
  itens: [number, number][]; cor?: string; sufixo?: string; titulo: string;
  /** O rango que cobre a fonte, que non é o rango no que houbo algo. */
  desde?: number; ata?: number;
}) {
  if (!itens.length) return null;
  const vmax = Math.max(...itens.map((x) => x[1]));
  if (!(vmax > 0)) return null;
  const a0 = Math.min(desde ?? Infinity, ...itens.map((x) => x[0]));
  const a1 = Math.max(ata ?? -Infinity, ...itens.map((x) => x[0]));
  const mapa = new Map(itens);
  const anos: number[] = [];
  for (let a = a0; a <= a1; a++) anos.push(a);
  const pico = itens.reduce((m, x) => (x[1] > m[1] ? x : m));

  return (
    <figure className="fig">
      <div className="barras-ano" role="img"
        aria-label={`${titulo}. De ${a0} a ${a1}. O máximo foi ${gl(pico[1])}${sufixo} en ${pico[0]}.`}>
        {anos.map((a) => {
          const v = mapa.get(a) ?? 0;
          // O chan era do 4 %, e nunha magnitude de cola pesada como a
          // superficie queimada iso destrúe a escala: un ano de 0,2 ha e
          // outro de 551 ha debuxábanse practicamente iguais. Agora o
          // mínimo é un fío de 1,5 px, o suficiente para que se vexa que
          // ese ano houbo algo, e non tanto como para mentir sobre canto.
          const alto = v ? Math.max(1.5, (v / vmax) * 100) : 0;
          return (
            <span key={a} className={v ? "" : "baleiro"}
              title={`${a}: ${v ? gl(v) + sufixo : "nada"}`}>
              <i style={{ height: `${alto}%`, background: cor }} />
            </span>
          );
        })}
      </div>
      <figcaption className="fig-eixe"><span>{a0}</span><span>{a1}</span></figcaption>
    </figure>
  );
}

/* ─────────────────────────────────────────────────────────────────────────
   5. A liña do clima
   ───────────────────────────────────────────────────────────────────────── */

/**
 * A temperatura media anual, cunha media móbil de dez anos por riba.
 *
 * Ano a ano o clima é ruído: un verán quente non é nada. A media de dez
 * anos é o que deixa ver a deriva, e por iso vai marcada e a serie crúa
 * queda por baixo, moi apagada.
 */
export function LiñaClima({ serie, estacion, km }: {
  serie: [number, number, number | null][]; estacion: string; km?: number;
}) {
  const s = serie.filter((x) => typeof x[1] === "number") as [number, number, number][];
  if (s.length < 15) return null;
  const W = 340, H = 96, M = 6;
  const a0 = s[0][0], a1 = s[s.length - 1][0];
  const vs = s.map((x) => x[1]);
  const lo = Math.floor(Math.min(...vs) - .5), hi = Math.ceil(Math.max(...vs) + .5);
  const X = (a: number) => M + ((a - a0) / (a1 - a0)) * (W - M * 2);
  const Y = (v: number) => H - 18 - ((v - lo) / (hi - lo)) * (H - 30);

  /* A media móbil, e a deriva, arranxadas.
   *
   * A primeira versión calculaba a xanela con `max(0, i-5)` e
   * `min(len, i+5)`, así que nos extremos non era de dez anos senón de
   * cinco e de seis. E logo tomaba **eses dous puntos** para dicir canto
   * subira a temperatura. Resultado: os 262 concellos con serie publicaban
   * unha cifra inflada, +2,25 °C de media cando o real é +1,67. Un terzo
   * de máis nun dato climático.
   *
   * Agora a liña só se debuxa onde a xanela está completa, e a deriva non
   * sae dela: sae de comparar a media dos dez primeiros anos coa dos dez
   * últimos, que é unha conta que se pode explicar nunha frase e que non
   * depende de ningún artificio de suavizado.
   */
  const R = 5;                                  // radio da xanela: 11 anos
  const suave: [number, number][] = [];
  for (let i = R; i < s.length - R; i++) {
    const xanela = s.slice(i - R, i + R + 1);
    suave.push([s[i][0], xanela.reduce((a, b) => a + b[1], 0) / xanela.length]);
  }
  const N = Math.min(10, Math.floor(s.length / 3));
  const media = (xs: [number, number, number][]) =>
    xs.reduce((a, b) => a + b[1], 0) / xs.length;
  const deriva = media(s.slice(-N)) - media(s.slice(0, N));

  return (
    <figure className="fig">
      <svg viewBox={`0 0 ${W} ${H}`} role="img"
        aria-label={`Temperatura media anual en ${estacion}, de ${a0} a ${a1}. `
          + `Entre os ${N} primeiros anos e os ${N} últimos subiu `
          + `${dec(deriva)} graos.`}>
        <polyline points={s.map((x) => `${X(x[0]).toFixed(1)},${Y(x[1]).toFixed(1)}`).join(" ")}
          fill="none" stroke="#c9d6e2" strokeWidth={1} />
        <polyline points={suave.map((x) => `${X(x[0]).toFixed(1)},${Y(x[1]).toFixed(1)}`).join(" ")}
          fill="none" stroke={OXIDO} strokeWidth={2.2}
          strokeLinecap="round" strokeLinejoin="round" />
        <text x={M} y={Y(hi) + 8} className="eixe">{hi} °C</text>
        <text x={M} y={H - 22} className="eixe">{lo} °C</text>
        {[a0, a1].map((a) => (
          <text key={a} x={X(a)} y={H - 5} className="eixe"
            textAnchor={a === a0 ? "start" : "end"}>{a}</text>
        ))}
      </svg>
      <figcaption className="fig-nota">
        Estación de {estacion}{km != null ? `, a ${km} km` : ""}. A liña grosa
        é a media de once anos. Entre os {N} primeiros anos da serie e os
        {" "}{N} últimos, a media anual subiu
        {" "}<b>{deriva > 0 ? "+" : ""}{dec(deriva)} °C</b>.
      </figcaption>
    </figure>
  );
}
