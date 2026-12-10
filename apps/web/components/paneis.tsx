/**
 * Os paneis de cada categoría.
 *
 * Estaban dentro de `Atlas.tsx`, que tiña 2.925 liñas nun só ficheiro. Iso
 * non era un problema de gusto: era que **todo se cargaba sempre**. Quen
 * abría o mapa baixaba tamén a sala de mapas antigos, o buscador da fala e
 * os cinco paneis, aínda que non premese en ningún.
 *
 * Sácanse aquí para poder pedilos cando fagan falta. É o paso previo, e sen
 * el non caben as superficies novas: unha sala de museo con zoom profundo
 * pesa moito máis ca isto, e non pode baixar coa portada.
 *
 * Todos son de presentación: reciben o que teñen que ensinar e avisan de
 * onde se premeu. Ningún garda estado nin pide datos.
 */
"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  CAPAS, CORES_FALA, COR_FALA_RESTO, LENDAS_COR, LENDAS_NOME,
  DESTACADOS, OFICIOS, chan, citar,
} from "@/lib/atlas";
import type {
  Alpi, ConceptoAlpi, Conta, EstadoConcello, Fala, FitoHistorico, FollaFontes,
  Lenda,
  MapaAntigo,
  Destacados, LugarDestacado, Persoa, Punto, Sendas, SerMitico, Vinedo,
} from "@/lib/atlas";
import { BarrasNome, TINTA } from "./figuras";
import { FichaCapa, TEXTOS, type DatosFicha } from "./fichas";
import { gl, reconto } from "@/lib/frases";


/* As `Pastillas` morreron aquí: eran o mesmo conmutador que a columna de
   capas, dito dúas veces. As cifras que levaban viven agora nos chips das
   capas, que é onde se acende a cousa contada. */

/**
 * A Nosa Historia, época a época.
 *
 * A regra que ordena isto é unha e cúmprese enteira: **cada feito vive na
 * época na que PASOU, non na época da que fala**. A escavación de Santa
 * Trega é un feito de 1914 e sae en comezos do século XX, aínda que o que
 * desenterrase fose un castro. Antes vivía na época castrexa, e ao ordenar
 * por ano a cabeceira «O mundo castrexo» aparecía esparexida entre a
 * emigración e hoxe.
 *
 * A barra do tempo morreu. A navegación é esta lista, e o mapa leva un
 * cadro co ano e o feito escollido.
 */
export function PanelHistoria({ fitos, mapas, ano, onFontan,
  onFito, onMapa }: {
  fitos: FitoHistorico[]; mapas: MapaAntigo[]; ano: number;
  onFontan: () => void;
  onFito: (f: FitoHistorico) => void; onMapa: (i: number) => void;
}) {
  // Os grupos, na orde do corpus. Un fito sen período (os nove vellos de
  // reserva) cae nun grupo sen cabeceira.
  const grupos: { nome: string; fitos: FitoHistorico[] }[] = [];
  for (const f of [...fitos].sort((a, b) => a.ano - b.ano)) {
    const nome = f.periodo_nome ?? "";
    const g = grupos[grupos.length - 1];
    if (g && g.nome === nome) g.fitos.push(f);
    else grupos.push({ nome, fitos: [f] });
  }
  const anoDe = (a: number) => (a < 0 ? `${-a} a.C.` : String(a));
  // O último fito que xa pasou é o aceso.
  const aceso = [...fitos].sort((a, b) => a.ano - b.ano)
    .filter((f) => f.ano <= ano).slice(-1)[0];

  return (
    <>
      <header className="panel-intro">
        <p className="micro">A Nosa Historia</p>
        <h3>{fitos.length ? `${fitos.length} feitos comprobados` : "A historia"}</h3>
        <p className="intro">Época a época. Preme calquera feito e o mapa vai
          ao seu lugar. Cada dato leva a súa fonte.</p>
      </header>

      {grupos.map((g) => (
        <section className="hist-grupo" key={g.nome || "resto"}>
          {g.nome && (
            <p className="dest-cab">
              <span>{g.nome}</span>
              <em>{`${anoDe(g.fitos[0].ano)} a ${anoDe(g.fitos[g.fitos.length - 1].ano)}`}</em>
            </p>
          )}
          {g.fitos.map((f, i) => (
            <button key={`${f.ano}-${i}`}
              className={`hist-fito${f === aceso ? " activa" : ""}`}
              onClick={() => onFito(f)}>
              <span className="hist-ano">{anoDe(f.ano)}</span>
              {f.imaxes?.[0]?.url
                ? <img className="hist-foto" src={f.imaxes[0].url.replace("width=900", "width=160")}
                    alt="" loading="lazy"
                    onError={(e) => { (e.target as HTMLElement).style.visibility = "hidden"; }} />
                : <span className="hist-foto hist-sen" aria-hidden="true" />}
              <span className="hist-texto">
                <b>{f.titulo}</b>
                {f.lugares?.[0]?.nome && <small>{f.lugares[0].nome}</small>}
              </span>
            </button>
          ))}
        </section>
      ))}

      {/* ── A mapoteca ─────────────────────────────────────────────── */}
      <section className="hist-grupo">
        <p className="dest-cab">
          <span>A mapoteca</span>
          <em>{gl(mapas.length)} mapas antigos</em>
        </p>
        <p className="intro">Do mapamundi Cotton de 1025 á carta de Fontán.
          Preme calquera para velo grande.</p>
        <div className="tira">
          {mapas.slice(0, 24).map((m, i) => (
            <figure key={m.i}>
              {/* O alt da imaxe xa nomea o botón para un lector de
                  pantalla; aquí dise o que FAI, non só o que se ve. */}
              <button className="marco" onClick={() => onMapa(i)}
                aria-label={`Abrir ${m.t.replace(/\.(png|jpe?g)$/i, "")} a pantalla completa`}>
                <img src={m.i} alt="" loading="lazy" />
              </button>
              <figcaption>
                <span className="ano">{m.d || "s. d."}</span>{" "}
                {/* Fóra o ano repetido: o pé dicía «1125 1125 Lambert…». */}
                {m.t.replace(/\.(png|jpe?g)$/i, "").replace(/^\d{4}[.\s]+/, "").slice(0, 44)}
                <span className="fonte">{m.c}</span>
              </figcaption>
            </figure>
          ))}
        </div>
        {/* A carta de Fontán, co mesmo trato que o voo americano: o
            divisor a pantalla enteira. O catalexo (unha lupa que perseguía
            o rato) morreu por inaccesible. */}
        <button className="hist-ler" onClick={onFontan}>
          Comparar o mapa de hoxe coa carta de 1845
        </button>
      </section>
    </>
  );
}

