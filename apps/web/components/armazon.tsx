/**
 * O armazón: catro zonas, e nada fóra delas.
 *
 * O que había antes non era unha composición. Era o que queda cando cada
 * peza se coloca no momento en que fai falta e escolle a súa esquina: dez
 * cousas que podían estar vivas ao mesmo tempo, catro flotando na mesma
 * pantalla, unha delas baleira porque quedara medio tapada por outra.
 *
 * Ningunha decisión foi mala por si soa. O que faltaba era **unha regra que
 * dixese onde vai a seguinte**.
 *
 * Agora hai catro sitios e non hai un quinto:
 *
 *     ┌──────────────────────────────────────────────────┐
 *     │ CABECEIRA  quen somos · onde estamos · que máis  │  54
 *     ├──────────────────────────────────────────┬───────┤
 *     │ ESCENA                                   │ DETA- │
 *     │ o mapa, sempre, e nunca encollido        │ LLE   │ 430
 *     ├──────────────────────────────────────────┴───────┤
 *     │ PÉ  reconto · lenda da capa acesa · atribución    │  34
 *     └──────────────────────────────────────────────────┘
 *
 * **A lei que máis arranxa: no detalle só cabe unha cousa.** Un concello, ou
 * unha categoría, ou un punto. Se hai que amosar dúas, unha vai dentro da
 * outra. Non hai maneira de abrir a segunda porque non hai sitio onde poñela.
 *
 * O detalle **non encolle o mapa**: acopla ao bordo e ponse enriba. Encollelo
 * obrigaría a MapLibre a redebuxar as tres mil teselas cada vez que alguén
 * preme un concello. O que se move é o centro, con `padding`.
 *
 * As tres leis que acompañan: ningunha sombra (a xerarquía faina o filete e a
 * posición), esquina cero contra o bordo (redondear contra o bordo é o que
 * fai que algo pareza pegado por riba en vez de parte da páxina) e a cor é do
 * dato (o cromado é neutro, e se algo ten cor é porque significa algo).
 */

"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { Casa } from "./Casa";

/* ══════════════════════════════════════════════════════════════════════
   A cabeceira
   ══════════════════════════════════════════════════════════════════════ */

export type Seccion = { id: string; nome: string };

/**
 * Tres grupos, e un filete entre eles. **O que non responda a unha destas
 * tres preguntas non entra aquí**, que é a regra que impide que a cabeceira
 * se convirta no que era o rail, unha lista de todo o que non tiña sitio.
 *
 *   quen somos      a marca
 *   onde estamos    as seccións e a busca
 *   que máis hai    as portas ás superficies que falan do conxunto
 */
