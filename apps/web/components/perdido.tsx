/**
 * O que xa non está: os nomes das aldeas que quedaron sen ninguén.
 *
 * É a única superficie deste sitio onde **non hai mapa**, e é a propósito.
 * Un mapa reparte mil oitocentos noventa e tres puntos por Galicia e o que
 * se ve é unha mancha. Aquí non se busca ver onde están: búscase lelos.
 *
 * ## Nomes e non unha cifra
 *
 * «1.893 aldeas baleiras» é unha estatística e non se pode comprobar.
 * «Fonte Sanguiñeira, Pena do Corvo, A Ferreira» é outra cousa, porque a
 * xente recoñece os do seu sitio. Por iso están todos, non unha mostra.
 *
 * ## O grao da letra di canto sabemos
 *
 * Os nomes van en Redaction 70, o grao que neste proxecto significa «o que
 * xa non está» (ADR-0128). Non é un efecto: é o mesmo eixo que usa o resto
 * do rexistro, e aquí é onde máis sentido ten.
 *
 * Só en tamaño de display e cun interruptor para apagalo, como manda a
 * decisión: se alguén non pode ler a letra gastada, ten que poder ler os
 * nomes igual. Un memorial ilexible non é un memorial.
 *
 * ## O que non se afirma
 *
 * Non se di en que ano quedou baleira cada aldea. **Non se sabe**: o
 * nomenclátor dá a poboación de hoxe, non a serie de cada entidade. Sería
 * fácil insinualo e non se fai.
 */
"use client";

import { useEffect, useMemo, useState } from "react";
import { gl, glMil, reconto } from "@/lib/frases";

export interface Perdido {
  ano: number;
  nota: string;
  nota_conta: string;
  baleiras: { n: number; de: number; lista: { n: string; c: string }[] };
  dun_veciño: { n: number; lista: { n: string; c: string }[] };
  baixo_auga: {
    encoros: number; aldeas: number;
    lista: { n: string; ano: number | null; aldeas: string[]; concellos: string[] }[];
  };
  parcelas: { antes: number; despois: number; zonas: number; nota: string };
}

export function OQueXaNonEsta({ dat, aberta, onPechar }: {
  dat: Perdido | null; aberta: boolean; onPechar: () => void;
}) {
  const [gastada, setGastada] = useState(true);
  const [busca, setBusca] = useState("");

  // Pechar co escape, coma as demais superficies deste sitio.
  useEffect(() => {
    if (!aberta) return;
    const t = (e: KeyboardEvent) => { if (e.key === "Escape") onPechar(); };
    window.addEventListener("keydown", t);
    return () => window.removeEventListener("keydown", t);
  }, [aberta, onPechar]);

  const lista = useMemo(() => {
    const xs = dat?.baleiras?.lista || [];
    const q = busca.trim().toLowerCase();
    if (!q) return xs;
    return xs.filter((x) => x.n.toLowerCase().includes(q)
      || x.c.toLowerCase().includes(q));
  }, [dat, busca]);

  if (!aberta || !dat) return null;
  const b = dat.baleiras;
  const p = dat.parcelas;

  return (
    <div className="perdido vivo" role="dialog" aria-modal
      aria-label="O que xa non está">
      <button className="pechar" aria-label="Pechar" onClick={onPechar}>×</button>

      <div className="perdido-rolar">
        <header className="perdido-cab">
          <p className="micro">O que xa non está</p>
          {/* `glMil` e non `gl`: sen o punto, «1893 aldeas de Galicia»
              lese como o ano 1893 seguido dunha frase. Ver a nota de
              `glMil` en lib/frases.js. */}
          <h2>{glMil(b.n)} aldeas de Galicia non teñen a ninguén</h2>
          <p className="intro">
            {`De ${glMil(b.de)} entidades de poboación con ficha no nomenclátor, `}
            {`a ${dat.ano ? `1 de xaneiro de ${dat.ano}` : "día de hoxe"}. `}
            {`Outras ${glMil(dat.dun_veciño.n)} teñen unha soa persoa.`}
          </p>
          <p className="aviso-detalle">{dat.nota}</p>
        </header>

        {/* ── as outras dúas perdas, que si se poden datar ─────────────── */}
        <section className="perdido-cifras">
          <div>
            <b>{gl(dat.baixo_auga.aldeas)}</b>
            <span>{`aldeas debaixo da auga, en ${gl(dat.baixo_auga.encoros)} encoros`}</span>
          </div>
          <div>
            <b>{gl(p.antes)}</b>
            <span>{`parcelas que a concentración converteu en ${gl(p.despois)} fincas`}</span>
          </div>
        </section>

        <ul className="encoros">
          {dat.baixo_auga.lista.map((e) => (
            <li key={e.n}>
              <b>{e.n}{e.ano ? `, ${e.ano}` : ""}</b>
              <i>{reconto(e.aldeas.length, "aldea", "aldeas")}</i>
              <span>{e.aldeas.join(" · ")}</span>
            </li>
          ))}
        </ul>

        {/* ── e os nomes ──────────────────────────────────────────────── */}
        <div className="perdido-mando">
          <label className="so-lectores" htmlFor="busca-perdido">
            Buscar unha aldea ou un concello
          </label>
          <input id="busca-perdido" type="search" value={busca}
            placeholder="Busca unha aldea ou un concello"
            onChange={(e) => setBusca(e.target.value)} />
          <button aria-pressed={!gastada} onClick={() => setGastada((v) => !v)}>
            {gastada ? "Ler con letra limpa" : "Volver á letra gastada"}
          </button>
        </div>

        <p className="perdido-conta" role="status">
          {busca.trim()
            ? `${reconto(lista.length, "nome", "nomes")} de ${glMil(b.n)}`
            : `Os ${glMil(b.n)}, un por un`}
        </p>

        <ul className={`nomes${gastada ? " gastada" : ""}`}>
          {lista.map((x, i) => (
            <li key={`${x.n}-${x.c}-${i}`}>
              {x.n}<i>{x.c}</i>
            </li>
          ))}
        </ul>
        {!lista.length && (
          <p className="fala-pe">Ningún nome casa con esa busca.</p>
        )}

        <p className="perdido-pe">{dat.nota_conta}</p>
      </div>
    </div>
  );
}