/**
 * O panel de Cultura xa non acende nada.
 *
 * Tiña as pastillas das capas e o botón dos camiños, e iso era o mesmo
 * conmutador dúas veces: unha na columna das capas e outra aquí, con dous
 * estados que había que manter de acordo. As capas acéndense onde as
 * capas; este panel CONTA o que hai, que é o que un panel sabe facer.
 */
export function PanelCultura({ fala, onFala, alpi, onAlpi, concepto,
  onConcepto, formas, cifras, capa, datos, onEvidencia, folla }: {
  fala: Fala | null; onFala: () => void;
  alpi: Alpi | null; onAlpi: () => void;
  concepto: string | null; onConcepto: (c: string | null) => void;
  formas: { forma: string; n: number; cor: string }[];
  cifras: Conta | null;
  capa: string | null;
  datos: DatosFicha;
  onEvidencia?: (peza: string) => void;
  folla?: FollaFontes | null;
}) {
  const ficha = capa ? TEXTOS[capa] : null;
  /** Cal das dúas obras da fala está aberta. Ningunha ao entrar: as dúas
   *  portas vense enteiras e escóllese. */
  const [obra, setObra] = useState<"mapa" | "libro" | null>(null);
  return (
    <>
      <header className="panel-intro">
        <p className="micro">Cultura</p>
        <h3>O que este pobo fixo</h3>
        <p className="intro">As capas acéndense na súa lista; aquí cóntase o
          que traen e de onde vén.</p>
      </header>

      {/* A ficha da capa acesa. É o corpo do panel e non un engadido: quen
          acende unha capa está a facer unha pregunta, e isto é a resposta.

          ## A fala, e por que as dúas portas van arriba
          As dúas enquisas vivían ao final do panel, debaixo de tres
          parágrafos que explican precisamente o que fan esas dúas enquisas.
          Para usalas había que rolar ata o fondo do texto que as explica,
          que é o revés do que ten sentido. Agora as portas van xusto
          despois da entrada, ábrese a que se escolla no mesmo sitio, e o
          texto queda debaixo para quen queira lelo. */}
      {ficha
        ? <FichaCapa capa={capa} datos={datos} onEvidencia={onEvidencia}
            folla={folla}
            trasLead={capa === "fala" ? (
              <FalaPortas
                escolla={obra} onEscolla={setObra}
                alpi={alpi} onAlpi={onAlpi} concepto={concepto}
                onConcepto={onConcepto} formas={formas}
                fala={fala} onFala={onFala} />
            ) : undefined} />
        : (
          <p className="intro">Acende unha capa e aquí cóntase que é, por que
            está protexida ou por que non, e que se pode dicir con ela. Cada
            unha leva a súa fonte ao pé.</p>
        )}

      {!!cifras?.mapas && capa !== "fala" && (
        <p className="dato-solto">Hai <b>{gl(cifras.mapas)}</b> mapas antigos deste
          territorio, do mapamundi Cotton á carta de Fontán. Vense en
          {" "}<b>A Nosa Historia</b>.</p>
      )}
    </>
  );
}

/**
 * As dúas portas da fala.
 *
 * Dous botóns grandes, un por obra, que din en dúas liñas que é cada unha
 * e en que se diferencian: unha é un MAPA levantado no campo antes da
 * guerra e a outra é un LIBRO publicado en volumes. Esa diferenza é a que
 * fai que unha se poida pintar no mapa e a outra non, e é o que hai que
 * entender antes de premer.
 *
 * Ao premer, a obra ábrese aquí mesmo, debaixo dos botóns. Premer a que
 * xa está aberta péchaa: o mesmo xesto para as dúas cousas.
 */
function FalaPortas({ escolla, onEscolla, alpi, onAlpi, concepto, onConcepto,
  formas, fala, onFala }: {
  escolla: "mapa" | "libro" | null;
  onEscolla: (o: "mapa" | "libro" | null) => void;
  alpi: Alpi | null; onAlpi: () => void;
  concepto: string | null; onConcepto: (c: string | null) => void;
  formas: { forma: string; n: number; cor: string }[];
  fala: Fala | null; onFala: () => void;
}) {
  const abrir = (o: "mapa" | "libro") => {
    onEscolla(escolla === o ? null : o);
    // Pídese o dato ao abrir e non ao entrar na lente: son dous ficheiros
    // que só fan falta se alguén pregunta por eles.
    if (o === "mapa" && !alpi) onAlpi();
    if (o === "libro" && !fala) onFala();
  };
  return (
    <div className="fala-portas">
      <div className="fala-portas-par">
        <button className={`fala-porton${escolla === "mapa" ? " aberta" : ""}`}
          aria-expanded={escolla === "mapa"} onClick={() => abrir("mapa")}>
          <span className="fala-porton-selo">1934 · o mapa</span>
          <b>O que se dixo en cada punto</b>
          <small>Escolle un concepto e os cincuenta e tres puntos de enquisa
            acéndense no mapa coa cor da forma que alí se recolleu.</small>
          <i className="fala-porton-frecha" aria-hidden="true">
            <svg viewBox="0 0 16 16" fill="none" stroke="currentColor"
              strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="m6 4 4 4-4 4" />
            </svg>
          </i>
        </button>
        <button className={`fala-porton${escolla === "libro" ? " aberta" : ""}`}
          aria-expanded={escolla === "libro"} onClick={() => abrir("libro")}>
          <span className="fala-porton-selo">o libro · ALGa</span>
          <b>De cantas maneiras se di</b>
          <small>Escribe unha palabra e sae en cantas formas se di en
            Galicia, co volume e a páxina onde está o mapa impreso.</small>
          <i className="fala-porton-frecha" aria-hidden="true">
            <svg viewBox="0 0 16 16" fill="none" stroke="currentColor"
              strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="m6 4 4 4-4 4" />
            </svg>
          </i>
        </button>
      </div>
      {escolla === "mapa" && (
        <div className="fala-obra-aberta">
          <MapaDaFala alpi={alpi} concepto={concepto} onConcepto={onConcepto}
            formas={formas} onPedir={onAlpi} />
        </div>
      )}
      {escolla === "libro" && (
        <div className="fala-obra-aberta">
          <AFala fala={fala} onPedir={onFala} />
        </div>
      )}
    </div>
  );
}