export function Cabeceira({
  logo, seccions, activa, onSeccion, onBusca, portas,
}: {
  logo: string;
  seccions: Seccion[];
  activa: string;
  onSeccion: (id: string) => void;
  onBusca: () => void;
  portas: { nome: string; onAbrir: () => void }[];
}) {
  return (
    <header className="cab">
      <div className="cab-marca">
        <svg viewBox="0 0 26 26" aria-hidden="true">
          <path d={logo} fill="none" stroke="currentColor" strokeWidth={1} />
        </svg>
        <Casa as="b">ARQUIVO NÓS</Casa>
      </div>

      <nav aria-label="Seccións">
        {seccions.map((s) => (
          <button key={s.id} aria-current={activa === s.id ? "page" : undefined}
            onClick={() => onSeccion(s.id)}>{s.nome}</button>
        ))}
      </nav>

      <button className="cab-busca" onClick={onBusca}>
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.6" fill="none" stroke="currentColor" strokeWidth="1.4" />
          <path d="M10.4 10.4 L14 14" stroke="currentColor" strokeWidth="1.4" />
        </svg>
        <span>Busca un lugar</span>
        <kbd>Ctrl K</kbd>
      </button>

      <div className="cab-portas">
        {portas.map((p) => (
          <button key={p.nome} onClick={p.onAbrir}>{p.nome}</button>
        ))}
      </div>
    </header>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O detalle
   ══════════════════════════════════════════════════════════════════════ */

/**
 * A columna única. Recibe **un** inquilino e non ten maneira de recibir dous:
 * quen a chama decide cal gaña, e esa decisión está escrita nun sitio só.
 *
 * `inert` cando está pechada. Non é un detalle: sen iso, os controis dun
 * panel que xa non se ve seguen na orde de tabulación, e quen navega co
 * teclado atópase premendo botóns invisibles. Xa pasou coas capas do mapa,
 * onde se podían acender catro mil oitocentos aeroxeradores a cegas.
 */
export function Detalle({
  aberto, titulo, onPechar, children,
}: {
  aberto: boolean;
  titulo: string;
  onPechar: () => void;
  children: ReactNode;
}) {
  const caixa = useRef<HTMLDivElement>(null);

  // Ao cambiar de inquilino, o desprazamento volve arriba. Sen isto entras
  // nun concello novo pola metade da ficha do anterior.
  useEffect(() => { caixa.current?.scrollTo({ top: 0 }); }, [titulo]);

  // O escape pecha o que estea aberto. Unha soa vez, aquí, en vez de en cada
  // inquilino: era o que facía que uns se pechasen co teclado e outros non.
  useEffect(() => {
    if (!aberto) return;
    const f = (e: KeyboardEvent) => { if (e.key === "Escape") onPechar(); };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  }, [aberto, onPechar]);

  return (
    <section className={`zona-detalle${aberto ? " aberto" : ""}`}
      aria-label={titulo} inert={!aberto}>
      <button className="zona-peche" onClick={onPechar}
        aria-label={`Pechar ${titulo.toLowerCase()}`}>×</button>
      <div className="zona-corpo rolar" ref={caixa}>{children}</div>
    </section>
  );
}

/* ══════════════════════════════════════════════════════════════════════
   O pé
   ══════════════════════════════════════════════════════════════════════ */

export type LendaCapa = {
  peza?: string;
  titulo: string;
  nota?: string;
  escala?: { cor: string; texto: string }[];
  puntos?: { cor: string; forma?: "liña"; texto: string }[];
};

/**
 * Unha liña de estado que substitúe tres caixas flotantes: o reconto, a
 * lenda da capa acesa e a atribución.
 *
 * A lenda entra **en horizontal**. Era unha tarxeta vertical nun curruncho,
 * e cando o panel de categoría se abría no mesmo lado quedaba debaixo del.
 * Aquí non pode quedar debaixo de nada porque ten a súa propia banda.
 *
 * Se a nota non cabe, non se recorta: rola en horizontal dentro do seu oco,
 * que é o que impide que empurre a atribución fóra da pantalla.
 */
export function Pe({
  conta, verba, cargando, lenda, quen, atribucion, onAtribucion,
}: {
  conta: string;
  verba: string;
  /* Mentres o mapa se debuxa. Isto dicíao unha portada que tapaba a pantalla
     enteira e se retiraba aos poucos segundos; ao quitala, a espera quedaba
     muda. Un estado de carga é exactamente o que fai unha liña de estado, e
     non precisa taparlle a vista a ninguén para dicilo. */
  cargando: string | null;
  lenda: LendaCapa | null;
  /* Quen di o que a capa acesa di. Vai pegado á lenda e non nunha nota ao
     pé por unha razón: **unha fonte lida a tres pantallas de distancia da
     cousa que sostén non é unha fonte, é un adorno**. Chega xa resolta
     desde `fontes.json`, así que a cadea que se le é exactamente a que a
     fonte pide e non unha parecida escrita a man. */
  quen: { id: string; atribucion: string; termos?: string }[];
  atribucion: string;
  onAtribucion: () => void;
}) {
  return (
    <footer className="pe">
      <p className="pe-conta" aria-live="polite">
        {cargando ? <span>{cargando}</span> : <><b>{conta}</b> <span>{verba}</span></>}
      </p>

      <div className="pe-lenda rolar">
        {lenda && (
          <>
            <span className="pe-lenda-t">{lenda.titulo}</span>
            {lenda.escala && (
              <span className="pe-escala">
                <i aria-hidden="true">
                  {lenda.escala.map((x) => (
                    <b key={x.cor + x.texto} style={{ background: x.cor }} />
                  ))}
                </i>
                <em>{lenda.escala[0]?.texto}</em>
                <em>{lenda.escala[lenda.escala.length - 1]?.texto}</em>
              </span>
            )}
            {lenda.puntos?.map((x) => (
              <span className="pe-punto" key={x.texto}>
                <i className={x.forma === "liña" ? "liña" : undefined}
                  style={{ background: x.cor }} aria-hidden="true" />
                {x.texto}
              </span>
            ))}
            {lenda.nota && <span className="pe-nota">{lenda.nota}</span>}
            {quen.map((f) => (
              <span className="pe-quen" key={f.id}>
                {f.termos
                  ? <a href={f.termos} target="_blank" rel="noreferrer">{f.atribucion}</a>
                  : f.atribucion}
              </span>
            ))}
          </>
        )}
      </div>

      <button className="pe-fontes" onClick={onAtribucion}>{atribucion}</button>
    </footer>
  );
}
