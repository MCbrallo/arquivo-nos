/**
 * O rexistro do rexistro: por que nos habías de crer.
 *
 * Todo o demais deste sitio conta Galicia. Isto conta **como a contamos**, e
 * é a única superficie que ningún competidor pode copiar, porque para
 * copiala habería que ter cometido os mesmos erros e recoñecelos.
 *
 * Non é unha páxina de créditos. As fontes son a parte fácil.
 *
 * ## O que fai a peza é a terceira sección
 *
 * **O que tivemos que retirar.** Cada vez que este proxecto publicou algo que
 * non se sostiña e o quitou, quedou un rastro no propio dato: unha fonte cun
 * campo `retirada`, un bloque cun `sen_reconto`, unhas fichas descartadas coa
 * razón ao lado. `scripts/rexistro.py` recolle eses rastros.
 *
 * Ningunha desas frases está escrita a man. Se algún día se arranxa un dos
 * erros, a lista baixa soa; se aparece un novo, sobe soa. **Unha páxina de
 * honestidade escrita a man envellece mal**, e a que envellece mal deixa de
 * ser honesta sen que ninguén se decate.
 */
"use client";

import { useEffect, useMemo, useState } from "react";
import { gl, reconto } from "@/lib/frases";

export interface Rexistro {
  actualizado: string;
  nota: string;
  nota_metodo: string;
  fontes: {
    n: number; verificadas: number; en_pantalla: number;
    lista: {
      id: string; nome: string; autoridade: string; url?: string;
      licenza?: string; verificada: boolean; url_termos?: string;
      atribucion?: string; probada_o?: string; resultado?: string;
      en_pantalla: string[];
      retirada?: { data: string; razon: string } | null;
    }[];
  };
  cobertura: {
    etiqueta: string; chave: string; hai: number; baleiro: number;
    sen_mirar: number; de: number; nota?: string;
  }[];
  retirado: { que: string; cando: string; por_que: string; canto: number | null }[];
}

export function ORexistro({ dat, aberta, onPechar }: {
  dat: Rexistro | null; aberta: boolean; onPechar: () => void;
}) {
  const [soEnPantalla, setSoEnPantalla] = useState(true);

  useEffect(() => {
    if (!aberta) return;
    const t = (e: KeyboardEvent) => { if (e.key === "Escape") onPechar(); };
    window.addEventListener("keydown", t);
    return () => window.removeEventListener("keydown", t);
  }, [aberta, onPechar]);

  const fontes = useMemo(() => {
    const xs = dat?.fontes?.lista || [];
    return soEnPantalla ? xs.filter((f) => f.en_pantalla.length) : xs;
  }, [dat, soEnPantalla]);

  if (!aberta || !dat) return null;

  return (
    <div className="rexistro vivo" role="dialog" aria-modal
      aria-label="O rexistro do rexistro">
      <button className="pechar" aria-label="Pechar" onClick={onPechar}>×</button>

      <div className="perdido-rolar">
        <header className="perdido-cab">
          <p className="micro">O rexistro do rexistro</p>
          <h2>Por que nos habías de crer</h2>
          <p className="intro">{dat.nota}</p>
          <p className="aviso-detalle">{dat.nota_metodo}</p>
        </header>

        {/* ── 1. O que tivemos que retirar ────────────────────────────────
            Vai PRIMEIRO, e non ao final coma unha nota. Se esta sección
            estivese abaixo sería unha confesión escondida; arriba é o
            argumento. */}
        <section className="rex-sec">
          <h3>O que tivemos que retirar</h3>
          <p className="rex-intro">
            Cada vez que se publicou algo que non se sostiña e se quitou,
            quedou o rastro no dato. Isto recólleo, non o escribe.
          </p>
          <ul className="rex-retirado">
            {dat.retirado.map((r, i) => (
              <li key={i}>
                <p className="r-que">
                  {r.canto ? <b>{gl(r.canto)}</b> : null}
                  {r.que}
                </p>
                <p className="r-por">{r.por_que}</p>
              </li>
            ))}
          </ul>
        </section>

        {/* ── 2. O baleiro ──────────────────────────────────────────────── */}
        <section className="rex-sec">
          <h3>Onde buscamos e non atopamos nada</h3>
          <p className="rex-intro">
            Para cada fonte e cada un dos 313 concellos gárdase se hai algo,
            se se buscou e non hai nada, ou se aínda non se mirou. Unha fonte
            que cobre o doce por cento dise que cobre o doce por cento.
          </p>
          <ul className="rex-cobertura">
            {dat.cobertura.map((c) => (
              <li key={c.chave}>
                <span className="c-nome">{c.etiqueta}</span>
                <span className="c-barra" aria-hidden="true">
                  <i style={{ width: `${(c.hai / c.de) * 100}%` }} />
                </span>
                <span className="c-cifra">
                  {`${gl(c.hai)} de ${gl(c.de)}`}
                  {c.sen_mirar ? <b>{` · ${gl(c.sen_mirar)} sen mirar`}</b> : null}
                </span>
              </li>
            ))}
          </ul>
        </section>

        {/* ── 3. As fontes ─────────────────────────────────────────────── */}
        <section className="rex-sec">
          <h3>As fontes</h3>
          <p className="rex-intro">
            {`${reconto(dat.fontes.n, "fonte no rexistro", "fontes no rexistro")}, `}
            {`${gl(dat.fontes.verificadas)} coa licenza comprobada e `}
            {`${gl(dat.fontes.en_pantalla)} en uso agora mesmo. `}
            As que non teñen a licenza comprobada dinse tamén, aquí abaixo, e
            amósanse citando sempre a fonte.
          </p>
          <div className="perdido-mando">
            <button aria-pressed={soEnPantalla}
              onClick={() => setSoEnPantalla((v) => !v)}>
              {soEnPantalla ? "Ver tamén as que non están en uso"
                : "Ver só as que están na pantalla"}
            </button>
          </div>
          <ul className="rex-fontes">
            {fontes.map((f) => (
              <li key={f.id} className={f.retirada ? "retirada" : ""}>
                <p className="f-nome">
                  {f.url
                    ? <a href={f.url} target="_blank" rel="noreferrer">{f.nome}</a>
                    : f.nome}
                </p>
                <p className="f-quen">{f.autoridade}</p>
                <p className="f-lic">
                  <span className={f.verificada ? "si" : "non"}>
                    {f.verificada ? "licenza comprobada" : "licenza sen comprobar"}
                  </span>
                  {f.licenza ? <em>{f.licenza}</em> : null}
                  {f.probada_o ? <em>{`probada o ${f.probada_o}`}</em> : null}
                </p>
                {f.en_pantalla.length > 0 && (
                  <p className="f-onde">{f.en_pantalla.join(" · ")}</p>
                )}
                {f.retirada && (
                  <p className="f-retirada">{f.retirada.razon}</p>
                )}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