/**
 * O Atlas Lingüístico Galego, e o coidado que hai que ter con el.
 *
 * A tentación era pintar as tres Galicias no mapa. Non se fai, porque os
 * datos non o permiten: o índice do ILG di que formas se recolleron para
 * cada concepto, pero non que punto de enquisa dixo cada unha. Iso está nos
 * mapas impresos. Pintar aquí unha fronteira sería inventala.
 *
 * O que si se pode facer, e vale a pena, é abrir o compendio: escribe unha
 * palabra e sae de cantas maneiras se di en Galicia. Cento seis para a
 * vulva. Noventa para salucar. E, para quen queira o mapa de verdade, o
 * volume e a páxina exactos onde está.
 */
/**
 * O mapa da fala. Escolles un concepto e os 53 puntos acéndense coa cor da
 * forma que alí se dixo.
 *
 * Este si é un mapa dialectal, e o outro compoñente de abaixo non o é: son
 * dúas obras distintas e a interface ten que deixalo claro, porque a
 * diferenza entre «isto medímolo» e «isto sabémolo do libro» é toda a
 * diferenza que ten esta plataforma.
 */
export function MapaDaFala({ alpi, concepto, onConcepto, formas, onPedir }: {
  alpi: Alpi | null; concepto: string | null;
  onConcepto: (c: string | null) => void;
  formas: { forma: string; n: number; cor: string }[];
  onPedir: () => void;
}) {
  const [q, setQ] = useState("");
  if (!alpi) {
    return (
      <button className="fala-porta" onClick={onPedir}>
        <span className="fala-porta-ano">1934</span>
        <span className="fala-porta-texto">
          <b>O mapa da fala</b>
          <small>como se dicía cada cousa, aldea por aldea, e o mapa acende
            coa túa escolla</small>
        </span>
        <svg className="fala-porta-frecha" viewBox="0 0 16 16" aria-hidden="true">
          <path d="m6 4 4 4-4 4" fill="none" stroke="currentColor"
            strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    );
  }
  const t = chan(q.trim());
  const lista = alpi.conceptos
    .filter((c) => !t || chan(c.c).includes(t))
    .sort((a, b) => b.v - a.v);
  const escollido = alpi.conceptos.find((c) => c.c === concepto);
  return (
    <div className="fala-obra">
      <header className="fala-cabeceira">
        <span className="fala-selo">O mapa · ALPI · {alpi.enquisa.cando}</span>
        <h3>Onde se dicía cada cousa</h3>
        <p className="intro">{alpi.enquisa.quen} percorreu {alpi.enquisa.puntos} lugares
          en {alpi.enquisa.cando} preguntando o nome das cousas. Escolle un e o
          mapa acende.</p>
      </header>
      <div className="fala-caixa">
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" strokeWidth="1.4" />
          <path d="M10.4 10.4 L14 14" stroke="currentColor" strokeWidth="1.4" />
        </svg>
        <input className="fala-busca" value={q} placeholder="arco iris, cereza, yerno"
          aria-label="Buscar un concepto do Atlas Lingüístico da Península Ibérica"
          onChange={(e) => setQ(e.target.value)} />
      </div>
      {/* Os 96 conceptos veñen en castelán porque así os escribiron os
          enquisadores en 1934, e reescribilos sería falsificar a fonte. O
          que si se pode facer é dicilo, en vez de deixar unha interface
          galega chea de palabras noutro idioma sen explicación. */}
      <p className="fala-nota">Os nomes dos conceptos van en castelán porque
        así se escribiron nos cadernos da enquisa. As respostas, non.</p>

      {escollido && (
        <>
          <div className="fala-lenda" role="list"
            aria-label={`Formas recollidas para ${escollido.c}`}>
            {formas.map((f) => (
              <div key={f.forma} role="listitem" className="fala-forma">
                <i style={{ background: f.cor }} />
                <span>{f.forma}</span><b>{f.n}</b>
              </div>
            ))}
          </div>
          {/* Dicía «para oír como soaba» e non hai audio en ningures: o que
              se amosa ao pasar por riba é a transcrición fonética, que se
              le. Se algún día hai gravacións, volve a frase de antes. */}
          <p className="fala-pe">{escollido.v} formas distintas
            en {escollido.n} puntos. Pasa por riba de calquera para ver a forma
            exacta e como a transcribiron.</p>
          <button className="fala-quitar" onClick={() => onConcepto(null)}>
            Apagar o mapa
          </button>
        </>
      )}

      <div className="fala-conceptos">
        {lista.slice(0, escollido ? 8 : 40).map((c) => (
          <button key={c.c} className={`fila${c.c === concepto ? " activa" : ""}`}
            aria-pressed={c.c === concepto}
            onClick={() => onConcepto(c.c === concepto ? null : c.c)}>
            <div className="ano">{c.v}</div>
            <div className="que">{c.c}<small>maneiras distintas de dicilo</small></div>
          </button>
        ))}
      </div>
      {/* Non é que non se preguntase: o cuestionario do ALPI tiña 411
          preguntas de fonética e gramática e 833 de vocabulario. O que hai
          aquí é a mostra de 103 que o CSIC publica. Dicir «non se
          preguntou» é atribuírlle á fonte un oco que é do noso recorte. */}
      {t && !lista.length && (
        <p className="intro">Iso non está entre as preguntas que o CSIC
          publica: a mostra aberta son 96 conceptos dun cuestionario moito
          máis longo.</p>
      )}
      <p className="fala-aviso">{alpi.aviso}</p>
      <p className="fala-pe">{alpi.atribucion}</p>
    </div>
  );
}

