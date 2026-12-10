/**
 * A pantalla insignia: seis rexións de cristal sobre o mapa.
 *
 * As posicións: marca e lentes arriba á esquerda (296 px), capas debaixo (260 px a
 * 322 do alto), utilidades arriba á dereita, controis do mapa abaixo á
 * dereita, tempo abaixo e o dossier á dereita.
 *
 * O que se lle engade, e é o motivo de que estas pezas existan en vez de
 * copiar as trece caixas do prototipo:
 *
 * **Ningunha cifra está escrita.** O prototipo leva `num:'538.222'` na
 * táboa de lentes. Aquí sae de `conta.json`, que se conta ao xerar. Unha
 * cifra escrita a man envellece coa fonte e ninguén se decata: neste
 * proxecto o contador chegou a dicir 14.388 biografías mentres o ficheiro
 * dicía 14.316 e no mapa había 5.526.
 *
 * **O cristal escríbese unha vez**, na clase `.cristal` que xera
 * `scripts/modos.py`. Trece copias da mesma declaración é como acaban
 * desviándose.
 */

"use client";

import { useEffect, useLayoutEffect, useRef, useState,
  type ReactNode } from "react";
// A regra galega do millar: catro cifras van sen punto ao lado dunha
// palabra («3781 parroquias»), e cinco en diante si o levan.
import { glMil } from "@/lib/frases";
/* A voz da casa NON se usa aquí, e é unha decisión.
 *
 * Son tres tipos superpostos e só ten minúsculas: fai marca a vinte píxeles
 * e a nove convértese nunha mancha. Probeino e o resultado era ilexible:
 * «atlas da memoria», «capas · lendas · 4 activas» e os nomes curtos das
 * lentes non se lían, se ven.
 *
 * O handoff usa Space Mono nese micro-texto, que é unha monoespaciada
 * normal. Aquí é `--gal-mono`, que xa se carga e xa é a que leva as cifras.
 * A voz da casa segue onde fai o seu traballo: no rótulo grande.
 */

/* ══════════════════════════════════════════════════════════════════════
   As follas que se poden subir e baixar
   ══════════════════════════════════════════════════════════════════════

   Tres pezas do teléfono son follas pegadas ao bordo de abaixo: a das
   capas, a da ficha dun concello e a de viaxar no tempo. As tres tiñan un
   alto fixo, e hai que poder subilas e baixalas a man.

   Non é un capricho. O alto bo depende do que se estea a
   facer: escollendo capas quérese folla; mirando o mapa quérese mapa. Un
   número escrito no CSS acerta unha vez e falla as outras.

   A asa xa estaba debuxada (esa raiña de arriba), pero non facía nada, que
   é peor ca non estar: un elemento que parece unha asa e non se pode
   arrastrar ensina a non fiarse do resto da pantalla.

   Móvese co dedo, coas frechas do teclado (corenta píxeles por pulsación)
   e volve ao seu tamaño de sempre cun toque dobre ou coa tecla de inicio,
   porque unha cousa que se pode desaxustar ten que poder desfacerse. */

/** O alto que o dedo lle deu a unha folla, ou `null` se ninguén a tocou.
 *
 *  Con `axustase`, ademais, a folla **colócase soa**: ver a nota longa no
 *  efecto de abaixo. */
function useAsa(folla: { current: HTMLElement | null }, minimo = 92,
  axustase = false) {
  const [alto, setAlto] = useState<number | null>(null);
  const orixe = useRef<{ y: number; h: number } | null>(null);
  const contido = useRef(0);
  const anterior = useRef(0);
  const animacion = useRef<Animation | null>(null);

  /* ## A folla colócase soa, e non hai que arrastrala
   *
   * Se se preme algo para ver máis, a folla ten que crecer sen arrastrala.
   * Unha asa está para cando alguén QUERE outro tamaño, non para arranxar
   * o que a folla debería saber facer soa. Se abro a grella das capas ou
   * desprego «que é isto», o que quero ver medrou, e ninguén debería ter
   * que pedir sitio para o que acaba de pedir.
   *
   * A folla xa mide o que mide o seu contido (vai en `height: auto`); o
   * que faltaba eran dúas cousas, e as dúas están aquí:
   *
   *   1. **Soltar a man.** Se alguén moveu a asa e despois despregou algo,
   *      o alto posto a man xa non vale: falaba doutro contido. Detéctase
   *      comparando `scrollHeight`, que segue dicindo o alto real do que
   *      hai dentro aínda que a caixa estea recortada.
   *   2. **Que se vexa medrar.** Un salto seco de douscentos píxeles nunha
   *      folla que ocupa media pantalla parece un erro de pintado. Vinte e
   *      seis centésimas coa mola da casa, e con `prefers-reduced-motion`
   *      non hai nada que animar.
   *
   * Mentres o dedo está na asa non se fai ningunha das dúas: alí manda o
   * dedo, e unha animación por riba dun arrastre é un tirón.
   *
   * O teito NON está aquí, está no CSS: alí é onde se sabe se hai sitio
   * (`46dvh` de partida, `74dvh` cando se despregou algo a man), e é onde
   * xa vive todo o que depende do tamaño da pantalla. */
  useLayoutEffect(() => {
    const f = folla.current;
    if (!axustase || !f) return;
    // A mesma raia que usa o CSS. Escrita aquí tamén porque isto só ten
    // sentido onde a folla é unha folla, e no escritorio non o é.
    if (!window.matchMedia("(max-width: 860px)").matches) return;
    /* ## Mentres a animación corre non se mide, e non é un detalle
       A animación PON o alto mentres dura. Se se mide no medio, o que se
       le é un alto intermedio, gárdase como «o de antes» e o seguinte
       repintado anima outra vez desde alí. E o Atlas repinta a miúdo,
       porque o mapa móvese: o resultado foi unha folla que non paraba
       quieta nunca. Cazouno a proba, que non conseguía premer a
       cabeceira en quince segundos porque nunca estaba estable. */
    if (animacion.current?.playState === "running") return;

    const natural = f.scrollHeight;
    if (contido.current && Math.abs(natural - contido.current) > 8
      && !orixe.current) setAlto(null);
    contido.current = natural;

    const agora = Math.round(f.getBoundingClientRect().height);
    const antes = anterior.current;
    anterior.current = agora;
    if (!antes || antes === agora || orixe.current) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    animacion.current = f.animate(
      [{ height: `${antes}px` }, { height: `${agora}px` }],
      { duration: 260, easing: "cubic-bezier(.32, 1.2, .36, 1)" });
  });

  /* O teito non é o alto da pantalla: unha folla que chega arriba de todo
     xa non é unha folla, é outra páxina. */
  const teito = () => Math.round(window.innerHeight * 0.86);
  const medir = () => folla.current?.getBoundingClientRect().height ?? 0;
  const acoutar = (h: number) => Math.max(minimo, Math.min(teito(), Math.round(h)));

  const props = {
    onPointerDown: (e: React.PointerEvent<HTMLElement>) => {
      orixe.current = { y: e.clientY, h: medir() };
      e.currentTarget.setPointerCapture?.(e.pointerId);
    },
    onPointerMove: (e: React.PointerEvent<HTMLElement>) => {
      if (!orixe.current) return;
      // Cara arriba medra: o dedo vai a menos Y e a folla a máis alto.
      setAlto(acoutar(orixe.current.h + (orixe.current.y - e.clientY)));
    },
    onPointerUp: (e: React.PointerEvent<HTMLElement>) => {
      orixe.current = null;
      e.currentTarget.releasePointerCapture?.(e.pointerId);
    },
    onPointerCancel: () => { orixe.current = null; },
    onKeyDown: (e: React.KeyboardEvent<HTMLElement>) => {
      if (e.key === "ArrowUp") { e.preventDefault(); setAlto(acoutar(medir() + 40)); }
      if (e.key === "ArrowDown") { e.preventDefault(); setAlto(acoutar(medir() - 40)); }
      if (e.key === "Home") { e.preventDefault(); setAlto(null); }
    },
    onDoubleClick: () => setAlto(null),
  };
  return { alto, props };
}

/** A asa, que é o que se agarra. Só se ve no teléfono: no escritorio estas
 *  follas non son follas. */