export function AFala({ fala, onPedir }: { fala: Fala | null; onPedir: () => void }) {
  const [q, setQ] = useState("");
  const termo = chan(q.trim());
  const achados = !fala || termo.length < 2 ? [] : fala.conceptos.filter(
    (c) => chan(c.c).includes(termo) || c.f.some((f) => chan(f).includes(termo)),
  ).slice(0, 24);

  if (!fala) {
    return (
      <button className="fala-porta" onClick={onPedir}>
        <span className="fala-porta-ano">ALGa</span>
        <span className="fala-porta-texto">
          <b>De cantas maneiras se di</b>
          <small>o Atlas Lingüístico Galego, palabra a palabra, co volume e
            a páxina de cada mapa</small>
        </span>
        <svg className="fala-porta-frecha" viewBox="0 0 16 16" aria-hidden="true">
          <path d="m6 4 4 4-4 4" fill="none" stroke="currentColor"
            strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    );
  }
  return (
    <div className="fala-obra">
      <header className="fala-cabeceira">
        <span className="fala-selo">O libro · ALGa
          · {fala.enquisa.desde} a {fala.enquisa.ata}</span>
        <h3>De cantas maneiras se di</h3>
        <p className="intro">{fala.conceptos.length.toLocaleString("gl-ES")} conceptos
          recollidos en {fala.enquisa.puntos} puntos entre {fala.enquisa.desde} e
          {" "}{fala.enquisa.ata}. Escribe unha palabra.</p>
      </header>
      <div className="fala-caixa">
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" strokeWidth="1.4" />
          <path d="M10.4 10.4 L14 14" stroke="currentColor" strokeWidth="1.4" />
        </svg>
        <input className="fala-busca" value={q} placeholder="lóstrego, avó, bágoa"
          aria-label="Buscar unha palabra no Atlas Lingüístico Galego"
          onChange={(e) => setQ(e.target.value)} />
      </div>
      {termo.length >= 2 && !achados.length && (
        <p className="intro">Non aparece nos volumes publicados.</p>
      )}
      {achados.map((c) => (
        <div key={`${c.v}-${c.m}-${c.c}`} className="fala-item">
          <div className="fala-cab">
            <b>{c.c}</b>
            <span>{c.f.length} formas</span>
          </div>
          <p className="fala-formas">{c.f.join(" · ")}</p>
          <p className="fala-pe">Volume {c.v}, mapa {c.m}, páxina {c.p}
            {" · "}{fala.volumes[String(c.v)]?.t}</p>
        </div>
      ))}
      <p className="fala-aviso">{fala.aviso}</p>
      <p className="fala-pe">{fala.atribucion}</p>
    </div>
  );
}

/**
 * A gastronomía píntase desde aquí.
 *
 * É a única lente sen tarxeta de capas: as zonas
 * SON a lista, así que premer «Ribeiro» na lista é o xesto natural para
 * pintar o Ribeiro no mapa. A viña e as lonxas van como filas irmás.
 */
/* ## As fotos da gastronomía morreron
 *
 * Decisión: fóra todas. Había unha foto por
 * denominación, coa súa autoría e a súa licenza, e o que facían era
 * converter un panel que serve para pintar zonas no mapa nun catálogo de
 * produtos. O panel volve ser o que ten que ser: unha lista de zonas que
 * se acenden.
 *
 * O tipo `ImaxeGastro` queda porque `gastro-imaxes.json` segue existindo e
 * segue colleitado coa súa licenza; o que non hai é sitio na pantalla onde
 * se ensine. O día que volvan, volven daquela cos seus créditos.
 */
export type ImaxeGastro = {
  f: string; u: string; paxina: string; autor: string; licenza: string;
};

export function PanelGastro({ st, viña, viñaOn, onViña, lonxasOn, onLonxas,
  dopSel, onDop, cifras, tipos, pais, mar }: {
  st: Record<string, EstadoConcello>;
  viña: Vinedo | null; viñaOn: boolean; onViña: () => void;
  lonxasOn: boolean; onLonxas: () => void;
  dopSel: string | null; onDop: (dn: string) => void;
  cifras: Conta | null;
  /** Que é cada denominación: DOP ou IXP, e de que produto. */
  tipos: Record<string, { t: string; p: string }>;
  /** As denominacións do país enteiro (Tetilla, Ternera Gallega, Mel...):
   *  non acenden zona porque a súa zona é toda Galicia. */
  pais: { n: string; t: string; p: string }[];
  /** As que se delimitan no mar e non por concellos: hoxe o mexillón. */
  mar: { n: string; t: string; p: string; onde: string }[];
}) {
  const denos: Record<string, string[]> = {};
  for (const [ine, s] of Object.entries(st)) {
    for (const d of s.dop || []) (denos[d] = denos[d] || []).push(ine);
  }
  return (
    <>
      {/* A foto da cabeceira morreu. */}
      <header className="panel-intro">
        <p className="micro">Gastronomía</p>
        <h3>O que se produce con nome</h3>
        <p className="intro">Preme unha denominación e o mapa pinta a súa
          zona, concello a concello, tal como a delimita o prego oficial.</p>
      </header>

      <button className={`fila${viñaOn ? " activa" : ""}`} onClick={onViña}
        aria-pressed={viñaOn}>
        <div className="ano">{viña ? Math.round(viña.ha / 1000) + "k" : "·"}</div>
        <div className="que">A viña que hai de verdade
          <small>{viña
            ? `${viña.parcelas.toLocaleString("gl-ES")} parcelas en ${viña.concellos} concellos`
            : "hectáreas plantadas, por concello"}</small></div>
      </button>
      {/* A denominación di onde se pode chamar Amandi a un viño. A capa do
          viñedo di onde está plantada a viña, que non é o mesmo. */}
      {viñaOn && viña && (
        <p className="intro">Isto non é a denominación, é a planta: as
          <b> {viña.ha.toLocaleString("gl-ES")} hectáreas</b> de viñedo rexistrado.
          Cámbiaselle a cor máis canta máis viña ten.</p>
      )}
      <button className={`fila${lonxasOn ? " activa" : ""}`} onClick={onLonxas}
        aria-pressed={lonxasOn}>
        <div className="ano">{cifras?.capas?.lonxas ?? "·"}</div>
        <div className="que">As lonxas
          <small>primeira venda desde 2003, porto a porto</small></div>
      </button>

      <p className="dest-cab">
        <span>As denominacións con zona</span>
        <em>{Object.keys(denos).length}</em>
      </p>
      {Object.entries(denos).sort((a, b) => b[1].length - a[1].length).map(([dn, ines]) => {
        /* «Betanzos» só non di nada: dise QUE é (DOP ou IXP) e DE QUE
           (viño da terra, pemento, queixo), que vén dos pregos. */
        const que = tipos[dn];
        return (
          <div key={dn}>
            <button className={`fila${dopSel === dn ? " activa" : ""}`}
              aria-pressed={dopSel === dn} onClick={() => onDop(dn)}>
              <div className="ano">{ines.length}</div>
              <div className="que">{dn}
                <small>{[
                  que ? `${que.t} · ${que.p}` : null,
                  dopSel === dn ? "no mapa · preme para apagala"
                    : `${ines.length} concellos`,
                ].filter(Boolean).join(" · ")}</small></div>
            </button>
          </div>
        );
      })}

      {/* As do país enteiro non se debuxan porque a súa zona É Galicia:
          pintar o mapa enteiro non distingue nada. Pero non dicilas era
          deixar fóra a Tetilla, a Ternera Gallega ou o Mel de Galicia,
          e a lista quedaba coxa. */}
      {!!pais.length && (
        <>
          <p className="dest-cab">
            <span>As do país enteiro</span>
            <em>{pais.length}</em>
          </p>
          <p className="intro">Rexistradas para toda Galicia segundo o seu
            prego: por iso non acenden unha zona no mapa.</p>
          {pais.map((d) => (
            /* Sen foto. Estas catorce non acenden zona no mapa, así que
               son unha lista para ler de arriba abaixo, e catorce fotos
               nunha lista convértena nun catálogo: o ollo vai ás fotos e
               a lista dá igual. As fotos quedan onde serven, que é ao
               premer unha denominación con zona. */
            <div key={d.n} className="fila fila-queda">
              <div className="ano">✓</div>
              <div className="que">{d.n.split(" / ")[0]}
                <small>{`${d.t} · ${d.p}`}</small></div>
            </div>
          ))}
        </>
      )}

      {/* E a que non é nin unha cousa nin a outra: o mexillón delimítase
          en rías e polígonos de bateas, non en concellos, e dicir que é
          de toda Galicia sería falso (Lugo e Ourense quedan fóra). */}
      {mar.map((d) => (
        <section key={d.n}>
          <p className="dest-cab">
            <span>A do mar</span>
            <em>{d.t}</em>
          </p>
          <div className="fila fila-queda">
            <div className="ano">≈</div>
            <div className="que">{d.n.split(" / ")[0]}
              <small>{`${d.t} · ${d.p}`}</small></div>
          </div>
          <p className="intro">{d.onde}. Non se pinta no mapa porque a súa
            zona non son concellos.</p>
        </section>
      ))}
    </>
  );
}

/**
 * O panel das lendas conta o SER, non só o topónimo.
 *
 * Premer unha clase na columna (mouras, demos, lobos) abre aquí todo o
 * que a Galipedia sabe dese ser: quen é, que fai, onde se aparece, as
 * historias que se contan. E hai seres sen topónimo, coa Santa Compaña á
 * cabeza: eses ábrense desde a lista de abaixo e non acenden nada no
 * mapa, porque un punto inventado sería mentir.
 *
 * A fonte é a Galipedia (CC BY-SA 4.0), co artigo ligado en cada ser.
 * Galicia Encantada segue fóra por non declarar licenza.
 */
/** O nome do ser, aceso en morado dentro do relato. Non é adorno ao chou:
 *  é o fío que che di de quen se está a falar en cada parágrafo. */
function acender(texto: string, nome: string): ReactNode {
  const base = nome.split("(")[0].trim().split(" ").pop() ?? nome;
  if (base.length < 4) return texto;
  const rx = new RegExp(`(${base.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}s?)`, "gi");
  const anacos = texto.split(rx);
  if (anacos.length === 1) return texto;
  return anacos.map((a, i) =>
    i % 2 === 1 ? <em className="ser-chave" key={i}>{a}</em> : a);
}