function Asa({ props, que }: {
  props: ReturnType<typeof useAsa>["props"];
  /** De que folla é, para quen a escoita en vez de vela. */
  que: string;
}) {
  return (
    <button className="ins-asa" {...props}
      aria-label={`Alto de ${que}: arrastra ou usa as frechas de arriba e `
        + "abaixo para facela máis grande ou máis pequena"}>
      <i aria-hidden="true" />
    </button>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Arriba á esquerda: a marca, a lente acesa e as súas capas
   ══════════════════════════════════════════════════════════════════════ */

export type Lente = { id: string; nome: string; cor: string };

/**
 * A marca: o logo (o mapa de Galicia feito cabeleira dunha cara
 * con lentes redondas) á esquerda, ARQUIVO NÓS ao lado, e debaixo o nome
 * da lente acesa EN GRANDE, que é o que se está a mirar.
 *
 * A lista de lentes leva agora un símbolo da casa por lente (hórreo,
 * Torre de Hércules, dolmen, vieira, cunca, trisquel, dorna), debuxados
 * a man; os nomes curtos en monoespaciada morreron.
 */
export function Marca({
  lentes, activa, aberto, onAbrir, onLente, onCasa, children,
}: {
  lentes: Lente[];
  activa: string;
  /** Se a lista de lentes está despregada. */
  aberto: boolean;
  onAbrir: () => void;
  onLente: (id: string) => void;
  /** Volver ao principio: a marca é o botón de casa, coma en calquera
   *  sitio da web. */
  onCasa: () => void;
  /** As capas e a lenda, que viven nesta columna debaixo da marca. */
  children?: ReactNode;
}) {
  const lente = lentes.find((l) => l.id === activa);
  const folla = useRef<HTMLDivElement>(null);
  // A das capas é a que muda de contido, así que é a que se axusta soa.
  const asa = useAsa(folla, 96, true);
  return (
    <div className="ins-esquerda">
      <div className="cristal ins-marca">
        <div className="ins-cab">
          <button className="ins-casa" onClick={onCasa}
            title="Volver ao principio" aria-label="Volver ao principio">
            <img className="ins-logo" src="/simbolos/logo.svg" alt="" />
          </button>
          <div className="ins-cab-textos">
            <button className="ins-wordmark" onClick={onCasa}
              title="Volver ao principio">ARQUIVO <span>NÓS</span></button>
            <button className="ins-lente-actual" onClick={onAbrir}
              aria-expanded={aberto} aria-label={`Lente acesa: ${lente?.nome}. `
                + (aberto ? "Pechar a lista de lentes" : "Escoller outra lente")}
              style={{ "--lente": lente?.cor } as React.CSSProperties}>
              {/* A pinga da cor da lente. No escritorio non se ve: alí o
                  nome vai xa na súa cor e chega. No teléfono o nome pasa
                  a tinta normal, que se le moito mellor a trece píxeles
                  sobre cristal, e a cor múdase para aquí. Así segue
                  dicindo de que lente se trata sen que a cor sexa o único
                  sinal, que é o que pide a norma. */}
              <i className="ins-lente-pinga" aria-hidden="true" />
              <span className="ins-lente-nome-actual">{lente?.nome}</span>
              <span className={`ins-hamb${aberto ? " aberto" : ""}`} aria-hidden="true">
                <i /><i /><i />
              </span>
            </button>
          </div>
        </div>

        {aberto && (
          <nav className="ins-lentes" aria-label="Lentes">
            {lentes.map((l) => (
              <button key={l.id} aria-current={activa === l.id ? "page" : undefined}
                aria-label={l.nome}
                onClick={() => onLente(l.id)}
                style={{ "--lente": l.cor } as React.CSSProperties}>
                <span className="ins-lente-nome">{l.nome}</span>
                {/* O símbolo da lente, debuxado a man. */}
                <img className="ins-lente-simbolo" src={`/simbolos/${l.id}.svg`}
                  alt="" aria-hidden="true" loading="lazy" />
              </button>
            ))}
          </nav>
        )}
      </div>

      {/* ## O envoltorio que só existe no teléfono
       *
       * No escritorio isto é `display: contents` e non hai tal caixa: as
       * capas e a lenda seguen a ser fillas da columna, como sempre.
       *
       * No teléfono convértese na **folla de abaixo**, que é o patrón que
       * usa calquera aplicación de mapas: o mapa ocupa a pantalla enteira
       * e o que se pode facer con el vive nunha folla pegada ao bordo
       * inferior, ao alcance do polgar. Sen isto habería que mover as
       * capas e a lenda no DOM segundo o ancho, e iso é imposible de
       * manter. */}
      {!aberto && (
        <div className="ins-baixo" ref={folla}
          style={asa.alto
            ? ({ "--alto-man": `${asa.alto}px` } as React.CSSProperties)
            : undefined}>
          <Asa props={asa.props} que="a folla das capas" />
          {children}
        </div>
      )}
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   As capas da lente acesa, na columna da esquerda
   ══════════════════════════════════════════════════════════════════════ */

export type CapaLente = {
  id: string; nome: string; nota: string;
  cor: string; forma: "punto" | "liña" | "anel" | "mancha" | "raster";
  acesa: boolean;
  /** Cantos elementos trae a capa, se ten sentido dicilo. Vén de contas
   *  reais, nunca escrita: as pastillas dos paneis morreron e a cifra
   *  múdase para aquí, que é onde se acende a cousa contada. Pode levar
   *  unidade («3.031 km»), e entón chega xa formatada. */
  conta?: number | string;
};

/**
 * As capas viven debaixo da marca, no espazo que deixaron a bandeira e o
 * contador. Non teñen botón de pregar propio: retíranse mentres a lista de
 * lentes está aberta, que é quen manda nesta columna.
 *
 * Sen palanca: o estado dise co propio chip e coa tinta. A capa acesa leva
 * o seu tinte, o seu fío de cor e a letra en tinta; a apagada queda en
 * gris. O chip conserva a **forma** ademais da cor (punto, liña, anel,
 * mancha): a cor nunca é o único sinal. A nota longa vai no `title` e na
 * lenda, que é onde se explica o que a capa acesa significa.
 */
export function Capas({ lente, capas, onCapa, pregada, onDespregar }: {
  lente: string;
  capas: CapaLente[];
  onCapa: (id: string) => void;
  /** Coa capa acesa a lista prégase: senón queda espremida entre a marca
   *  e a lenda, que adoita ser longa, e vense dúas filas de sete. */
  pregada?: boolean;
  /** Despregar volve amosar a lista, e apaga a capa que estaba acesa. */
  onDespregar?: () => void;
}) {
  const acesa = capas.find((c) => c.acesa);
  const acesaId = acesa?.id ?? "";

  /* ## No teléfono a lista di cantas son, e ábrese enteira
   *
   * A fila que rolaba de lado amosaba dúas capas e media das doce, e
   * parecía que só había dúas.
   *
   * Unha fila que rola de lado non pide que a rolen. Quen xa sabe que iso
   * se fai, pásalle o dedo; quen non, ve dúas cousas e conclúe que hai
   * dúas. E faltaba a cifra principal, que non é cantos aeroxeradores hai
   * senón **cantas capas hai**: iso non o di ningunha das pastillas.
   *
   * Agora hai unha cabeceira que sempre di cantas son e cal está acesa, e
   * unha grella de dúas columnas coas doce á vista dun golpe. Ao acender
   * unha, a grella prégase soa e déixalle o sitio á lenda, que é o que se
   * quere ler nese intre; a cabeceira queda, e devólvea cun toque.
   *
   * No escritorio isto non existe: alí a columna xa amosa a lista enteira
   * e a cabeceira sobra, así que a apaga o CSS. */
  const [abertas, setAbertas] = useState(true);
  /* ## Aberta soa e aberta a man non son o mesmo estado
   *
   * A folla ten dous teitos e a diferenza é quen a abriu. Ao entrar, a
   * grella está aberta porque non hai capa acesa, e ninguén pediu nada:
   * alí manda o mapa, así que a folla queda no seu 46 % e a grella amosa
   * as que caiban (a cifra da cabeceira di cantas hai en total).
   *
   * Se a abro eu premendo a cabeceira, pedín ver as capas, e entón a
   * folla sobe ata onde faga falta para que caiban todas. Sen esta
   * distinción hai que escoller entre unha portada coa metade do mapa
   * tapado ou unha grella que nunca amosa o que ten dentro. */
  const [aMan, setAMan] = useState(false);
  useEffect(() => { setAbertas(!acesaId); setAMan(false); }, [acesaId]);

  if (!capas.length) return null;
  if (pregada && acesa && onDespregar) {
    return (
      <button className="cristal ins-capas-pregada" onClick={onDespregar}
        aria-expanded={false}
        title={`${acesa.nome} · preme para ver todas as capas`}
        style={{ "--capa": acesa.cor } as React.CSSProperties}>
        <span className={`ins-chip ins-chip-${acesa.forma}`} aria-hidden="true" />
        <span className="ins-capas-nome">{acesa.nome}</span>
        {acesa.conta !== undefined && acesa.conta !== 0 && (
          <em className="ins-interruptor-conta">
            {typeof acesa.conta === "number"
              ? acesa.conta.toLocaleString("gl-ES") : acesa.conta}
          </em>
        )}
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
          stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
          strokeLinejoin="round">
          <path d="m7 10 5 5 5-5" />
        </svg>
      </button>
    );
  }
  const cantas = `${capas.length} ${capas.length === 1 ? "capa" : "capas"}`;
  return (
    <>
      {/* A cabeceira da folla, que só se ve no teléfono.
          Sempre di as mesmas dúas cousas no mesmo sitio: á esquerda que
          se está a ver, á dereita cantas hai. Nunca cambia de forma,
          para que non haxa que volver aprendela cada vez. */}
      <button className={`ins-capas-cab${abertas ? " aberta" : ""}`}
        onClick={() => { setAbertas((v) => !v); setAMan(true); }}
        aria-expanded={abertas} aria-controls="ins-grella-capas"
        aria-label={(acesa ? `Capa acesa: ${acesa.nome}. ` : "")
          + `${abertas ? "Pechar" : "Abrir"} a lista das ${cantas} de ${lente}`}
        style={acesa
          ? ({ "--capa": acesa.cor } as React.CSSProperties) : undefined}>
        {acesa ? (
          <>
            <span className={`ins-chip ins-chip-${acesa.forma}`} aria-hidden="true" />
            <span className="ins-capas-cab-nome">{acesa.nome}</span>
          </>
        ) : (
          /* Sen ningunha capa acesa o mapa ábrese limpo, e unha grella de
             pastillas sen máis non di que hai que facer con elas. */
          <span className="ins-capas-cab-nome convite">
            Preme unha capa para pintar o mapa
          </span>
        )}
        <em className="ins-capas-cab-conta">{cantas}</em>
        <svg className="ins-capas-cab-frecha" viewBox="0 0 24 24"
          aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2"
          strokeLinecap="round" strokeLinejoin="round">
          <path d="m7 14 5-5 5 5" />
        </svg>
      </button>

    <section id="ins-grella-capas"
      className={`cristal ins-capas${abertas ? " despregadas" : ""}`
        + (abertas && aMan ? " a-man" : "")}
      role="group" aria-label={`Capas de ${lente}`}>
      {capas.map((c) => (
        <button key={c.id} className={`ins-interruptor${c.acesa ? " aceso" : ""}`}
          aria-pressed={c.acesa}
          title={c.nota ? `${c.nome} · ${c.nota}` : c.nome}
          onClick={() => onCapa(c.id)}
          style={{ "--capa": c.cor } as React.CSSProperties}>
          <span className={`ins-chip ins-chip-${c.forma}`} aria-hidden="true" />
          <span className="ins-interruptor-nome">{c.nome}</span>
          {c.conta !== undefined && c.conta !== 0 && (
            <em className="ins-interruptor-conta">
              {typeof c.conta === "number"
                ? c.conta.toLocaleString("gl-ES") : c.conta}
            </em>
          )}
        </button>
      ))}
    </section>
    </>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   A lenda da capa que manda
   ══════════════════════════════════════════════════════════════════════

   Enriba da píldora, unha soa á vez: a da capa que máis manda no que se
   está a ver. A píldora xa di que capas hai acesas e de que cor; isto di o
   que esas cores significan cando fai falta dicilo: unha escala de mancha,
   unha gravidade, unha advertencia sobre o que a cor NON quere dicir. */

/**
 * A lenda dunha capa, e por que ten catro campos e non un.
 *
 * A lenda dicía «841 zonas con acordo firme sobre 412.329 hectáreas», e así
 * non se entende. Esa frase é certa e non explica nada, porque dá por sabido
 * o principal, que é **que é unha concentración parcelaria**. Unha cifra
 * sen a cousa que conta non é información, é decoración numérica.
 *
 * Así que agora toda lenda ten que dicir catro cousas, e a porta
 * `scripts/lendas.py` non deixa acender unha capa á que lle falte
 * ningunha das dúas primeiras:
 *
 *   · `que` — que é isto, en linguaxe de persoa e sen dar nada por sabido
 *   · `porque` — por que importa, que é o que ningún dato di de si mesmo
 *   · `anos` — de cando é o que se está a ver, porque un mapa sen data
 *     parece de hoxe, e o de lume era do 2020
 *   · `aviso` — como NON hai que lelo, cando se pode ler mal
 *
 * A fonte non se escribe aquí: sáese de `fontes.json` pola `peza`, que é
 * a mesma cadea que xa usa o caixón de evidencia. Unha fonte escrita a man
 * na lenda envellece coa fonte e ninguén se decata.
 */
export type LendaDoMapa = {
  peza: string;
  titulo: string;
  /** Unha rampla continua: manchas e coropletas. */
  escala?: { cor: string; texto: string }[];
  /** Entradas soltas: puntos e liñas. A `clave` fai a entrada premible:
   *  ao premela acéndese SÓ ese trazado no mapa e o resto apágase. */
  puntos?: { cor: string; texto: string; forma?: "liña" | "punto";
    clave?: string; nota?: string }[];
  /** Que é o que se está a ver. Obrigatorio. */
  que?: string;
  /** Por que importa. Obrigatorio. */
  porque?: string;
  /** De cando é o dato. Sae contado do propio dato sempre que o dato
   *  teña datas; onde non as ten, da data da colleita. */
  anos?: string;
  /** O que non se pode concluír do que se ve. */
  aviso?: string;
  /** Herdanza: as lendas vellas tiñan unha nota soa. Segue pintándose
   *  debaixo de `que` mentres queden. */
  nota?: string;
  /** Cando a capa amontoa varios anos, a lenda deixa escoller un.
   *
   *  Vai aquí e non nun control aparte porque a pregunta («de que ano é
   *  isto») nace mirando a lenda, e a resposta ten que estar onde nace a
   *  pregunta. Os anos e os seus recontos veñen do dato. */
  anosEscolma?: {
    anos: { ano: number; n: number }[];
    sel: number | null;
    onSel: (a: number | null) => void;
  };
};

/**
 * ## Dous andares, e o de abaixo é o que se pide
 *
 * A lenda pasou a explicar o que se ve, e con iso creceu ata os catrocentos
 * cincuenta píxeles: acabou cunha barra de rolar dentro dunha caixa que vai
 * enriba do mapa, que é das peores cousas que se poden facer nunha
 * interface. Rolar dentro dun cadro flotante non se ve, non se descobre e
 * rouba a roda ao mapa.
 *
 * Así que a lenda ten agora dous andares:
 *
 *   · **o esencial, sempre**: o título, as cores e unha liña do que é.
 *     Iso é o que precisa quen só quere saber que significan as manchas.
 *   · **o resto, ao pedilo**: o texto enteiro, o por que importa, o aviso
 *     e a fonte. Sae cun botón e ocupa o que ten que ocupar.
 *
 * E non rola nunca. Se aínda así non collese, o que hai que facer é
 * escribir menos, non poñer unha barra.
 */
export function LendaMapa({ lenda, escollida, onEscoller, fontes = [],
  aberta = false, onAbrir }: {
  lenda: LendaDoMapa | null;
  /** Que entrada está resaltada, se hai algunha. */
  escollida?: string | null;
  onEscoller?: (clave: string | null) => void;
  /** Quen dá este dato. Non se escribe na lenda: pásase resolto desde a
   *  folla de fontes pola peza, e así unha fonte que muda múdaa aquí. */
  fontes?: { autoridade?: string; nome?: string }[];
  /** Se está aberta polo andar de abaixo. Vive fóra porque ao abrila
   *  préganse as capas, e iso non o pode decidir a lenda soa. */
  aberta?: boolean;
  onAbrir?: (v: boolean) => void;
}) {
  /* ## E se aínda así non colle
   *
   * Os textos están acoutados por `scripts/lendas.py`, así que a lenda
   * media mide entre douscentos e trescentos cincuenta píxeles e sóbralle
   * sitio. A dos camiños non: leva DEZ entradas de cor, que non son texto
   * que se poida recortar, e nunha pantalla de seiscentos trinta de alto
   * chegaba á barra de escala.
   *
   * Antes ca poñer unha barra de rolar (que xa se probou e foi un erro) ou
   * ca esconder cores que o mapa está a debuxar, mídese: se non cabe
   * enriba da escala, encóllese ata que caiba. É a mesma solución ca na
   * ficha de autor, e polo mesmo motivo: unha medida feita nunha pantalla
   * non vale para as demais. */
  const caixa = useRef<HTMLElement>(null);
  const [escala, setEscala] = useState(1);
  useLayoutEffect(() => {
    const c = caixa.current;
    if (!c) return;
    const medir = () => {
      // Mídese sen escala: `getBoundingClientRect` devolve o rectángulo XA
      // transformado, e medir sobre o encollido daría cada vez máis pequeno.
      c.style.setProperty("--lenda-escala", "1");
      const r = c.getBoundingClientRect();
      const regra = document.querySelector(".ins-escala");
      const teito = regra ? regra.getBoundingClientRect().top - 12
        : window.innerHeight - 24;
      const cabe = teito - r.top;
      const s = r.height > cabe && cabe > 0
        ? Math.max(0.8, cabe / r.height) : 1;
      c.style.setProperty("--lenda-escala", String(s));
      setEscala(s);
    };
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(document.body);
    return () => ro.disconnect();
  }, [lenda?.peza, aberta, escollida]);

  if (!lenda) return null;
  const premible = !!onEscoller && !!lenda.puntos?.some((p) => p.clave);
  /* A primeira frase do «que», que é a que resume. Córtase no primeiro
     punto e non a un número de letras: cortar a metade dunha palabra para
     poñer tres puntos é peor ca non cortar. */
  const resumo = (() => {
    const t = (lenda.que || lenda.nota || "").trim();
    if (!t) return "";
    const p = t.indexOf(". ");
    return p > 0 && p < 190 ? t.slice(0, p + 1) : t;
  })();
  const haiMais = !!(lenda.porque || lenda.aviso || fontes.length
    || lenda.anos || (lenda.que && resumo !== lenda.que.trim()));
  return (
    // A clave é a peza: cambiar de lenda é volver entrar, e así a entrada
    // anímase tamén cando unha lenda substitúe a outra.
    <aside key={lenda.peza} ref={caixa}
      className={`cristal ins-lenda${escollida ? " ins-lenda-soa" : ""}`
        + (escala < 1 ? " ins-lenda-encollida" : "")}
      aria-label={`Lenda: ${lenda.titulo}`}>
      <p className="ins-lenda-titulo">
        {lenda.titulo}
        {escollida && onEscoller && (
          <button className="ins-lenda-todas" onClick={() => onEscoller(null)}>
            ver todos
          </button>
        )}
      </p>
      {lenda.escala && (
        <div className="ins-lenda-escala">
          <div className="ins-lenda-cores" aria-hidden="true">
            {lenda.escala.map((e, i) => <i key={i} style={{ background: e.cor }} />)}
          </div>
          <div className="ins-lenda-pes">
            {lenda.escala.map((e, i) => <span key={i}>{e.texto}</span>)}
          </div>
        </div>
      )}
      {lenda.puntos && (
        /* Con moitas entradas (os camiños) a lista vai a dúas columnas
           ordenadas; con dúas ou tres, en fila como sempre. */
        <ul className={`ins-lenda-puntos${
          lenda.puntos.length > 5 ? " ins-lenda-duas" : ""}`}>
          {lenda.puntos.map((p, i) => {
            const dentro = (
              <>
                <i className={p.forma === "liña" ? "ins-lenda-liña" : "ins-lenda-bolo"}
                  style={{ background: p.cor }} aria-hidden="true" />
                <span>{p.texto}</span>
              </>
            );
            // Sen clave a entrada segue sendo o que sempre foi: un rótulo.
            if (!p.clave || !onEscoller) return <li key={i}>{dentro}</li>;
            const acesa = escollida === p.clave;
            return (
              <li key={i} className={escollida && !acesa ? "apagada" : undefined}>
                <button className={`ins-lenda-premible${acesa ? " acesa" : ""}`}
                  aria-pressed={acesa}
                  title={p.nota ? `${p.texto} · ${p.nota}` : p.texto}
                  onClick={() => onEscoller(acesa ? null : p.clave!)}>
                  {dentro}
                </button>
              </li>
            );
          })}
        </ul>
      )}
      {/* A escolma de anos vai xusto debaixo das cores, que é onde se mira
          despois de saber que significa cada cor. */}
      {lenda.anosEscolma && lenda.anosEscolma.anos.length > 1 && (
        <div className="ins-lenda-anos" role="group" aria-label="Escoller ano">
          <button className={lenda.anosEscolma.sel === null ? "acesa" : ""}
            aria-pressed={lenda.anosEscolma.sel === null}
            onClick={() => lenda.anosEscolma!.onSel(null)}>todos</button>
          {lenda.anosEscolma.anos.map(({ ano, n }) => (
            <button key={ano}
              className={lenda.anosEscolma!.sel === ano ? "acesa" : ""}
              aria-pressed={lenda.anosEscolma!.sel === ano}
              title={`${n.toLocaleString("gl-ES")} en ${ano}`}
              onClick={() => lenda.anosEscolma!.onSel(
                lenda.anosEscolma!.sel === ano ? null : ano)}>
              {ano}
            </button>
          ))}
        </div>
      )}
      {/* ── O andar de arriba: unha liña do que é ──────────────────── */}
      {!aberta && resumo && <p className="ins-lenda-que">{resumo}</p>}

      {/* ── E o de abaixo, cando se pide ───────────────────────────── */}
      {aberta && (
        <div className="ins-lenda-mais">
          {lenda.que && <p className="ins-lenda-que">{lenda.que}</p>}
          {lenda.nota && <p className="ins-lenda-nota">{lenda.nota}</p>}
          {lenda.porque && (
            <p className="ins-lenda-porque">
              <span className="ins-lenda-rotulo">Por que importa</span>
              {lenda.porque}
            </p>
          )}
          {/* O aviso non é letra pequena: é a parte que impide entender mal
              o que se está a ver, así que vai marcada e non agochada. */}
          {lenda.aviso && (
            <p className="ins-lenda-aviso">
              <span className="ins-lenda-rotulo">Coidado</span>
              {lenda.aviso}
            </p>
          )}
          {premible && !escollida && (
            <p className="ins-lenda-nota">Preme un camiño para velo só a el.</p>
          )}
          {/* O pé: quen o di e de cando é. As dúas cousas veñen de fóra
              desta lista, e por iso non poden desviarse dela. */}
          {(fontes.length > 0 || lenda.anos) && (
            <p className="ins-lenda-fonte">
              {fontes.length > 0 && (
                <span>{[...new Set(fontes.map((f) => f.autoridade || f.nome)
                  .filter(Boolean))].join(" · ")}</span>
              )}
              {lenda.anos && <em>{lenda.anos}</em>}
            </p>
          )}
        </div>
      )}

      {haiMais && onAbrir && (
        <button className={`ins-lenda-mais-botn${aberta ? " aberta" : ""}`}
          aria-expanded={aberta} onClick={() => onAbrir(!aberta)}>
          {aberta ? "abondo" : "que é isto"}
          <svg viewBox="0 0 16 16" aria-hidden="true" fill="none"
            stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"
            strokeLinejoin="round"><path d="m4 6 4 4 4-4" /></svg>
        </button>
      )}
    </aside>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Arriba á dereita: as utilidades
   ══════════════════════════════════════════════════════════════════════ */

export function Utilidades({
  onBusca, onSorte, onAxuda, onQuen, apartado,
}: {
  onBusca: () => void;
  onSorte: () => void;
  /** Volve amosar as tres tarxetas que explican a pantalla. */
  onAxuda: () => void;
  /** Quen fai isto e por que. Ao carón do interrogante a propósito: quen
   *  pregunta «como funciona» adoita preguntar despois «quen o fai». */
  onQuen: () => void;
  /** Aparta cando o dossier está aberto, para non quedar debaixo del. */
  apartado: boolean;
}) {
  return (
    <div className={`ins-utilidades${apartado ? " apartado" : ""}`}>
      <button className="cristal ins-busca" onClick={onBusca}
        aria-label="Buscar un lugar ou un ano">
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" strokeWidth="1.4" />
          <path d="M10.4 10.4 L14 14" stroke="currentColor" strokeWidth="1.4" />
        </svg>
        <span>Busca un lugar, ou un ano</span>
        <kbd>Ctrl K</kbd>
        <b className="ins-rotulo">Buscar</b>
      </button>

      {/* O dado non se entendía: un cadrado con puntos non di «lévame a
          un sitio ao chou». Agora é unha frecha que salta, e leva rótulo
          no título e no aria-label. */}
      <button className="cristal ins-icona" onClick={onSorte}
        title="Lévame a un lugar calquera de Galicia"
        aria-label="Lévame a un lugar calquera de Galicia">
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
          stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"
          strokeLinejoin="round">
          <path d="M3 7h3.5c1.4 0 2.3.9 3.1 2l4.8 6c.8 1.1 1.7 2 3.1 2H21" />
          <path d="M18 3.6 21 7l-3 3.4" />
          <path d="M3 17h3.5c1.4 0 2.3-.9 3.1-2" />
          <path d="M18 13.6 21 17l-3 3.4" />
        </svg>
        <b className="ins-rotulo">Ao chou</b>
      </button>

      <button className="cristal ins-icona" onClick={onAxuda}
        title="Como funciona isto" aria-label="Como funciona isto">
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
          stroke="currentColor" strokeWidth="1.7">
          <circle cx="12" cy="12" r="9" />
          <path d="M9.4 9.2a2.7 2.7 0 1 1 3.4 2.6c-.6.2-.9.7-.9 1.3v.5" />
          <circle cx="12" cy="17" r=".9" fill="currentColor" stroke="none" />
        </svg>
        <b className="ins-rotulo">Axuda</b>
      </button>

      {/* Quen fai isto. A icona é unha persoa e non unha «i» de
          información: o que hai detrás non é máis axuda, é alguén. */}
      <button className="cristal ins-icona" onClick={onQuen}
        title="Quen fai isto e por que" aria-label="Quen fai isto e por que">
        <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
          stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
          <circle cx="12" cy="8.4" r="3.6" />
          <path d="M4.8 20.2c.9-3.7 3.8-5.8 7.2-5.8s6.3 2.1 7.2 5.8" />
        </svg>
              <b className="ins-rotulo">Quen</b>
      </button>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Quen fai isto
   ══════════════════════════════════════════════════════════════════════

   Un atlas que se pasa o día dicindo de onde sae cada dato non pode
   callar de onde sae el. Non é unha páxina de créditos: é a mesma
   pregunta que fai o resto do sitio, aplicada a si mesmo. */
/* Os organismos que sostén este atlas, en orde alfabética e sen repetir.
 *
 * Non se escriben: pásanse. `Quen` recíbeos de quen xa ten a folla de
 * fontes cargada, e a folla xérase de `data/fontes.yaml` coa porta
 * `atribucions.py` detrás. Se algún día entra unha fonte nova, o
 * agradecemento entérase só. */
export function autoridades(fontes: { autoridade?: string }[]): string[] {
  const casas: string[] = [];
  for (const f of fontes) {
    const a = (f.autoridade || "").trim();
    if (!a) continue;
    // A recompilación propia non entra: darse as grazas a un mesmo nunha
    // lista de agradecementos é a maneira máis rápida de que non se lea
    // ningunha das outras.
    if (a.startsWith("Recompilación propia")) continue;
    // ## De atribución a agradecemento
    //
    // A atribución exacta é a de cada dato e vai na folla de fontes, coa
    // súa consellería, o seu departamento e o seu arquivo: «Xunta de
    // Galicia, Dirección Xeral de Patrimonio Natural / IDEG». Iso é o que
    // esixe unha licenza e non se toca.
    //
    // Aquí faise outra cousa, que é dar as grazas, e as grazas dánselle á
    // casa. Sen isto a lista tiña seis liñas que empezaban por «Xunta de
    // Galicia» e catro por «Instituto Geográfico Nacional», e o que se leía
    // era un formulario.
    //
    //   · O punto medio separa DÚAS casas distintas, e ábrense as dúas: se
    //     non, a Real Academia Galega desaparecía detrás da Xunta.
    //   · A coma, o parénteses e a barra abren un departamento ou un
    //     socio da mesma casa, e córtase por aí.
    //   · Se un nome é o principio doutro, queda o curto: «Wikimedia»
    //     absorbe «Wikimedia Foundation e a comunidade que sobe cada
    //     ficheiro».
    for (const parte of a.split(/\s+·\s+/)) {
      const casa = parte.split(/,| \(| \/ /)[0].trim().replace(/\.$/, "");
      if (casa && !casas.includes(casa)) casas.push(casa);
    }
  }
  return casas
    .filter((c) => !casas.some((o) => o !== c && c.startsWith(o + " ")))
    .sort((x, y) => x.localeCompare(y, "gl"));
}

/* ## Dúas follas, e ningunha que se rola
 *
 * Isto era unha columna longa: quen fai isto, por que, o agradecemento e a
 * lista enteira de organismos, todo un debaixo do outro e cunha barra de
 * rolar. O que pasaba era o de sempre nunha caixa que rola dentro doutra
 * pantalla: a metade de abaixo non existía, e a metade de abaixo era
 * precisamente o agradecemento.
 *
 * Agora son dúas follas do tamaño da pantalla, coa mesma gramática que o
 * titorial: os chanzos arriba, o número, e o botón que avanza á dereita.
 * A primeira di quen o fai e por que; a segunda dá as grazas e nomea as
 * casas. Ningunha das dúas rola, e por iso o texto está medido: o que non
 * cabe nunha folla non se mete apertándoo, córtase.
 */
export function Quen({ aberto, onPechar, fontes = [], cifras }: {
  aberto: boolean; onPechar: () => void;
  /** A folla de fontes, para nomear a quen sostén isto. */
  fontes?: { autoridade?: string }[];
  /** As cifras do atlas. Non se escriben: a folla di cantos lugares,
   *  cantas parroquias e cantas casas hai HOXE, e mañá dirá outra cousa. */
  cifras?: { categorias?: Record<string, [number, string]>;
             parroquias?: number } | null;
}) {
  const casas = autoridades(fontes);
  const TOTAL = 2;
  const [paso, setPaso] = useState(0);
  // Quen a volve abrir ábrea pola primeira folla. Deixala onde quedou fai
  // que se abra polos créditos sen saber por que.
  useEffect(() => { if (aberto) setPaso(0); }, [aberto]);

  /* ## Que a folla non se corte NUNCA
   *
   * A versión anterior tiña o alto fixo e o texto medido a man a
   * 1440×950. Noutra pantalla, con outro zoom, o mesmo texto necesitaba
   * máis sitio e o título saía cortado pola metade: unha medida feita
   * nunha pantalla non vale para as demais, e menos aínda para os zooms
   * do navegador ou para quen teña a letra grande do sistema.
   *
   * Así que non se busca outro número máxico: mídese aquí. Se o contido
   * non cabe, encólleselle a escala ata que caiba. Ao encoller, o contido
   * vai arriba e non centrado, porque centrado o que sobra córtase polos
   * dous lados, que é exactamente o que pasaba. */
  const folla = useRef<HTMLDivElement>(null);
  const dentro = useRef<HTMLDivElement>(null);
  const [escala, setEscala] = useState(1);
  useLayoutEffect(() => {
    if (!aberto) return;
    const f = folla.current, d = dentro.current;
    if (!f || !d) return;
    const medir = () => {
      // Mídese SEN a escala posta: `transform` non muda o alto do
      // deseño, pero deixalo posto entre medicións é pedir que a
      // seguinte parta dun estado que xa non é o de partida.
      d.style.transform = "none";
      const cabe = f.clientHeight;
      const ten = d.scrollHeight;
      // Por debaixo de 0,72 xa non se le: aí déixase rolar, que é peor
      // pero é honesto.
      const s = ten > cabe && cabe > 0 ? Math.max(0.72, cabe / ten) : 1;
      d.style.transform = s < 1 ? `scale(${s})` : "";
      setEscala(s);
    };
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(f);
    return () => ro.disconnect();
  }, [aberto, paso, casas.length]);

  /* O Escape rexístrase na fase de CAPTURA.

     Na de burbulla non pechaba a folla, e comprobouse que non era que o
     evento non chegase: unha sonda posta en `window` na mesma fase vía o
     Escape perfectamente. Chegar chegaba; o que non pasaba era o peche.
     Na captura pecha sempre, así que aí queda. */
  useEffect(() => {
    if (!aberto) return;
    const f = (e: KeyboardEvent) => {
      if (e.key === "Escape") onPechar();
      if (e.key === "ArrowRight") setPaso((p) => Math.min(p + 1, TOTAL - 1));
      if (e.key === "ArrowLeft") setPaso((p) => Math.max(p - 1, 0));
    };
    window.addEventListener("keydown", f, true);
    return () => window.removeEventListener("keydown", f, true);
  }, [aberto, onPechar]);
  if (!aberto) return null;
  return (
    <div className="ins-quen-veo" role="presentation"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onPechar(); }}>
      <div className="cristal-fondo ins-quen" role="dialog"
        aria-label="Quen fai isto">
        {/* Botón propio e non a clase `peche`, que está apagada de serie
            (`.atlas .peche { display: none }`) e só se acende dentro da
            caixa de fontes: reusala aquí deixaba a folla sen saída. */}
        <button className="ins-quen-peche" aria-label="Pechar"
          onClick={onPechar}>×</button>

        <div className="ins-quen-chanzos" aria-hidden="true">
          {Array.from({ length: TOTAL }, (_, i) => (
            <i key={i} className={i === paso ? "aquí" : i < paso ? "feito" : ""} />
          ))}
        </div>

        {/* A `key` non é decorativa: é o que fai que React monte a folla de
            novo e que a animación de entrada corra en cada paso. */}
        <div ref={folla}
          className={`ins-quen-folla${escala < 1 ? " ins-quen-cabe" : ""}`}
          key={paso}>
         <div ref={dentro} className="ins-quen-dentro">
          {paso === 0 ? (
            <>
              <img className="ins-quen-cara" src="/simbolos/logo.svg" alt="" />
              <p className="micro">Quen fai isto</p>
              <h3>Michael Cebral</h3>
              <p className="ins-quen-oficio">Comunicación científica</p>
              <p>O Arquivo NÓS é un proxecto propio, sen encargo de ninguén. A
                idea é simple de dicir e traballosa de facer: xuntar nun só
                mapa a memoria do noso país, e que cada cousa que se afirme
                leve ao seu carón a fonte que a sostén.</p>
              <p>Non hai aquí ningún dato inventado nin ningunha estimación
                disfrazada de medida. O que non se puido comprobar dise, e o
                que aínda non se atopou tamén. Iso deixa ocos na pantalla,
                pero un atlas que enche os seus ocos deixa de servir para o
                único que serve un atlas, que é fiarse del.</p>
              <p>Faise <b>sen ánimo de lucro</b> e citando sempre a quen
                levantou cada dato, porque é o mínimo e porque é a condición
                coa que moitos deles nos deixaron usalo.</p>
              {/* As tres cifras non se escriben: veñen de `conta.json`, que
                  é o mesmo ficheiro que conta a pantalla. Se mañá entra
                  unha fonte nova, esta folla entérase soa. */}
              {(cifras?.categorias?.terra || cifras?.parroquias) && (
                <dl className="ins-quen-cifras">
                  {cifras?.categorias?.terra && (
                    <div><dt>{glMil(cifras.categorias.terra[0])}</dt>
                      <dd>lugares con nome</dd></div>
                  )}
                  {!!cifras?.parroquias && (
                    <div><dt>{glMil(cifras.parroquias)}</dt>
                      <dd>parroquias</dd></div>
                  )}
                  {casas.length > 0 && (
                    <div><dt>{casas.length}</dt><dd>casas detrás</dd></div>
                  )}
                </dl>
              )}
              <a className="ins-quen-ligazon" href="https://mcebral.com"
                target="_blank" rel="noopener noreferrer">
                mcebral.com
                <svg viewBox="0 0 16 16" aria-hidden="true" fill="none"
                  stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"
                  strokeLinejoin="round">
                  <path d="M6 3h7v7" /><path d="M13 3 3.4 12.6" />
                </svg>
              </a>
            </>
          ) : (
            /* ── Grazas ─────────────────────────────────────────────────
               Este parágrafo non é cortesía. Este atlas non ten nin un dato
               propio: todo o que se ve aquí levantouno alguén antes, moitas
               veces durante décadas e case sempre sen que se lle vise o
               nome. Se hai un sitio onde ese nome ten que estar, é este.

               As casas non se escriben a man: saen de `fontes.json`, que é o
               mesmo rexistro que sostén cada cifra da pantalla. Se mañá
               entra unha fonte nova, aparece aquí soa. Unha lista de
               agradecementos escrita a man envellece, e quedar fóra dela
               despois de deixarnos usar o teu traballo sería o peor xeito
               de dar as grazas. */
            <>
              <p className="micro">Grazas</p>
              <h3>A quen o levantou antes</h3>
              <p>Aquí non hai un só dato noso. Todo o que se ve nesta pantalla
                recolleuno, mediuno, catalogouno ou gardouno alguén antes, e
                case sempre sen que se lle vise o nome: quen foi ata un
                cruceiro sacarlle unha foto, quen transcribiu un padrón do
                XIX, quen gravou unha veciña de noventa anos antes de que
                fose tarde, quen voou o país en 1956, quen contou as vítimas
                unha por unha para que non quedasen en cifra.</p>
              {/* Se a folla de fontes aínda non chegou non se escribe «0
                  casas»: unha cifra que só quere dicir que o ficheiro tarda
                  léese como se non houbese ninguén detrás. Cala e xa
                  aparecerá. */}
              {casas.length > 0 && (<>
                <p className="ins-quen-listaxe-tit">
                  {casas.length === 1 ? "unha casa sostén isto"
                    : `${casas.length} casas sosteñen isto`}
                </p>
                <ul className="ins-quen-listaxe">
                  {casas.map((c) => <li key={c}>{c}</li>)}
                </ul>
              </>)}
              <p className="ins-quen-pe">Se algo do que hai aquí non che
                parece ben citado, dinolo e arránxase o mesmo día.</p>
            </>
          )}
         </div>
        </div>

        <div className="ins-quen-pes">
          {paso > 0 && (
            <button className="ins-quen-atras" onClick={() => setPaso(paso - 1)}
              aria-label="Folla anterior">atrás</button>
          )}
          {paso < TOTAL - 1 ? (
            <button className="ins-quen-seg" onClick={() => setPaso(paso + 1)}>
              grazas
            </button>
          ) : (
            <button className="ins-quen-seg ins-quen-fin" onClick={onPechar}>
              volver ao mapa
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Abaixo á dereita: os controis do mapa
   ══════════════════════════════════════════════════════════════════════ */

/**
 * Os controis do mapa: o botón das épocas, a cápsula dos fondos e o zoom.
 *
 * O fondo (lámina, satélite, relevo) volveu á súa cápsula vertical: son tres opcións que se cambian dun golpe de ollo e a
 * folla facíaas máis lentas. O botón destacado queda só para o que si
 * merece unha folla: viaxar no tempo, coa carta de Fontán de 1845, o voo
 * americano, o SIGPAC e as ortofotos PNOA ano a ano.
 */
export function Controis({ onZoom, onNorte, apartado, fondo, compara }: {
  onZoom: (d: 1 | -1) => void;
  onNorte: () => void;
  apartado: boolean;
  /** O fondo do mapa: escóllese UN. */
  fondo?: { activo: string; opcions: { id: string; nome: string; nota: string }[];
    onEscoller: (id: string) => void };
  /** A comparación: `activa` é a capa escollida ou null (sen comparar).
   *  As `destacadas` levan nome e nota; os `anos` son as ortofotos PNOA,
   *  que van nun despregable. O `modo` di como se ve: partida co divisor
   *  ou coa época cubrindo o mapa enteiro (o mesmo sitio). */
  compara?: {
    activa: string | null;
    modo: "dividida" | "enteiro";
    onModo: (m: "dividida" | "enteiro") => void;
    destacadas: { id: string; ano: string; nome: string; nota: string }[];
    anos: { id: string; ano: string; nota?: string }[];
    onEscoller: (id: string | null) => void;
  };
}) {
  const [aberto, setAberto] = useState(false);
  const folla = useRef<HTMLDivElement>(null);
  const caixa = useRef<HTMLDivElement>(null);
  const asa = useAsa(caixa, 160);

  /* Péchase premendo fóra ou co escape, coma calquera folla desta casa. */
  useEffect(() => {
    if (!aberto) return;
    const fora = (e: PointerEvent) => {
      if (!folla.current?.contains(e.target as Node)) setAberto(false);
    };
    const tecla = (e: KeyboardEvent) => { if (e.key === "Escape") setAberto(false); };
    window.addEventListener("pointerdown", fora);
    window.addEventListener("keydown", tecla);
    return () => {
      window.removeEventListener("pointerdown", fora);
      window.removeEventListener("keydown", tecla);
    };
  }, [aberto]);

  /* Os tres fondos, ditos con símbolos: a folla dobrada é a lámina, o
     globo é a foto do satélite e os cumes son o relevo. */
  const ICONAS: Record<string, ReactNode> = {
    vector: (
      <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
        stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
        <path d="M9 4 4 6v14l5-2 6 2 5-2V4l-5 2-6-2Z" />
        <path d="M9 4v14" opacity=".55" />
        <path d="M15 6v14" opacity=".55" />
      </svg>
    ),
    satelite: (
      <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
        stroke="currentColor" strokeWidth="1.6">
        <circle cx="12" cy="12" r="8.5" />
        <ellipse cx="12" cy="12" rx="3.6" ry="8.5" opacity=".55" />
        <path d="M3.5 12h17" opacity=".55" />
      </svg>
    ),
    relevo: (
      <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
        stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
        <path d="m3 19 6-10 4 6.5L16 12l5 7Z" />
        <path d="m7.8 12.9 1.2 1.6 1.3-1.6" opacity=".55" />
      </svg>
    ),
  };

  const comparando = !!compara?.activa;
  const idx = fondo
    ? Math.max(0, fondo.opcions.findIndex((o) => o.id === fondo.activo)) : 0;
  return (
    <div className={`ins-controis${apartado ? " apartado" : ""}`}>
      {compara && (
        <div className="ins-mapa" ref={folla}>
          <button
            className={`ins-mapa-botn${comparando ? " comparando" : ""}${aberto ? " aberto" : ""}`}
            onClick={() => setAberto((v) => !v)}
            aria-expanded={aberto} aria-haspopup="true"
            aria-label="Viaxar no tempo: comparar o mapa de hoxe con outra época"
            title="Viaxar no tempo">
            {/* Un cadro partido en dous: o mapa vello raiado á esquerda e o
                de hoxe á dereita, co divisor no medio. */}
            <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
              stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
              <rect x="3.4" y="4.4" width="17.2" height="15.2" rx="3" />
              <path d="M12 2.4v19.2" />
              <path d="M6.2 8.6h3 M6.2 12h3 M6.2 15.4h3" opacity=".55" />
              <circle cx="16.4" cy="12" r="2" opacity=".55" />
            </svg>
            {comparando && <i className="ins-mapa-badexo" aria-hidden="true" />}
            <b className="ins-rotulo">Tempo</b>
          </button>

          {aberto && (<>
            {/* ## O veo, que só existe no teléfono
                Esta folla mide catrocentos e pico e abríase enriba dun
                mapa que xa tiña, no mesmo palmo, a lingüeta da sección, a
                tarxeta da escala, o carril dos fondos e a folla das capas.
                Na captura vense as cinco cousas
                amontoadas.

                A saída non é buscarlle un oco: non o hai. É dicir o que
                esta folla xa é, que é unha decisión que ocupa a pantalla
                mentres se toma. Con veo detrás non hai nada que poida
                chocar con ela, e péchase premendo fóra, coma sempre. */}
            <button className="ins-mapa-veo" aria-label="Pechar a viaxe no tempo"
              onClick={() => setAberto(false)} />
            <div className="cristal-fondo ins-mapa-folla" role="menu"
              aria-label="Comparar con outra época" ref={caixa}
              style={asa.alto
                ? ({ "--alto-man": `${asa.alto}px` } as React.CSSProperties)
                : undefined}>
              <Asa props={asa.props} que="a folla do tempo" />
              <header className="ins-mapa-cab">
                <p className="ins-mapa-micro">Viaxar no tempo</p>
                <h4>Comparar co mapa de hoxe</h4>
                <button className="ins-mapa-x" onClick={() => setAberto(false)}
                  aria-label="Pechar a viaxe no tempo">×</button>
              </header>

              {/* Como se ve: partida co divisor, ou a época cubrindo o
                  mapa enteiro. O vello deslizador do «mesmo sitio» vive
                  agora aquí, como decisión e non como control solto. */}
              {/* Dúas opcións nunha fila e non dúas filas cunha descrición
                  cada unha. A folla medía cincocentos píxeles de alto e
                  tapaba medio mapa; a escolla é entre dous debuxos que se
                  entenden vendo o debuxo, así que a descrición sobra. */}
              <div className="ins-modo" role="radiogroup" aria-label="Como se ve a comparación">
                <button className="ins-modo-op" role="radio"
                  title="Hoxe a un lado e a época ao outro, cun divisor que se arrastra"
                  aria-checked={compara.modo === "dividida"}
                  onClick={() => compara.onModo("dividida")}>
                  <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
                    stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
                    <rect x="3.4" y="5" width="17.2" height="14" rx="2.6" />
                    <path d="M12 3.2v17.6" />
                  </svg>
                  <b>Dividida</b>
                </button>
                <button className="ins-modo-op" role="radio"
                  title="A época cobre o mapa enteiro, no mesmo encadre"
                  aria-checked={compara.modo === "enteiro"}
                  onClick={() => compara.onModo("enteiro")}>
                  <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
                    stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round">
                    <rect x="3.4" y="5" width="17.2" height="14" rx="2.6" />
                    <path d="M7 9.2h6 M7 12.4h8 M7 15.6h4" opacity=".55" />
                  </svg>
                  <b>O mesmo sitio</b>
                </button>
              </div>

              <div className="ins-epocas">
                <p className="ins-mapa-micro">A época</p>
                {/* O oco non é noso. Entre 2004 e 2011 o PNOA voou España
                    por bloques e ningún deses anos cubriu Galicia enteira:
                    quen escolle un deles e ve media pantalla baleira ten
                    que saber que o que falta é o voo, non a imaxe. Os anos
                    parciais dinno na súa liña, e isto dío unha vez. */}
                <p className="ins-mapa-aviso">Os anos marcados como voo
                  parcial son os que o PNOA non voou enteiros sobre Galicia.
                  O que falta nun deles é o voo, non a imaxe.</p>
                {compara.destacadas.map((o) => (
                  <button key={o.id} className="ins-epoca" role="menuitemradio"
                    aria-checked={compara.activa === o.id}
                    onClick={() => { compara.onEscoller(o.id); setAberto(false); }}>
                    <span className="ins-epoca-ano">{o.ano}</span>
                    <span className="ins-epoca-texto">
                      <b>{o.nome}</b>
                      <small>{o.nota}</small>
                    </span>
                    <i className="ins-mapa-pinga" aria-hidden="true" />
                  </button>
                ))}
                {!!compara.anos.length && (() => {
                  const pnoa = compara.anos.find((o) => o.id === compara.activa);
                  return (
                    <label className={`ins-epoca ins-epoca-pnoa${pnoa ? " acesa" : ""}`}>
                      <span className="ins-epoca-ano">{pnoa ? pnoa.ano : "PNOA"}</span>
                      <span className="ins-epoca-texto">
                        <b>Ortofoto PNOA</b>
                        <small>{pnoa?.nota ?? "a foto real do país, ano a ano"}</small>
                      </span>
                      <span className="ins-despregable">
                        <select value={pnoa?.id ?? ""}
                          aria-label="Escoller o ano da ortofoto PNOA"
                          onChange={(e) => {
                            if (e.target.value) {
                              compara.onEscoller(e.target.value);
                              setAberto(false);
                            }
                          }}>
                          <option value="" disabled>ano</option>
                          {compara.anos.map((o) => (
                            <option key={o.id} value={o.id}>{o.ano}</option>
                          ))}
                        </select>
                        <svg viewBox="0 0 12 12" aria-hidden="true" fill="none"
                          stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
                          <path d="m3 4.6 3 3 3-3" />
                        </svg>
                      </span>
                    </label>
                  );
                })()}
              </div>
              {comparando && (
                <button className="ins-mapa-quitar"
                  onClick={() => { compara.onEscoller(null); setAberto(false); }}>
                  Quitar a comparación
                </button>
              )}
            </div>
          </>)}
        </div>
      )}

      {fondo && (
        <div className="cristal ins-fondo" role="group" aria-label="O fondo do mapa"
          style={{ "--idx": idx } as React.CSSProperties}>
          <i className="ins-fondo-burb" aria-hidden="true" />
          {fondo.opcions.map((o) => (
            <button key={o.id} aria-pressed={fondo.activo === o.id}
              aria-label={`Fondo: ${o.nome}`}
              title={`${o.nome} · ${o.nota}`} onClick={() => fondo.onEscoller(o.id)}>
              {ICONAS[o.id]}
              {/* O nome do fondo, visible no teléfono. Tres iconas sen
                  rótulo (unha folla, un globo e uns cumes) non din
                  «lámina, satélite, relevo» a ninguén que non o saiba xa. */}
              <b className="ins-rotulo">{o.nome}</b>
            </button>
          ))}
        </div>
      )}

      <div className="cristal ins-zoom">
        <button onClick={() => onZoom(1)} aria-label="Achegar">+</button>
        <button onClick={() => onZoom(-1)} aria-label="Afastar">−</button>
        <button onClick={onNorte} aria-label="Volver ao norte">
          <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
            stroke="currentColor" strokeWidth="1.5">
            <circle cx="12" cy="12" r="8.5" />
            <path d="M12 6.5 L14.4 13 L12 11.6 L9.6 13 Z" fill="currentColor" />
          </svg>
        </button>
      </div>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O dossier
   ══════════════════════════════════════════════════════════════════════ */

/**
 * A folla da dereita. Segue tendo **un só inquilino**.
 *
 * O handoff non o di, pero é a lección que custou cara aquí: catro tarxetas
 * abertas á vez e unha delas baleira porque quedara medio tapada. A folla
 * ten o aspecto do handoff (420 px, cristal, redondeada só pola esquerda
 * porque é o lado que non toca o bordo) e a regra de antes.
 */
export function Dossier({
  aberto, titulo, onPechar, children,
}: {
  aberto: boolean;
  titulo: string;
  onPechar: () => void;
  children: ReactNode;
}) {
  const caixa = useRef<HTMLDivElement>(null);
  /* No teléfono a ficha é unha folla de abaixo, e como tal ten asa: o alto
     bo dunha ficha depende de se se está a lela ou de se se está a mirar
     onde cae no mapa o que se le. No escritorio é unha columna que vai de
     arriba abaixo, así que nin hai asa nin ten sentido. */
  const folla = useRef<HTMLElement>(null);
  const asa = useAsa(folla, 140);
  useEffect(() => { caixa.current?.scrollTo({ top: 0 }); }, [titulo]);
  useEffect(() => {
    if (!aberto) return;
    const f = (e: KeyboardEvent) => { if (e.key === "Escape") onPechar(); };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, [aberto, onPechar]);

  /* ## O que se desprega ponse á vista
   *
   * A outra metade da mesma idea. A ficha crece soa cando hai algo
   * despregado dentro (iso faino o CSS, mirando se hai algún control
   * aberto), pero medrar non abonda: se premo «Ver a lista» ao pé dun
   * bloque, a lista ábrese DEBAIXO do botón, que adoita estar no fondo do
   * que se ve, e o que acabo de pedir nace fóra da vista.
   *
   * Así que despois de despregar, o que se despregou vén ao seu sitio.
   * Escóitase o clic na folla enteira e non bloque a bloque: hai sete
   * controis destes espallados pola ficha e polos paneis das lentes, e a
   * regra é a mesma para todos.
   *
   * O `requestAnimationFrame` non é adorno: no momento do clic o atributo
   * aínda di o valor vello e o contido novo aínda non se pintou. */
  useEffect(() => {
    const c = caixa.current;
    if (!c) return;
    const f = (e: Event) => {
      const b = (e.target as Element)?.closest?.("[aria-expanded]");
      if (!b || !c.contains(b)) return;
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (b.getAttribute("aria-expanded") !== "true") return;
        b.scrollIntoView({ block: "nearest", behavior:
          window.matchMedia("(prefers-reduced-motion: reduce)").matches
            ? "auto" : "smooth" });
      }));
    };
    c.addEventListener("click", f);
    return () => c.removeEventListener("click", f);
  }, []);

  return (
    <section className={`cristal-fondo ins-dossier${aberto ? " aberto" : ""}`}
      aria-label={titulo} inert={!aberto} ref={folla}
      style={asa.alto
        ? ({ "--alto-man": `${asa.alto}px` } as React.CSSProperties) : undefined}>
      <Asa props={asa.props} que="a ficha" />
      <button className="ins-pechar" onClick={onPechar}
        aria-label={`Pechar ${titulo.toLowerCase()}`}>×</button>
      <div className="ins-dossier-corpo rolar" ref={caixa}>{children}</div>
    </section>
  );
}

/**
 * A lingüeta que devolve a folla pechada.
 *
 * Pechar o dossier era unha porta dun só sentido: para volver había que
 * adiviñar que se abría cambiando de lente ou premendo un concello. Esta
 * lingüeta vive no bordo dereito e só sae cando hai algo que reabrir.
 */
export function Lingueta({ titulo, onAbrir }: {
  titulo: string;
  onAbrir: () => void;
}) {
  return (
    <button className="cristal ins-lingueta" onClick={onAbrir}
      title={`Abrir ${titulo}`} aria-label={`Abrir ${titulo}`}>
      <svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
        stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"
        strokeLinejoin="round">
        <path d="m14 6-6 6 6 6" />
      </svg>
      <span>{titulo}</span>
      {/* No teléfono o nome da lente xa está arriba, na barra da marca, e
          repetido aquí abaixo parecía un botón de volver atrás. Aquí o
          que fai falta saber non é de que sección é, que xa se sabe:
          é que isto ABRE algo que se pode ler. */}
      <span className="ins-lingueta-movil">Ler a sección</span>
    </button>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Abaixo á esquerda: escala e atribución
   ══════════════════════════════════════════════════════════════════════ */

/**
 * A escala, calculada da proxección e non escrita.
 *
 * Un mapa sen escala é un debuxo. E unha escala escrita a man é peor ca
 * ningunha, porque afirma unha distancia que ninguén mediu: aquí sae dos
 * metros por píxel que dá MapLibre no zoom e na latitude do momento.
 */
export function Escala({ metros, ancho, atribucion, onFontes }: {
  metros: number | null;
  ancho: number;
  atribucion: string;
  /** Abrir o rexistro de fontes. A liña promete «no rexistro»: isto é o
   *  que fai que a promesa se cumpra. */
  onFontes?: () => void;
}) {
  return (
    <div className="ins-escala">
      {metros !== null && (
        <div className="ins-regra" aria-label={`Escala: ${metros} metros`}>
          <i style={{ width: `${ancho}px` }} />
          <span>
            {metros >= 1000
              ? `${(metros / 1000).toLocaleString("gl-ES")} km`
              : `${metros} m`}
          </span>
        </div>
      )}
      {/* A liña de atribución É a porta do rexistro.

          Tiña un botón propio arriba á dereita e retirouse: alí
          era unha icona que ninguén sabía o que abría. Aquí non fai falta
          adiviñar nada, porque a liña xa di «as fontes, no rexistro» e
          agora cúmpreo. Onde hai unha promesa escrita, esa é a porta. */}
      {onFontes ? (
        <button className="ins-atrib ins-atrib-porta" onClick={onFontes}
          title="Abrir o rexistro de fontes"
          aria-label="De onde sae cada dato: abrir o rexistro de fontes">
          {atribucion}
        </button>
      ) : <p className="ins-atrib">{atribucion}</p>}
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   A tira de cobertura
   ══════════════════════════════════════════════════════════════════════

   Vinte e dúas celas, unha por fonte, en tres estados:

     chea            hai algo
     oco con bordo   buscouse e non hai nada
     bordo punteado  aínda non se mirou aquí

   **A segunda e a terceira non son o mesmo, e esa é a razón de que isto
   exista.** Un concello sen museos e un concello onde ninguén mirou os
   museos vense igual nunha ficha corrente: as dúas non din nada. Aquí
   distínguense, e a diferenza é toda a diferenza que hai entre «non hai» e
   «non sei».

   Este proxecto ten 2.129 afirmacións explícitas de ausencia gardadas, e
   ata hoxe non se vían en ningures. Eran o traballo máis caro que se fixo e
   o único que non se ensinaba.

   A cor non é o único sinal: cada estado ten a súa forma, e a lenda dío coa
   mesma forma. En branco e negro segue lendo. */
export function TiraCobertura({ fontes, meu, aberta, onAbrir }: {
  fontes: Record<string, { etiqueta: string; completa: boolean }>;
  meu: Record<string, { n: number; estado: string }>;
  aberta: boolean;
  onAbrir: () => void;
}) {
  const celas = Object.entries(fontes).map(([id, f]) => ({
    id, etiqueta: f.etiqueta,
    estado: meu[id]?.estado ?? "sen_colleitar",
    n: meu[id]?.n ?? 0,
  }));
  const hai = celas.filter((c) => c.estado === "hai").length;
  const baleiro = celas.filter((c) => c.estado === "baleiro").length;
  const sen = celas.length - hai - baleiro;

  return (
    <div className="cob">
      <button className="cob-tira" onClick={onAbrir} aria-expanded={aberta}
        aria-label={`Cobertura: ${hai} fontes con datos, ${baleiro} buscadas `
          + `sen resultado, ${sen} aínda sen mirar. Preme para ver o detalle.`}>
        {celas.map((c) => (
          <i key={c.id} className={`cob-cela cob-${c.estado}`}
            title={`${c.etiqueta}: ${
              c.estado === "hai" ? `${c.n}`
                : c.estado === "baleiro" ? "buscouse e non hai nada"
                  : "aínda non se mirou aquí"}`} />
        ))}
      </button>

      <p className="cob-lenda">
        <span><i className="cob-cela cob-hai" aria-hidden="true" />{hai} hai</span>
        <span><i className="cob-cela cob-baleiro" aria-hidden="true" />
          {baleiro} buscouse, nada</span>
        {sen > 0 && (
          <span><i className="cob-cela cob-sen_colleitar" aria-hidden="true" />
            {sen} sen mirar</span>
        )}
      </p>

      {aberta && (
        <ul className="cob-detalle">
          {celas.map((c) => (
            <li key={c.id} className={`cob-fila cob-f-${c.estado}`}>
              <i className={`cob-cela cob-${c.estado}`} aria-hidden="true" />
              <b>{c.etiqueta}</b>
              <span>{c.estado === "hai" ? c.n.toLocaleString("gl-ES")
                : c.estado === "baleiro" ? "buscouse e non hai nada"
                  : "aínda non se mirou aquí"}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O caixón de evidencia
   ══════════════════════════════════════════════════════════════════════

   De calquera afirmación á súa fonte nun clic.

   Este proxecto leva escrito desde o primeiro día que **unha fonte é sempre
   alcanzable desde unha afirmación**, e cumpríase a medias: había unha
   folla con 36 fontes e 46 pezas que as citan, e ningún dos dezasete
   bloques da ficha dicía cal era a súa. Para saber de onde saía «1.581 bens
   catalogados» había que ir a outra pantalla e adiviñalo.

   Ábrese POR RIBA do dossier, non no seu sitio: quen pregunta de onde vén
   unha cifra non quere perder a cifra de vista.

   ## A clase de evidencia leva cor E patrón

   Oficial, documental, satelital, académica, oral, lenda. As seis levan a
   súa cor e mais o seu trazo, e o trazo é o que sobrevive en branco e negro
   e sen distinguir cores. Os tokens existían en `tokens.css` desde hai
   meses e non se usaban en ningures. */

export type FonteEvidencia = {
  id: string; nome: string; autoridade?: string;
  licenza?: string; url?: string; termos?: string;
  atribucion?: string; aviso?: string;
};

/** A clase de evidencia de cada fonte, deducida do que a fonte é.
 *
 *  Non se inventa por fonte: derívase da autoridade, que é dato que xa vén
 *  na folla. Un boletín oficial é evidencia oficial; un arquivo sonoro é
 *  evidencia oral; un satélite é satelital. */
export function claseDe(f: FonteEvidencia): { id: string; nome: string } {
  const s = `${f.autoridade ?? ""} ${f.nome ?? ""}`.toLowerCase();
  if (/nasa|copernicus|sentinel|satélite|satelite|effis|gibs|terrain/.test(s))
    return { id: "satelital", nome: "satelital" };
  if (/arquivo do patrimonio oral|apoi|museo do pobo|sonoro|oral/.test(s))
    return { id: "oral", nome: "oral" };
  if (/academia|universidad|csic|instituto da lingua/.test(s))
    return { id: "academica", nome: "académica" };
  if (/lenda|mito/.test(s))
    return { id: "lenda", nome: "lenda" };
  if (/xunta|ministerio|ign|ine|ige|boe|gazeta|dog|goberno|concello|deputaci/.test(s))
    return { id: "oficial", nome: "oficial" };
  return { id: "documental", nome: "documental" };
}

export function Evidencia({ peza, fontes, onPechar }: {
  peza: string | null;
  /** As fontes da peza, ou `null` mentres a folla vén de camiño. A
   *  diferenza importa: unha lista baleira di «esta peza non declara
   *  fonte», e iso é unha afirmación sobre o dato. Se aínda non chegou o
   *  ficheiro non se sabe nada, e non se pode dicir ningunha das dúas. */
  fontes: FonteEvidencia[] | null;
  onPechar: () => void;
}) {
  useEffect(() => {
    if (!peza) return;
    const f = (e: KeyboardEvent) => { if (e.key === "Escape") onPechar(); };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, [peza, onPechar]);

  return (
    <section className={`cristal-fondo ins-evidencia${peza ? " aberto" : ""}`}
      aria-label="De onde vén" inert={!peza}>
      <button className="ins-pechar" onClick={onPechar}
        aria-label="Pechar de onde vén">×</button>

      <div className="ins-dossier-corpo rolar">
        <p className="micro">De onde vén</p>
        {/* «As 0 fontes» é un titular que desmente o proxecto enteiro, e
            saía nos primeiros intres, mentres a folla estaba a baixar. Unha
            cifra que aínda non se sabe non se escribe. */}
        <h3>{fontes === null ? "A fonte"
          : fontes.length === 1 ? "A fonte"
          : fontes.length ? `As ${fontes.length} fontes`
          : "Sen fonte declarada"}</h3>

        {fontes === null && (
          <p className="ev-nada">Estamos a abrir a folla de fontes. Un intre.</p>
        )}

        {fontes?.length === 0 && (
          <p className="ev-nada">
            Este bloque non declara fonte. Non quere dicir que non a teña:
            quere dicir que aínda non se escribiu cal é, e ata que se escriba
            non se pode chegar a ela desde aquí.
          </p>
        )}

        {(fontes ?? []).map((f) => {
          const c = claseDe(f);
          return (
            <article className="ev" key={f.id}>
              <p className="ev-clase">
                <i className={`ev-trazo ev-${c.id}`} aria-hidden="true" />
                <span>evidencia {c.nome}</span>
              </p>
              <h4>{f.nome}</h4>
              {f.autoridade && <p className="ev-quen">{f.autoridade}</p>}
              <dl className="ev-datos">
                {f.licenza && (<><dt>licenza</dt><dd>{f.licenza}</dd></>)}
                {f.atribucion && (<><dt>como se cita</dt><dd>{f.atribucion}</dd></>)}
              </dl>
              {f.aviso && <p className="ev-aviso">{f.aviso}</p>}
              <p className="ev-ligazons">
                {f.url && (
                  <a href={f.url} target="_blank" rel="noreferrer">
                    ir á fonte orixinal
                  </a>
                )}
                {f.termos && (
                  <a href={f.termos} target="_blank" rel="noreferrer">
                    ler os termos de uso
                  </a>
                )}
              </p>
            </article>
          );
        })}

        <p className="ev-nota">
          Unha fonte é sempre alcanzable desde unha afirmación. O que non se
          sabe, dise.
        </p>
      </div>
    </section>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O divisor: hoxe contra 1956
   ══════════════════════════════════════════════════════════════════════

   Un divisor que se arrastra, e a cada lado un mapa distinto.

   **O prototipo finxe isto cun filtro.** Aplica
   `backdrop-filter: sepia(.7) grayscale(.35)` á metade dereita, e o que se
   ve é o mapa de hoxe tinguido de marrón. Iso non compara nada: é o mesmo
   sitio na mesma data con outra cor.

   Aquí a metade dereita é o voo americano de 1956 de verdade, que xa se
   serve. A concentración parcelaria, o eucalipto e os encoros están a un
   lado e non ao outro, e iso é o que hai que poder ver.

   O divisor non move o mapa: recorta a capa de 1956, que xa está debuxada
   por riba. Así os dous lados son o mesmo encadre exacto, que é a condición
   de que unha comparación sexa unha comparación. */
export function Divisor({ x, onX, aceso, etiqueta }: {
  x: number;
  onX: (x: number) => void;
  aceso: boolean;
  /** O que hai á dereita do corte: «1956 · voo americano», «1845 · carta
   *  de Fontán»… Dinámico porque agora hai máis dunha época coa que
   *  comparar, e un rótulo fixo mentiría en todas menos nunha. */
  etiqueta: string;
}) {
  const arrastrando = useRef(false);

  useEffect(() => {
    if (!aceso) return;
    const mover = (e: PointerEvent) => {
      if (!arrastrando.current) return;
      onX(Math.max(4, Math.min(96, (e.clientX / window.innerWidth) * 100)));
    };
    const soltar = () => { arrastrando.current = false; };
    window.addEventListener("pointermove", mover);
    window.addEventListener("pointerup", soltar);
    return () => {
      window.removeEventListener("pointermove", mover);
      window.removeEventListener("pointerup", soltar);
    };
  }, [aceso, onX]);

  if (!aceso) return null;
  return (
    <div className="ins-divisor" style={{ left: `${x}%` }}>
      <span className="ins-div-etiq ins-div-esq">hoxe</span>
      <button className="ins-div-asa"
        onPointerDown={() => { arrastrando.current = true; }}
        onKeyDown={(e) => {
          // Co teclado tamén: catro por cento por pulsación.
          if (e.key === "ArrowLeft") onX(Math.max(4, x - 4));
          if (e.key === "ArrowRight") onX(Math.min(96, x + 4));
        }}
        aria-label={`Divisor entre hoxe e ${etiqueta}, ao ${Math.round(x)} por cento`}
        role="slider" aria-valuenow={Math.round(x)}
        aria-valuemin={4} aria-valuemax={96}>
        <i aria-hidden="true" />
      </button>
      <span className="ins-div-etiq ins-div-der">{etiqueta}</span>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O coach de tres pasos
   ══════════════════════════════════════════════════════════════════════

   Tres tarxetas, unha vez, e non volve.

   Isto non é un tutorial: son as tres cousas que esta pantalla fai e que
   ninguén adiviña mirándoa. Que un concello se pode premer, que as lentes
   son preguntas distintas á mesma terra, e que a barra de abaixo move o
   mapa de verdade.

   **Non se pon un veo negro por riba de todo.** Un coach que bloquea a
   pantalla obriga a lelo, e o que consegue é que se peche sen ler. Aquí a
   tarxeta é pequena, vai nunha esquina que non tapa nada e péchase co
   escape ou premendo fóra.

   Lémbrase que xa se viu. Quen volve non ten que volver despedilo. */
export function Coach({ paso, total, titulo, corpo, sinal, onSeguinte,
  onAtras, onPechar }: {
  paso: number; total: number;
  titulo: string; corpo: string;
  /** A que peza apunta este paso. O Atlas úsao para esborrar o resto da
   *  pantalla; aquí úsase para outra cousa: para APARTARSE dela. */
  sinal?: string;
  onSeguinte: () => void; onAtras: () => void; onPechar: () => void;
}) {
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (e.key === "Escape") onPechar();
      if (e.key === "Enter" || e.key === "ArrowRight") onSeguinte();
      if (e.key === "ArrowLeft") onAtras();
    };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, [onPechar, onSeguinte, onAtras]);

  /* ## A tarxeta apártase do que sinala
   *
   * O coach vivía sempre no mesmo sitio, abaixo no medio. E o paso das
   * capas fala da folla de abaixo, que é exactamente onde estaba: no
   * teléfono tapaba enteiro o que acababa de dicir que mirases.
   *
   * Non se resolve cun sitio mellor, porque non o hai: as pezas das que
   * fala están arriba, abaixo e á dereita. Resólvese medindo. Míranse as
   * dúas colocacións posibles, cóntase canto se solaparía a tarxeta coa
   * peza en cada unha, e vaise á que menos tape. Cando non sinala nada
   * (os dous últimos pasos) queda abaixo, que é onde estivo sempre.
   *
   * Mídese despois de pintar e coa tarxeta real, non cun alto suposto: o
   * texto de cada paso ten o seu tamaño e a diferenza entre o paso curto e
   * o longo son sesenta píxeles. */
  const caixa = useRef<HTMLDivElement>(null);
  const [arriba, setArriba] = useState(false);
  useLayoutEffect(() => {
    const c = caixa.current;
    /* A PRIMEIRA QUE SE VEXA, non a primeira que exista. A lista de
       selectores ten unha peza por disposición (unha do escritorio e outra
       do teléfono), e a que non toca está apagada: collendo a primeira que
       existe medíase unha caixa de cero por cero e a tarxeta quedaba onde
       estaba. */
    const alvo = sinal
      ? sinal.split(",").map((s) => document.querySelector(s.trim()))
        .find((e) => !!e && e.getBoundingClientRect().height > 0)
      : null;
    if (!c || !alvo) { setArriba(false); return; }
    const r = alvo.getBoundingClientRect();
    const alto = c.getBoundingClientRect().height;
    const H = window.innerHeight;
    /* Onde quedaría o teito da tarxeta nunha colocación e na outra. Os
       números son os mesmos que escribe o CSS. */
    const teitoAbaixo = H - 92 - alto;
    const teitoArriba = 88;
    const tapa = (teito: number) =>
      Math.max(0, Math.min(teito + alto, r.bottom) - Math.max(teito, r.top));
    setArriba(tapa(teitoArriba) < tapa(teitoAbaixo));
  }, [paso, sinal, titulo, corpo]);

  return (
    <>
      <div className={`cristal-fondo ins-coach${arriba ? " arriba" : ""}`}
        role="dialog" aria-label="Como se usa isto" key={paso} ref={caixa}>
        <div className="ins-coach-pasos" aria-hidden="true">
          {Array.from({ length: total }, (_, i) => (
            <i key={i} className={i === paso ? "aquí" : i < paso ? "feito" : ""} />
          ))}
        </div>
        <p className="ins-coach-conta">{paso + 1} de {total}</p>
        <h3>{titulo}</h3>
        <p>{corpo}</p>
        {/* O botón que remata vai á DEREITA, onde estivo «seguinte» os seis
            pasos anteriores. Estaba á esquerda, no sitio de «saltar», e
            despois de premer seis veces á dereita o derradeiro paso pedía
            cruzar a tarxeta para rematar; e por riba ía en gris de acción
            secundaria, cando rematar o titorial é a acción principal do
            paso. */}
        <div className="ins-coach-pes">
          {paso < total - 1 && (
            <button className="ins-coach-fóra" onClick={onPechar}>saltar</button>
          )}
          <div className="ins-coach-mover">
            {paso > 0 && (
              <button className="ins-coach-atras" onClick={onAtras}
                aria-label="Paso anterior">atrás</button>
            )}
            {paso < total - 1 ? (
              <button className="ins-coach-seg" onClick={onSeguinte}>
                seguinte
              </button>
            ) : (
              <button className="ins-coach-seg ins-coach-fin" onClick={onPechar}>
                xa está
              </button>
            )}
          </div>
        </div>
      </div>
    </>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   A etiqueta dun punto
   ══════════════════════════════════════════════════════════════════════

   Premer un muíño abría unha folla de 420 por 900 para ensinar tres liñas.
   O resto era un rectángulo gris baleiro, e ademais tapaba o mapa que
   acababas de premer.

   **Unha tarxeta que se abre para non dicir nada é peor ca non abrirse.**
   Aquí é unha etiqueta pequena, ancorada abaixo, coa cor da súa capa e un
   botón á fonte se a hai. */
export function EtiquetaPunto({ punto, onPechar, onFonte }: {
  punto: { n: string; s?: string; capa: string; cor: string; url?: string } | null;
  onPechar: () => void;
  onFonte?: () => void;
}) {
  if (!punto) return null;
  return (
    // A clave é o nome: cambiar de punto é volver entrar, e a etiqueta
    // reanímase para dicir que o que se le cambiou.
    <div className="cristal ins-punto" role="status" key={punto.n}>
      <span className="ins-punto-bolo"
        style={{ "--cor": punto.cor } as React.CSSProperties}
        aria-hidden="true" />
      <span className="ins-punto-texto">
        <b>{punto.n}</b>
        <small>{[punto.s, punto.capa].filter(Boolean).join(" · ")}</small>
      </span>
      {punto.url && (
        <a className="ins-punto-fonte" href={punto.url}
          target="_blank" rel="noreferrer">ir á fonte</a>
      )}
      {!punto.url && onFonte && (
        <button className="ins-punto-fonte" onClick={onFonte}>de onde vén</button>
      )}
      <button className="ins-punto-x" onClick={onPechar} aria-label="Pechar">×</button>
    </div>
  );
}