export function PanelLendas({ lendas, seres, activo, onSer }: {
  lendas: Lenda[];
  seres: SerMitico[];
  activo: SerMitico | null;
  onSer: (s: SerMitico) => void;
}) {
  /* O nome É o despregable: premelo abre a lista dos quince seres, e a
     lista de abaixo que había morreu. */
  const [listaAberta, setListaAberta] = useState(false);
  return (
    <>
      <header className="panel-intro">
        <p className="micro">Lendas · a mitoloxía galega</p>
        <button className="ser-escolla" aria-expanded={listaAberta}
          aria-label={`Ser escollido: ${activo?.nome ?? "ningún"}. Escoller outro`}
          onClick={() => setListaAberta((v) => !v)}>
          <h3>{activo ? activo.nome : "Escolle un ser"}</h3>
          <svg viewBox="0 0 16 16" aria-hidden="true" fill="none"
            stroke="currentColor" strokeWidth="1.6">
            <path d="M4 6.5 8 10.5 12 6.5" />
          </svg>
        </button>
        {listaAberta && (
          <nav className="ser-lista" aria-label="Os seres da mitoloxía">
            {seres.map((s) => (
              <button key={s.id} className={activo?.id === s.id ? "aquí" : ""}
                onClick={() => { onSer(s); setListaAberta(false); }}>
                <b>{s.nome}</b>
                <small>{s.clases.length
                  ? "con topónimos no mapa" : "só o relato"}</small>
              </button>
            ))}
          </nav>
        )}
        <p className="intro">{activo?.clases.length
          ? "Os seus topónimos están acesos no mapa, cos que a xente nomeou o país."
          : activo
            ? "Este ser non deixa topónimo: o seu sitio é o relato."
            : `${lendas.length.toLocaleString("gl-ES")} lugares levan unha lenda no nome.`}</p>
      </header>

      {activo && (
        <article className="ser">
          {activo.imaxe && (
            <figure className="ser-figura">
              <img src={activo.imaxe.url} alt={activo.nome} loading="lazy"
                onError={(e) => { (e.target as HTMLElement).parentElement!.style.display = "none"; }} />
              <figcaption>Wikimedia Commons · {activo.imaxe.licenza}</figcaption>
            </figure>
          )}
          {activo.resumo.slice(0, 8).map((p, i) => (
            <p className={i === 0 ? "ser-lead" : "ser-texto"} key={i}>
              {acender(p, activo.nome)}
            </p>
          ))}
          <p className="ser-fonte">
            <span>FONTE</span>
            <a href={activo.url} target="_blank" rel="noreferrer">
              o artigo enteiro na Galipedia
            </a>
            <i>CC BY-SA 4.0</i>
          </p>
        </article>
      )}
    </>
  );
}

/**
 * A Nosa Xente.
 *
 * Tiña tres cifras incompatibles na mesma pantalla: as pastillas sumaban
 * 5.526, o texto dicía «14.388 biografías» e prometía que se debuxaban
 * «todas». Nin era certo que se debuxasen todas (só as que teñen o oficio
 * clasificado nunha das cinco familias) nin 14.388 era o dato de hoxe.
 *
 * E o rango. Dicía «do ano 833 a hoxe» e «a máis antiga con data é a de San
 * Froilán», mentres a propia capa debuxaba a Hidacio, nado no 400, e a
 * Vímara Pérez, no 820. Un superlativo escrito a man dura ata a seguinte
 * colleita. Agora as tres cousas saen do dato.
 */
export function PanelXente({ persoas, cifras, onPersoa }: {
  persoas: Persoa[]; cifras: Conta | null;
  /** Premer unha persoa: a súa familia acesa, o voo e a etiqueta. */
  onPersoa: (i: number) => void;
}) {
  const debuxadas = persoas.length || cifras?.persoas.debuxadas || 0;
  const total = cifras?.persoas.con_lugar ?? 0;
  const anos = persoas.map((p) => p[5]).filter((a) => a > 0);
  const desde = anos.length ? Math.min(...anos) : cifras?.persoas.nac_min ?? null;
  const máis = anos.length
    ? persoas.filter((p) => p[5] === desde).map((p) => p[2])[0] : null;

  /* A lista, agrupada por familia de oficio e ordenada do máis antigo ao
   * máis novo (as persoas sen ano de nacemento pechan cada grupo, por
   * orde alfabética). Cada grupo empeza pregado: seis mil e pico filas
   * despregadas dunha vez non son unha lista, son unha parede. */
  const [abertas, setAbertas] = useState<Record<string, number>>({});
  const grupos = useMemo(() => {
    const g = new Map<string, number[]>();
    persoas.forEach((p, i) => {
      const fam = p[4];
      if (!g.has(fam)) g.set(fam, []);
      g.get(fam)!.push(i);
    });
    for (const idx of g.values()) {
      idx.sort((a, b) => {
        const pa = persoas[a], pb = persoas[b];
        if (!!pa[5] !== !!pb[5]) return pa[5] ? -1 : 1;
        return (pa[5] - pb[5]) || pa[2].localeCompare(pb[2], "gl");
      });
    }
    return [...g.entries()].sort((a, b) => b[1].length - a[1].length);
  }, [persoas]);

  return (
    <>
      <header className="panel-intro">
        <p className="micro">A Nosa Xente</p>
        <h3>Onde naceu quen fixo o país</h3>
        <p className="intro">Escolle un oficio na súa lista e o mapa acende os
          lugares onde naceron os que o
          exerceron{desde ? `, do ano ${desde} a hoxe` : ""}.</p>
      </header>
      <p className="intro">Cada punto é unha persoa no concello onde naceu,
        espallada dentro del para que non se amontoen todas no mesmo sitio.</p>
      {!!total && (
        <p className="dato-solto">Debúxanse <b>{gl(debuxadas)}</b> das
          {" "}<b>{gl(total)}</b> biografías que saben onde naceu a persoa: as
          que teñen o oficio clasificado nunha destas cinco familias. As
          demais están na ficha do seu concello.</p>
      )}
      {desde && máis && (
        <p className="dato-solto">A máis antiga con data de nacemento é a de
          {" "}<b>{máis}</b>, do ano <b>{desde}</b>.</p>
      )}

      {grupos.map(([fam, idx]) => {
        const of = OFICIOS[fam] ?? OFICIOS.letras;
        const n = abertas[fam] ?? 0;
        return (
          <section className="xente-grupo" key={fam}>
            <button className="dest-cab xente-cab"
              aria-expanded={n > 0}
              style={{ "--cor": of.cor } as React.CSSProperties}
              onClick={() => setAbertas((v) => ({ ...v, [fam]: n ? 0 : 40 }))}>
              <span><i className="xente-bolo" aria-hidden="true" />{of.nome}</span>
              <em>{gl(idx.length)}{n ? " · pregar" : ""}</em>
            </button>
            {n > 0 && idx.slice(0, n).map((i) => {
              const p = persoas[i];
              return (
                <button key={i} className="xente-fila" onClick={() => onPersoa(i)}>
                  <span className="xente-ano">{p[5] || "s. d."}</span>
                  <span className="xente-quen">
                    <b>{p[2]}</b>
                    <small>{p[3]}</small>
                  </span>
                </button>
              );
            })}
            {n > 0 && n < idx.length && (
              <button className="hist-ler xente-mais"
                onClick={() => setAbertas((v) => ({ ...v, [fam]: n + 160 }))}>
                {`Amosar máis (${gl(idx.length - n)} restantes)`}
              </button>
            )}
          </section>
        );
      })}
      <p className="fala-pe">Wikidata · CC0</p>
    </>
  );
}

/**
 * A tarxeta dun suceso da historia.
 *
 * Premer un fito abría a ficha do CONCELLO, que é como responder «Rodeiro»
 * cando alguén pregunta pola pintura da mámoa. Isto é a tarxeta do suceso:
 * o que pasou, por que importa, a curiosidade se a hai, a imaxe comprobada,
 * o lugar co que queda del, e quen o di, coa ligazón á fonte.
 */
export function PanelFito({ fito, onVoltar }: {
  fito: FitoHistorico; onVoltar: () => void;
}) {
  const dini = (a: number) => (a < 0 ? `${-a} a.C.` : String(a));
  const lg = fito.lugares?.find((l) => l.lon != null);
  const im = fito.imaxes?.[0];
  return (
    <>
      <header className="panel-intro">
        <p className="micro">
          {`A Nosa Historia · ${dini(fito.ano)}`}
          {fito.ata ? ` a ${dini(fito.ata)}` : ""}
        </p>
        <h3>{fito.titulo}</h3>
        <button className="hist-ler" onClick={onVoltar}>Volver aos feitos</button>
      </header>

      {im?.url && (
        <figure className="ser-figura">
          <img src={im.url} alt={im.descricion ?? fito.titulo} loading="lazy"
            onError={(e) => { (e.target as HTMLElement).parentElement!.style.display = "none"; }} />
          <figcaption>{im.descricion} {im.licenza ? `· ${im.licenza}` : ""}</figcaption>
        </figure>
      )}

      {fito.que_pasou && <p className="ser-lead">{fito.que_pasou}</p>}

      {fito.por_que_importa && (
        <div className="fito-bloque">
          <p className="micro">Por que importa</p>
          <p>{fito.por_que_importa}</p>
        </div>
      )}
      {fito.curiosidade && (
        <div className="fito-bloque">
          <p className="micro">A curiosidade</p>
          <p>{fito.curiosidade}</p>
        </div>
      )}
      {fito.precision && fito.precision !== "exacta" && (
        <p className="fala-nota">
          {fito.precision === "discutida"
            ? "A data está discutida."
            : "A data é aproximada."}
          {fito.nota_data ? ` ${fito.nota_data}` : ""}
        </p>
      )}

      {!!fito.lugares?.length && (
        <div className="fito-bloque">
          <p className="micro">Onde</p>
          {fito.lugares.map((l, i) => (
            <div className="fila" key={i}>
              <div className="que" style={{ flex: 1 }}>{l.nome}
                <small>{l.que_queda
                  || (l.lon != null ? "marcado no mapa, ao nivel do concello"
                    : "sen punto no mapa: pasa no país enteiro")}</small></div>
            </div>
          ))}
          {lg && <p className="fala-pe">O anel do mapa marca o concello, non o
            metro cadrado: a precisión tamén é un dato.</p>}
        </div>
      )}

      {!!fito.fontes?.length && (
        <div className="fito-bloque">
          <p className="micro">Quen o di</p>
          {fito.fontes.map((f, i) => (
            <p className="fito-fonte" key={i}>
              {f.url
                ? <a href={f.url} target="_blank" rel="noreferrer">{f.institucion}</a>
                : f.institucion}
            </p>
          ))}
        </div>
      )}
    </>
  );
}

export function SalaMapas({ mapas, idx, onIdx, onPechar }: {
  mapas: MapaAntigo[]; idx: number; onIdx: (i: number) => void; onPechar: () => void;
}) {
  const m = mapas[idx];
  return (
    <div className="sala vivo" role="dialog" aria-modal aria-label="Sala de mapas antigos">
      <button className="pechar" aria-label="Pechar" onClick={onPechar}>×</button>
      <div className="barra">
        <b>{m.d ? `${m.d} · ` : ""}{m.c}</b>
        <span className="conta">{idx + 1} de {mapas.length}</span>
      </div>
      <div className="peza"><img src={m.g || m.i} alt={m.t} /></div>
      <div className="cartela-museo">
        <div className="t">{m.t.replace(/\.(png|jpe?g)$/i, "").replace(/^\d{4}\.\s*/, "")}</div>
        <div className="m">{[m.a, m.l].filter(Boolean).join(" · ")} · Wikimedia Commons</div>
      </div>
      <div className="frechas">
        <button aria-label="Anterior"
          onClick={() => onIdx((idx - 1 + mapas.length) % mapas.length)}>‹</button>
        <button aria-label="Seguinte"
          onClick={() => onIdx((idx + 1) % mapas.length)}>›</button>
      </div>
    </div>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   A Nosa Terra
   ══════════════════════════════════════════════════════════════════════

   Esta era a única sección sen panel, e non por decisión: `terra` era o
   valor que a categoría tomaba cando **non** había panel aberto, así que
   as súas sete capas non tiñan onde ir e acabaron flotando nunha píldora
   arriba á dereita, e as tres cifras que producen, apiladas abaixo á
   esquerda, véndose unhas a través doutras.

   Coa sección e o feito de estar aberta xa separadas, terra pode ter panel
   coma as demais. E entón resulta que cada capa ten algo que dicir: canto
   hai, de onde sae e que non é. Un botón que só di «Eólicos» obriga a
   acendelo para saber que ensina.                                        */
export function PanelTerra({ capa, datos, onEvidencia, folla }: {
  capa: string | null;
  datos: DatosFicha;
  onEvidencia?: (peza: string) => void;
  folla?: FollaFontes | null;
}) {
  /* As capas de A Nosa Terra viven na súa lista, e SÓ alí (columna no
     escritorio, folla de abaixo no teléfono). Este panel tíñaas
     duplicadas: dous interruptores da mesma cousa en dous sitios é ter
     que preguntarse cal manda.

     O que si fai agora é contar a que está acesa. Antes dicía sempre o
     mesmo parágrafo, acendeses o que acendeses, e un panel que non muda
     cando muda o mapa non é un panel: é un cartel. */
  const ficha = capa ? TEXTOS[capa] : null;
  return (
    <>
      <header className="panel-intro">
        <p className="micro">A Nosa Terra</p>
        <h3>{ficha ? "O país por capas" : "O país por capas"}</h3>
        {/* Sen dicir ONDE está cada cousa. Dicía «na columna da esquerda»
            e «cos controis da dereita», e no teléfono non hai columna
            esquerda: as capas viven nunha folla de abaixo desde a ronda
            26. Un texto que describe outra pantalla fai perder máis
            tempo do que aforra, e o nome de cada peza xa a atopa. */}
        <p className="intro">O mapa é a lámina e as capas acéndense na súa
          lista, debaixo do nome da lente; o fondo (a lámina en grises, o
          satélite ou o relevo) escóllese nos tres botóns que o din. O botón
          de viaxar no tempo pon ao lado de hoxe a carta de Fontán de 1845 ou
          o voo americano de 1956.</p>
      </header>
      {ficha
        ? <FichaCapa capa={capa} datos={datos} onEvidencia={onEvidencia}
          folla={folla} />
        : (
          <p className="intro">Acende unha capa na súa lista e aquí cóntase
            que é, de onde sae e que se pode e que non se pode dicir con ela.
            O que non se puido comprobar dise, e o que non se atopou
            tamén.</p>
        )}
    </>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   Os Destacados
   ══════════════════════════════════════════════════════════════════════

   Galicia non é unha chaira de puntos equivalentes, e este atlas trataba a
   Torre de Hércules igual ca un hórreo. Aquí vense os que non son un máis.

   O panel ensina as dúas cousas por separado e nunca xuntas: primeiro o que
   está declarado, agrupado polo chanzo da declaración, e dentro de cada
   chanzo ordenado por en cantas Wikipedias ten artigo. Non hai puntuación
   de destaque porque non hai maneira honesta de dicir cantas Wikipedias
   vale un BIC.                                                            */
export function PanelDestacados({ dat, onLugar }: {
  dat: Destacados | null;
  onLugar: (x: LugarDestacado) => void;
}) {
  if (!dat) return <p className="intro">Buscando os lugares…</p>;

  /* Agrúpase polo QUE É cada lugar, non polo chanzo da declaración.

     Antes o primeiro grupo chamábase «parte dun sitio do Patrimonio da
     Humanidade · 349», que é unha frase de rexistro e non un título. A
     declaración non desaparece: vai en cada fila, debaixo do nome, que é
     onde responde á pregunta que importa (este sitio, que ten?). O grupo
     responde á outra (que hai que ver?), e a esa respóndese por tipo. */
  const GRUPOS: [string, string[]][] = [
    ["Catedrais", ["catedral"]],
    ["Mosteiros", ["mosteiro"]],
    ["Castelos e fortalezas", ["castelo"]],
    ["Faros", ["faro"]],
    ["Praias", ["praia"]],
    ["Outros lugares declarados", ["declarado"]],
  ];
  const chanzo = (x: LugarDestacado) => x.chanzo === null ? 99 : x.chanzo;

  return (
    <>
      <header className="panel-intro">
        <p className="micro">Os Destacados</p>
        <h3>O que hai que ver, e quen o dixo</h3>
        {/* A frase da declaración vén enteira dentro de `dat.nota`: escrita
            tamén aquí, o panel dicíaa dúas veces seguidas. */}
        {/* «A declaración de cada un» prometía de máis: 443 dos 1.104 non
            teñen declaración ningunha no dato, empezando polas praias. */}
        <p className="intro">{reconto(dat.lugares.length, "lugar", "lugares")}.
          A declaración, cando a hai, vai na súa fila. {dat.nota}</p>
      </header>

      {GRUPOS.map(([titulo, clases]) => {
        const meus = dat.lugares
          .filter((x) => clases.includes(x.clase))
          .sort((a, b) => chanzo(a) - chanzo(b) || b.w - a.w);
        if (!meus.length) return null;
        return (
          <div className="dest-grupo" key={titulo}>
            <p className="dest-cab">
              <span>{titulo}</span>
              <em>{gl(meus.length)}</em>
            </p>
            {meus.slice(0, 18).map((x) => (
              <button key={x.q} className="dest" onClick={() => onLugar(x)}>
                {x.foto
                  ? <img src={x.foto.min} alt="" loading="lazy"
                      onError={(e) => { (e.target as HTMLElement).style.visibility = "hidden"; }} />
                  : <span className="dest-sen-foto" aria-hidden="true" />}
                <span className="dest-texto">
                  <b>{x.n}</b>
                  <small>
                    {/* A declaración vai LITERAL. Isto reescribía «parte dun
                        sitio do Patrimonio da Humanidade» como «Patrimonio da
                        Humanidade», e iso é dicir que 349 lugares teñen a
                        declaración que só teñen catro. */}
                    {x.dec}
                    {x.dec && x.w > 0 && " · "}
                    {x.w > 0 && `en ${x.w} ${x.w === 1 ? "Wikipedia" : "Wikipedias"}`}
                  </small>
                </span>
              </button>
            ))}
            {meus.length > 18 && (
              <p className="dest-mais">e {gl(meus.length - 18)} máis, no mapa</p>
            )}
          </div>
        );
      })}

      <p className="fala-pe">{dat.sen_situar}</p>
      {/* O campo `fonte` do dato leva dentro un identificador de decisión
          interna («ADR-0003») que saía impreso en pantalla. Quen le o
          atlas non ten por que saber que é un ADR: dise o que significa. */}
      <p className="fala-pe">As fotos veñen de Wikimedia Commons, cada unha coa
        súa licenza declarada. Os lugares e as ligazóns veñen de Wikidata
        ({dat.licenza}), que se usa como ligazón e non como afirmación.</p>
    </>
  );
}
