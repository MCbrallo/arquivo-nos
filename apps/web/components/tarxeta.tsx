/**
 * A tarxeta dun concello: a biografía dun lugar.
 *
 * Setecentas oitenta e cinco liñas que estaban dentro de `Atlas.tsx`. Non se
 * sacan por tamaño: sácanse porque **isto e o mapa son dúas cousas
 * distintas**. O mapa é onde se sinala; a tarxeta é o que se le. Mesturados
 * nun ficheiro, calquera cambio nunha frase obrigaba a ler o código do mapa
 * para atopala.
 *
 * Aquí dentro van tamén as pezas que só usa a tarxeta: o bloque que se abre,
 * a lista de detalle, a ficha parroquial e o «que sabemos e que non».
 */
"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  CADRO, VERBA, chan, citar, pedir, relatoDoCenso,
} from "@/lib/atlas";
import type {
  AldeasBaleiras, Bateas, Cobertura, Comunal, Conta, DetalleConcello,
  DossierParroquia,
  ConcentracionParroquia, Emigracion, Escolas,
  EstadoConcello, EstadoPatrimonio, FiguraConcello, FilaDetalle, Monte,
  FitoAquí, PatrimonioVeciñal, Retrato,
  ZonaConcentrada,
} from "@/lib/atlas";
import {
  BarrasAno, BarrasNome, CurvaPoboacion, FronteAGalicia, LiñaClima, TINTA,
} from "./figuras";
import {
  OUTRAS, cantidade, fraseEscrito, fraseLume, fraseNatureza, fraseOral,
  frasePatrimonio,
  frasePersoas, frasePoboacion, gl, glMil, reconto,
} from "@/lib/frases";

/* Os cinco estados de conservación que trae Patrimonio Galego, ditos en
   galego corrente e coa súa clase escrita á man.

   Non se poden compoñer soltando o valor detrás dun verbo, porque
   «consérvase moi bo» non é unha frase. E a clase non se pode derivar do
   valor en minúsculas, porque «Moi bo» leva un espazo dentro e partiría o
   atributo en dúas clases distintas. */
const CONSERVA: Record<string, { t: string; c: string }> = {
  "Moi bo": { t: "Consérvase moi ben", c: "v-ben" },
  "Bo": { t: "Consérvase ben", c: "v-ben" },
  "Regular": { t: "Consérvase regular", c: "v-regular" },
  "Malo": { t: "Consérvase mal", c: "v-mal" },
  "Moi malo": { t: "Consérvase moi mal", c: "v-mal" },
};

export function TarxetaConcello({ ine, dat, serie, orto, onOrto, onVoltar,
  parroquiaSel, onParroquia, cobertura, baleiras, veciñal, estado, destaque,
  retratos, fitos, montes, concentra, emigra, escolas, bateas, onEvidencia }: {
  /** Abre o caixón de evidencia da peza que se lle pase. */
  onEvidencia?: (peza: string) => void;
  ine: string; dat: EstadoConcello; serie?: [number, number][];
  orto: boolean; onOrto: () => void; onVoltar: () => void;
  parroquiaSel: string | null;
  onParroquia: (uri: string | null, cadro?: number[]) => void;
  cobertura: Cobertura | null;
  /** Os que marcharon: saldo migratorio exterior e onde viven hoxe. */
  emigra: Emigracion | null;
  /** As escolas que a emigración pagou, do Consello da Cultura Galega. */
  escolas: Escolas | null;
  baleiras: AldeasBaleiras | null;
  veciñal: PatrimonioVeciñal | null;
  estado: EstadoPatrimonio | null;
  destaque: { regra: string; frase: string } | null;
  retratos: Retrato[] | null;
  fitos: FitoAquí[] | null;
  montes: Comunal<Monte> | null;
  concentra: Comunal<ZonaConcentrada> | null;
  /** As cuadrículas de cultivo que este concello ten diante. */
  bateas: Bateas | null;
}) {
  const [forma, setForma] = useState("");
  useEffect(() => {
    let vivo = true;
    fetch("/datos/concellos.geojson").then((r) => r.json()).then((cc) => {
      if (!vivo) return;
      const f = cc.features.find((x: GeoJSON.Feature) =>
        (x.properties as Record<string, string>).ine === ine);
      if (!f) return setForma("");
      const g = f.geometry as GeoJSON.Polygon | GeoJSON.MultiPolygon;
      const aneis: [number, number][][] = g.type === "Polygon"
        ? (g.coordinates as [number, number][][])
        : (g.coordinates as [number, number][][][]).flat();
      let maior = aneis[0], area = 0;
      for (const an of aneis) {
        let a = 0;
        for (let i = 0, j = an.length - 1; i < an.length; j = i++) {
          a += (an[j][0] - an[i][0]) * (an[j][1] + an[i][1]);
        }
        if (Math.abs(a) > area) { area = Math.abs(a); maior = an; }
      }
      const xs = maior.map((p) => p[0]), ys = maior.map((p) => p[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs);
      const y0 = Math.min(...ys), y1 = Math.max(...ys);
      const kx = Math.cos(42.8 * Math.PI / 180);
      const esc = Math.min(88 / ((x1 - x0) * kx || 1e-6), 88 / ((y1 - y0) || 1e-6));
      const dx = (100 - (x1 - x0) * kx * esc) / 2, dy = (100 - (y1 - y0) * esc) / 2;
      const paso = Math.max(1, Math.floor(maior.length / 240));
      const pts: string[] = [];
      for (let i = 0; i < maior.length; i += paso) {
        const [x, y] = maior[i];
        pts.push(`${((x - x0) * kx * esc + dx).toFixed(1)} ${((y1 - y) * esc + dy).toFixed(1)}`);
      }
      setForma(`M${pts.join(" L")} Z`);
    });
    return () => { vivo = false; };
  }, [ine]);

  // O detalle de todas as filas vén nun só ficheiro por concello, e pídese
  // ao abrir a tarxeta. Son 14 kB de mediana: menos que unha das fotos.
  const [detalle, setDetalle] = useState<DetalleConcello | null>(null);
  const [figuras, setFiguras] = useState<FiguraConcello | null>(null);
  const [fila, setFila] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    setDetalle(null); setFiguras(null); setFila(null);
    // Dous ficheiros pequenos e non un grande: as figuras son 3 kB e o
    // detalle 14, e quen abre unha tarxeta quere ver as figuras xa. Van á
    // vez para que non se note ningunha das dúas esperas.
    Promise.all([
      fetch(`/datos/detalle/${ine}.json`).then((r) => (r.ok ? r.json() : {})).catch(() => ({})),
      fetch(`/datos/figuras/${ine}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ]).then(([d, f]) => {
      if (!vivo) return;
      setDetalle(d); setFiguras(f);
    });
    return () => { vivo = false; };
  }, [ine]);

  const fg = figuras;
  const pob = fg?.poboacion;
  const hoxe = pob?.hoxe ?? (dat.pob ? ([dat.pob[0], dat.pob[1]] as [number, number]) : null);
  const tend = pob?.tendencia;

  return (
    <>
      <div className="heroe">
        <svg className="forma" viewBox="0 0 100 100" aria-hidden="true"><path d={forma} /></svg>
        <div className="cat">Concello · {dat.pr || "Galicia"}</div>
        <h2>{dat.n}</h2>
        {/* O destaque: unha soa frase, a máis rara que se pode dicir deste
            lugar con dato. Vai aquí e non máis abaixo porque é o que
            distingue esta ficha de calquera outra, e ata hoxe as 313
            abríanse exactamente igual.

            Non se redacta: sae de `scripts/destaques.py`, que mide en
            cantos concellos se cumpre cada regra e deixa mandar á que
            menos. Se un lugar non ten nada raro que dicir, non hai frase e
            non se enche o oco. */}
        {destaque && <p className="destaque">{destaque.frase}</p>}
      </div>
      {/* O retrato histórico.

          Vai despois da cabeceira e non detrás dela, e é unha decisión, non
          unha comodidade. Unha fotografía por baixo dun título esixe un
          velo para que o texto se lea, e ese velo é o recurso máis gasto que
          hai. Ademais estragaría a foto, que é o que se veu ver.

          Un arquivo non usa unha lámina de textura: ensínaa e catalógaa. Así
          que aquí vai a peza enteira coa súa cartela: que é, de que ano,
          quen a custodia, e a ligazón á institución.

          E ábrese pola foto de 1914 e non pola de 2015 que hai en Commons.
          Un produto de memoria ábrese pola memoria. */}
      {(() => {
        const con = (retratos || []).filter((r) => r.img);
        if (!con.length) return null;
        // A máis vella das que teñen ano. Se ningunha o ten, a primeira:
        // non se inventa unha data para poder ordenar.
        const con_ano = con.filter((r) => String(r.a || "").slice(0, 4).match(/^\d{4}$/));
        const r = con_ano.length
          ? con_ano.reduce((a, b) => (String(a.a) <= String(b.a) ? a : b))
          : con[0];
        return (
          <figure className="retrato">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={r.img} alt="" loading="lazy" />
            <figcaption>
              <span className="r-t">{r.t}</span>
              <span className="r-f">
                {r.a ? <b>{String(r.a).slice(0, 4)}</b> : null}
                {r.quen}
                {r.url && (
                  <a href={r.url} target="_blank" rel="noreferrer">ver a peza</a>
                )}
              </span>
            </figcaption>
          </figure>
        );
      })()}
      {/* Sen `rolar`: quen rola é o corpo do dossier. Este div era un
          segundo contedor de scroll que nunca daba rolado (non tiña alto
          propio) pero, con `overscroll-behavior: contain`, tragaba a roda
          do rato: a tarxeta atascábase a medio camiño. */}
      <div>
        <div className="corpo">

          {/* ── canta xente hai, e para onde vai ────────────────────────
              A cifra grande era a do censo de 2021, porque a serie censal
              remata aí. Pero o padrón é anual e chega a 2025: dar o dato
              vello tendo o novo é un erro. E o que a xente quere saber non
              é canta había hai catro anos, senón se sobe ou baixa. */}
          <div className="pobo">
            <div className="fila1">
              <div className="gran">{hoxe ? gl(hoxe[1]) : "·"}</div>
              <div className="que">{hoxe
                ? <>veciños<br />en {hoxe[0]}</> : "sen serie de poboación"}</div>
              {tend && (
                <span className={`tend ${tend.cambio >= 0 ? "sobe" : "baixa"}`}>
                  {tend.cambio >= 0 ? "▲" : "▼"} {gl(Math.abs(tend.cambio))}
                  <i>desde {tend.desde}</i>
                </span>
              )}
            </div>
            {/* `relatoDoCenso` devolve cadea baleira cando a serie ten
                menos de catro censos, e o parágrafo debuxábase igual: catro
                concellos, o insular entre eles, quedaban cun oco branco no
                sitio máis visible da ficha. */}
            {!!relatoDoCenso(serie, pob?.estimados) && (
              <p className="relato">{relatoDoCenso(serie, pob?.estimados)}</p>
            )}
            {!!pob?.composta_de?.length && (
              <p className="nota-composta">Este concello naceu dunha fusión,
                así que o INE non lle dá serie propia. A curva é a suma, ano a
                ano, dos concellos que se xuntaron, e por iso remata onde
                remataron eles.</p>
            )}
            {/* Un só debuxante. Había dous, e o segundo era unha copia peor
                do primeiro que non se chegaba a debuxar nunca, porque
                `pob.censos` existe sempre que existe `serie`. Catro
                concellos quedaban co parágrafo baleiro e sen curva
                ningunha: os que teñen menos de catro censos. */}
            {(pob?.censos?.length ?? 0) > 3
              ? <CurvaPoboacion serie={pob!.censos!} pico={pob!.pico}
                  hoxe={hoxe ?? undefined} padron={pob!.padron}
                  estimados={pob!.estimados}
                  alteracions={pob!.alteracions} />
              : (serie?.length ?? 0) > 1
                ? <CurvaPoboacion serie={serie!} hoxe={hoxe ?? undefined} />
                : null}
          </div>

          {pob?.idx && pob?.idx_galicia && (
            <Bloque titulo="E aquí, foi peor ca no resto?" peza="poboacion" onEvidencia={onEvidencia}
              frase={frasePoboacion(pob, dat.n)}>
              <FronteAGalicia propio={pob.idx} galicia={pob.idx_galicia} nome={dat.n} />
            </Bloque>
          )}

          <Bloque titulo="O que aquí se conserva" peza="patrimonio" onEvidencia={onEvidencia}
            frase={frasePatrimonio(fg, dat.pat)}
            cifra={dat.pat} pc={dat.pc?.pat}
            aberto={fila === "pat"} onAbrir={() => setFila(fila === "pat" ? null : "pat")}
            detalle={detalle?.pat}>
            {fg?.patrimonio_parroquias && (
              <BarrasNome itens={fg.patrimonio_parroquias} cor={TINTA.garda} />
            )}
            {fg?.patrimonio_tipos && (
              <>
                <p className="fig-nota">Do que ten tipoloxía anotada, que son
                  {" "}{gl(fg.patrimonio_tipos.de)} de {gl(fg.patrimonio_tipos.sobre)}:</p>
                <BarrasNome itens={fg.patrimonio_tipos.itens} cor={TINTA.garda} />
              </>
            )}
          </Bloque>

          {(dat.per > 0 || fg?.persoas_oficios) && (
            <Bloque titulo="A xente que pasou por aquí" peza="persoas" onEvidencia={onEvidencia}
              frase={frasePersoas(fg, dat.per)}
              cifra={dat.per} pc={dat.pc?.per}
              aberto={fila === "per"} onAbrir={() => setFila(fila === "per" ? null : "per")}
              detalle={detalle?.per}>
              {fg?.persoas_oficios && (
                <BarrasNome itens={fg.persoas_oficios} cor={TINTA.xente} />
              )}
            </Bloque>
          )}

          {dat.orl > 0 && (
            <Bloque titulo="As voces que alguén foi gravar" peza="oral" onEvidencia={onEvidencia}
              frase={fraseOral(dat.orl,
                "neste concello polo Museo do Pobo Galego")}
              cifra={dat.orl} pc={dat.pc?.orl}
              aberto={fila === "orl"} onAbrir={() => setFila(fila === "orl" ? null : "orl")}
              detalle={detalle?.orl} />
          )}

          {/* ── Os que marcharon ─────────────────────────────────────────
              O oco máis grande deste atlas ata hoxe: a curva de poboación
              de cada concello É a emigración, e dicíase que perdera xente
              sen dicir a onde fora.

              Dúas cousas, e as dúas coa súa advertencia pegada:

              **O saldo non son emigrantes.** É entradas menos saídas co
              estranxeiro nun ano. Un saldo de menos vinte non son vinte que
              marcharon: son vinte máis dos que volveron.

              **E o reparto por país é dos vivos e inscritos hoxe**, non da
              emigración histórica. Un concello que marchou a Cuba en 1920 e
              cuxos emigrantes morreron xa non ten a Cuba na lista, e iso
              non significa que non marchase. */}
          {(() => {
            const e = emigra?.por_concello?.[ine];
            if (!e || (!e.ext?.length && !e.dest?.length)) return null;
            const ext = e.ext ?? [];
            const saída = ext.filter(([, v]) => v < 0);
            const ultimo = ext[ext.length - 1];
            const partes: string[] = [];
            if (ultimo) {
              const [ano, v] = ultimo;
              partes.push(v < 0
                ? `En ${ano} marcharon ao estranxeiro ${glMil(Math.abs(v))} `
                  + "persoas máis das que volveron."
                : v > 0
                  ? `En ${ano} volveron do estranxeiro ${glMil(v)} persoas máis `
                    + "das que marcharon."
                  : `En ${ano} entraron e saíron os mesmos.`);
            }
            if (saída.length && ext.length) {
              partes.push(`De ${ext[0][0]} a ${ext[ext.length - 1][0]}, `
                + `${reconto(saída.length, "ano pechou", "anos pecharon")} `
                + "con máis saídas ca entradas.");
            }
            if (e.taxa != null && e.taxa_ano) {
              partes.push(`A taxa de emigración exterior de ${e.taxa_ano} foi `
                + `de ${String(e.taxa).replace(".", ",")} por cada mil `
                + "habitantes.");
            }
            return (
              <Bloque titulo="Os que marcharon" peza="emigracion"
                onEvidencia={onEvidencia} frase={partes.join(" ")}>
                {e.dest?.length > 0 && (
                  <>
                    <p className="fala-pe" style={{ marginTop: 8 }}>
                      Dos galegos deste concello que hoxe viven fóra de
                      España, aquí é onde están:
                    </p>
                    <BarrasNome
                      itens={e.dest.map(([n, v]) => [n, v] as [string, number])}
                      cor={TINTA.agora} />
                    <p className="fala-pe">
                      {emigra?.nota_destinos}
                    </p>
                  </>
                )}
                <p className="fala-pe">{emigra?.nota_saldo}</p>
              </Bloque>
            );
          })()}

          {/* ── As escolas que pagou a emigración ────────────────────────
              A outra metade da historia. O bloque de arriba di cantos
              marcharon; este di o que mandaron de volta.

              Entre finais do XIX e 1936, as sociedades de instrución que os
              emigrantes fundaron na Habana, en Bos Aires e en Montevideo
              levantaron escolas **nas súas propias aldeas**: mandaban os
              cartos desde América para que os nenos da parroquia da que
              eles saíran aprendesen a ler.

              **Cítase** o Consello e **lígase a cada ficha**, para levar xente
              ao seu proxecto e non substituílo. */}
          {(() => {
            const es = escolas?.por_concello?.[ine];
            if (!es?.length) return null;
            const anos = es.map((x) => (x.ano || "").match(/\d{4}/)?.[0])
              .filter(Boolean).sort() as string[];
            /* «Segue tendo uso» quere dicir que alguén entra alí. Unha
               escola abandonada non conta, e a primeira versión desta lista
               dicía que as doce da Estrada seguían en uso mentres a
               primeira poñía «Abandonada» tres liñas abaixo. */
            const enpe = es.filter((x) => x.agora
              && !/sen uso|ruína|ruina|derrub|abandon|desapareci/i
                .test(x.agora)).length;
            return (
              <Bloque titulo="As escolas que pagou a emigración"
                peza="escolas" onEvidencia={onEvidencia} cifra={es.length}
                frase={
                  `${reconto(es.length, "escola levantada", "escolas levantadas")} `
                  + "aquí coas achegas das sociedades de instrución que os "
                  + "emigrantes galegos fundaron en América"
                  + (anos.length
                    ? anos[0] === anos[anos.length - 1]
                      ? `, en ${anos[0]}.`
                      : `, entre ${anos[0]} e ${anos[anos.length - 1]}.`
                    : ".")
                  + (enpe
                    ? ` ${reconto(enpe, "segue", "seguen")} tendo uso hoxe.`
                    : "")
                  + (() => {
                    const c = [...new Set(es.flatMap((x) =>
                      (x.promotores ?? []).map((p) => p.cidade)
                        .filter(Boolean)))] as string[];
                    /* «de A Habana» non se di: dise «da Habana». O artigo
                       contráese, e é a mesma regra que xa hai nas páxinas
                       de lugar. */
                    const daDe = (n: string) => n.startsWith("A ")
                      ? `da ${n.slice(2)}` : `de ${n}`;
                    return c.length
                      ? ` Os cartos viñeron ${c.map(daDe).join(" e ")}.`
                      : "";
                  })()}>
                <ul className="lista-escolas">
                  {es.map((x) => (
                    <li key={`${x.n}-${x.lon}`}>
                      <p className="v-nome">
                        {x.url
                          ? <a href={x.url} target="_blank" rel="noreferrer">{x.n}</a>
                          : x.n}
                        {x.ano && x.ano !== "Sen datos" && <i>{x.ano}</i>}
                      </p>
                      <p className="es-onde">
                        {[x.lugar, x.parroquia].filter(Boolean).join(" · ")}
                      </p>
                      {x.agora && <p className="es-hoxe">Hoxe: {x.agora}</p>}
                      {/* Quen a pagou. É a metade da historia que falta en
                          calquera catálogo de edificios: unha escola non
                          se levanta soa, e o nome da sociedade adoita
                          dicir desde que cidade de América mandaban os
                          cartos. */}
                      {x.promotores?.map((pr) => (
                        <p key={pr.n} className="es-quen">
                          {pr.n}
                          {pr.cidade && <b> · {pr.cidade}</b>}
                          {pr.puxo?.length ? `: ${pr.puxo.join(", ").toLowerCase()}` : ""}
                        </p>
                      ))}
                      {x.coord_dubidosa && (
                        <p className="es-aviso">A coordenada que dá a fonte
                          cae a {gl(x.coord_dubidosa)} km deste concello.
                          Vale o concello que di a ficha; o punto do mapa
                          non se debuxa.</p>
                      )}
                    </li>
                  ))}
                </ul>
                <p className="fala-pe">
                  Fichas do proxecto <b>{escolas?.autoridade}</b>. Cada nome
                  leva á súa ficha orixinal.
                </p>
              </Bloque>
            );
          })()}

          {/* ── A represión ──────────────────────────────────────────────
              A frase era sempre a mesma para os 313 concellos. Agora di o
              que sabe deste: cantas persoas, cantas pasaron por un tribunal
              e cantas non, e o que engade o segundo arquivo.

              A distinción entre **proceso** e **paseo** non é un matiz de
              vocabulario: un é un consello de guerra con sentenza e o outro
              é unha morte sen xuízo. Ían amontoados baixo a mesma cifra.

              E as dúas fontes non se suman, e dise. O arquivo da CRMH parte
              da base de Nomes e Voces. */}
          {dat.rep > 0 && (() => {
            const r = detalle?.rep;
            const cx = r?.con_xuizo ?? 0;
            const sx = r?.sen_xuizo ?? 0;
            const partes = ["Persoas deste concello nas fichas do arquivo."];
            if (cx || sx) {
              partes.push(
                (cx ? `${reconto(cx, "caso pasou", "casos pasaron")} `
                  + "por un consello de guerra" : "")
                + (cx && sx ? "; " : "")
                + (sx ? `${reconto(sx, "morte foi", "mortes foron")} `
                  + "sen xuízo ningún" : "") + ".");
            }
            partes.push("Aquí non se publican nomes, e explícase por que.");
            return (
              <Bloque titulo="A represión" peza="represion" onEvidencia={onEvidencia}
                frase={partes.join(" ")}
                cifra={dat.rep} pc={dat.pc?.rep}
                aberto={fila === "rep"}
                onAbrir={() => setFila(fila === "rep" ? null : "rep")}
                detalle={detalle?.rep}>
                {/* ── As fosas ─────────────────────────────────────────
                    A razón importa máis ca a decisión.

                    O Estado publica un mapa de fosas georreferenciado e
                    público. Poderiamos raspalo: é un visor con AJAX detrás e
                    non custaría moito. **Non se fai**, por dúas razóns que
                    van na mesma dirección.

                    A primeira é a regra de sempre: ese visor non declara
                    licenza de reutilización, e aquí non se serve nada cunha
                    licenza sen comprobar, agás as excepcións escritas unha a
                    unha no rexistro de fontes. A segunda é máis vella ca a
                    regra: son sepulturas de xente asasinada, moitas sen
                    exhumar, e algunhas familias seguen vivas. Copiar as
                    coordenadas a outro mapa non lle dá a ninguén nada que o
                    mapa oficial non lle dea xa.

                    O que si se fai é dicir que existe e levar alí. Iso é
                    servizo; o outro sería só ter máis puntos. */}
                <p className="fala-pe">
                  As fosas non se debuxan neste mapa. O Estado publica un
                  mapa de fosas georreferenciado, e é onde hai que
                  consultalas:{" "}
                  <a href="https://www.mpr.gob.es/memoriademocratica/mapa-de-fosas/paginas/index.aspx"
                    target="_blank" rel="noreferrer">Mapa integrado de
                    localización de persoas desaparecidas</a>, do Ministerio
                  de Política Territorial e Memoria Democrática.
                </p>
                {r?.crmh && (r.crmh.nadas > 0 || r.crmh.mortas > 0) && (
                  <p className="fala-pe">
                    O Arquivo da Represión da CRMH da Coruña ten aquí{" "}
                    {r.crmh.nadas
                      ? reconto(r.crmh.nadas, "ficha dunha persoa nada neste "
                        + "concello", "fichas de persoas nadas neste concello")
                      : ""}
                    {r.crmh.nadas && r.crmh.mortas ? " e " : ""}
                    {r.crmh.mortas
                      ? reconto(r.crmh.mortas, "dunha persoa morta aquí",
                        "de persoas mortas aquí")
                      : ""}
                    {r.crmh.roles?.length
                      ? `. Por papel: ${r.crmh.roles
                        .map(([q, n]) => `${q.toLowerCase()}, ${gl(n)}`)
                        .join("; ")}`
                      : ""}
                    . Esta cifra <b>non se suma</b> á de arriba: este arquivo
                    parte da base de Nomes e Voces e contaría dúas veces á
                    mesma xente.
                  </p>
                )}
              </Bloque>
            );
          })()}

          {(fg?.dog_anos || fg?.gazeta_primeira) && (
            <Bloque titulo="O que quedou escrito" peza="dog" onEvidencia={onEvidencia}
              frase={fraseEscrito(fg, dat)}
              cifra={dat.dog} pc={dat.pc?.dog}
              aberto={fila === "dog"} onAbrir={() => setFila(fila === "dog" ? null : "dog")}
              detalle={detalle?.dog}>
              {fg?.dog_anos && (
                <BarrasAno itens={fg.dog_anos} cor={TINTA.papel}
                  desde={fg.dog_cobre?.[0]} ata={fg.dog_cobre?.[1]}
                  titulo="Veces que este concello sae no DOG cada ano" />
              )}
            </Bloque>
          )}

          {/* A figura amosa hectáreas, e hai trece concellos onde o EFFIS
              rexistra incendios cunha superficie por baixo da súa
              resolución: todos os anos a cero. Debuxar un gráfico baleiro
              de sesenta e dous píxeles e poñerlle «o máximo foi 0» é
              afirmar algo que o dato non di. Houbo lume; o que non se sabe
              é canto ardeu, e iso dío a frase. `BarrasAno` devolve null
              soa nese caso, así que o bloque queda coa frase, que é o
              honesto. */}
          {fg?.lume && (
            <Bloque titulo="O que arde" peza="lume" onEvidencia={onEvidencia} frase={fraseLume(fg.lume)}>
              <BarrasAno itens={fg.lume.map((x) => [x[0], x[2]] as [number, number])}
                cor={TINTA.lume} sufixo=" ha"
                desde={fg.lume_cobre?.[0]} ata={fg.lume_cobre?.[1]}
                titulo="Superficie queimada cada ano" />
            </Bloque>
          )}

          {/* `LiñaClima` non debuxa por baixo de quince anos con dato: unha
              deriva sacada de oito anos non é unha deriva, é ruído. Pero o
              bloque debuxábase igual, así que en cincuenta e un concellos
              (Vigo entre eles) quedaba o título «Como quentou» e a promesa
              «desde que hai rexistro» seguidos de nada. Agora, cando non
              chega, dise que non chega e dise por que. */}
          {fg?.clima && (fg.clima.serie?.length ?? 0) >= 15 && (
            <Bloque titulo="Como quentou" peza="clima" onEvidencia={onEvidencia}
              frase="A temperatura media anual na estación máis próxima, desde que hai rexistro.">
              <LiñaClima serie={fg.clima.serie} estacion={fg.clima.estacion}
                km={fg.clima.km} />
            </Bloque>
          )}
          {fg?.clima && (fg.clima.serie?.length ?? 0) < 15 && (
            <Bloque titulo="Como quentou" peza="clima" onEvidencia={onEvidencia}
              frase={`A estación máis próxima con serie é ${fg.clima.estacion}`
                + `${fg.clima.km ? `, a ${Math.round(fg.clima.km)} km` : ""}, e `
                + `só ten ${fg.clima.serie?.length ?? 0} anos de rexistro. Non `
                + `chegan para dicir se aquí quentou, e dicilo con eses anos `
                + `sería inventar unha tendencia.`} />
          )}

          {fg?.natureza?.top && (
            <Bloque titulo="O que aquí se ve voar" peza="natureza" onEvidencia={onEvidencia}
              frase={fraseNatureza(fg.natureza)}
              aberto={fila === "nat"}
              onAbrir={() => setFila(fila === "nat" ? null : "nat")}
              detalle={detalle?.nat}>
              <BarrasNome itens={fg.natureza.top} cor={TINTA.vivo} />
            </Bloque>
          )}


          {/* ── as demais fontes ─────────────────────────────────────────
              Vinte e tres fontes rexístranse por concello e a tarxeta
              amosaba oito. Aquí ábrense as que faltaban, cada unha co seu
              bloque, e só aparece a que ten algo.

              Antes había aquí un bloque chamado «Como se viu» que xuntaba
              os retratos de época e as imaxes de hoxe. Non se pode: son
              dúas fontes distintas, e o bloque quedaba coa cifra dunha, a
              barra dunha e a lista dunha mentres a frase falaba das dúas.
              Curtis dicía «1 retratos de época e 20 imaxes de hoxe» e
              abría unha soa cousa. */}
          {OUTRAS.map((b) => {
            const f = detalle?.[b.chave];
            // Un bloque sen cifra segue tendo algo que dicir cando o que
            // pasa é que a cifra se retirou: «buscouse e non se puido
            // comprobar nada» é información, e desaparecer non o é.
            if (!f || (!f.n && !f.sen_reconto)) return null;
            return (
              <Bloque key={b.chave} titulo={b.titulo}
                peza={b.peza} onEvidencia={onEvidencia}
                frase={b.frase(f.n, dat, f)}
                cifra={f.n} pc={b.pc ? dat.pc?.[b.pc] : undefined}
                aberto={fila === b.chave}
                onAbrir={() => setFila(fila === b.chave ? null : b.chave)}
                detalle={f} />
            );
          })}

          {/* ── O que se produce aquí ────────────────────────────────────
              Un bloque e non dous. Había «O que este concello produce»
              (aeroxeradores e viñedo) e «O que aquí se produce con nome»
              (as denominacións), e os dous títulos dicían o mesmo: quen
              lía a ficha atopaba dúas caixas seguidas que parecían a
              mesma cousa contada dúas veces.

              Xúntanse, e por iso o bloque declara DÚAS pezas: as
              denominacións veñen do rexistro de DOP e IXP, e o eólico e o
              viñedo do IDEG. Un bloque que di dúas cousas de dúas fontes
              ten que poder ensinar as dúas, e a porta `evidencia.py`
              compróbao igual que a primeira. */}
          {(() => {
            const eol = fg?.extra?.eolicos?.[0];
            const tram = fg?.extra?.eolicos?.[1];
            const ha = fg?.extra?.vinedo_ha ?? 0;
            if (!dat.dop.length && !eol && !ha) return null;
            const frase = [
              dat.dop.length
                ? `${reconto(dat.dop.length, "denominación de orixe protexida",
                  "denominacións de orixe protexidas")} `
                  + `${dat.dop.length === 1 ? "chega" : "chegan"} ata aquí.`
                : "",
              /* `cantidade` e non un redondeo: media hectárea redondeada
                 dá cero, e «Hai 1 hectáreas» era o que saía cando había
                 unha soa. O helper decide o número E o plural xuntos, que
                 é a razón pola que existe. */
              ha ? `Hai ${cantidade(ha, "hectárea de viñedo rexistrado",
                "hectáreas de viñedo rexistrado")}.` : "",
              eol
                ? `${gl(eol)} aeroxeradores xiran aquí`
                  + (tram ? `, e outros ${gl(tram)} están en tramitación` : "")
                  + "."
                : "",
            ].filter(Boolean).join(" ");
            return (
              <Bloque titulo="O que se produce aquí" frase={frase}
                peza="gastronomia" peza2={eol || ha ? "eolico" : undefined}
                onEvidencia={onEvidencia}>
                {dat.dop.length > 0 && (
                  <div className="selos">
                    {dat.dop.map((d) => <span key={d}>{d}</span>)}
                  </div>
                )}
              </Bloque>
            );
          })()}

          {/* O patrimonio que catalogou a veciñanza.

              Todo o demais desta páxina di o que existe. Isto é o único que
              di **como está**, porque detrás de cada ficha hai alguén que foi
              ata alí, sacou a foto e escribiu se tiña maleza enriba. Un
              catálogo oficial non pode dicir iso: rexistra bens, non visitas.

              Por iso vai enteiro e non nunha fila de OUTRAS. Unha frase cun
              número desperdiciaría o que ten de particular, que son as
              palabras que escribiu unha persoa sobre un sitio concreto. */}
          {(() => {
            const v = veciñal?.por_concello?.[ine];
            if (!v || !v.n) return null;
            const tipos = (v.tipos || []).slice(0, 4);
            return (
              <Bloque titulo="O que catalogou a veciñanza" peza="patrimoniogalego" onEvidencia={onEvidencia} cifra={v.n}
                frase={
                  `${reconto(v.n, "ficha feita", "fichas feitas")} por xente `
                  + "que foi ata alí, sacou a foto e escribiu como estaba."
                  + (tipos.length
                    ? " O que máis se rexistrou: "
                      + tipos.map((t) => `${t.t.toLowerCase()} (${gl(t.n)})`)
                        .join(", ") + "."
                    : "")}>
                <ul className="lista-veciñal">
                  {v.itens.map((f) => (
                    <li key={f.id}>
                      <p className="v-nome">
                        {f.url
                          ? <a href={f.url} target="_blank" rel="noreferrer">{f.n}</a>
                          : f.n}
                        {f.tipo && <i>{f.tipo}</i>}
                      </p>
                      {(f.lugar || f.parroquia || f.cronoloxia) && (
                        <p className="v-onde">
                          {[f.lugar, f.parroquia, f.cronoloxia]
                            .filter(Boolean).join(" · ")}
                        </p>
                      )}
                      {f.desc && <p className="v-desc">{f.desc}</p>}
                      {/* Só se hai algo que dicir. Un parágrafo baleiro non
                          se ve pero ocupa, e deixa un oco no medio da ficha
                          que parece que falta algo. */}
                      {(f.conservacion || f.maleza === "Si" || f.acceso === "Non"
                        || f.obra === "Si" || f.uso || !!f.fotos) && (
                      <p className="v-estado">
                        {f.conservacion && CONSERVA[f.conservacion] && (
                          <span className={`v-cons ${CONSERVA[f.conservacion].c}`}>
                            {CONSERVA[f.conservacion].t}
                          </span>
                        )}
                        {f.maleza === "Si" && <span>Con maleza enriba</span>}
                        {f.acceso === "Non" && <span>Sen acceso</span>}
                        {f.obra === "Si" && <span>En obras</span>}
                        {f.uso && <span>{f.uso}</span>}
                        {!!f.fotos && (
                          <span>{reconto(f.fotos, "foto", "fotos")}</span>
                        )}
                      </p>
                      )}
                    </li>
                  ))}
                </ul>
                {v.n > v.itens.length && (
                  <p className="fala-pe">
                    {`Amósanse ${gl(v.itens.length)} das ${gl(v.n)}. `}
                    Os xacementos cóntanse pero non se sitúan.
                  </p>
                )}
              </Bloque>
            );
          })()}

          {/* O que pasou aquí.

              O corpus histórico ten 122 fitos e 233 mencións de lugar, e
              este bloque é o que fai que iso sexa territorio e non unha
              enciclopedia. Santiago ten trinta e catro fitos entre o 385 e
              1993; a maioría dos concellos non ten ningún, e neses o bloque
              non aparece.

              Non se lles inventa un: unha historia repartida a partes
              iguais entre 313 concellos sería falsa, porque non se
              repartiu así. */}
          {!!fitos?.length && (
            <Bloque titulo="O que pasou aquí" peza="historia" onEvidencia={onEvidencia} cifra={fitos.length}
              frase={`${reconto(fitos.length, "feito recollido", "feitos recollidos")} `
                + "da historia de Galicia que "
                + (fitos.length === 1 ? "pasou" : "pasaron")
                + " neste concello, "
                + `${fitos[0].ano < 0
                    ? `desde o ano ${Math.abs(fitos[0].ano)} antes de Cristo`
                    : `desde o ano ${fitos[0].ano}`}.`}>
              <ul className="lista-fitos">
                {fitos.map((f, i) => (
                  <li key={`${f.ano}-${i}`}>
                    <span className="fi-ano">
                      {f.ano < 0 ? `${Math.abs(f.ano)} a.C.` : f.ano}
                      {f.precision && f.precision !== "exacta" && <i>aprox</i>}
                    </span>
                    <span className="fi-que">
                      {f.titulo}
                      {f.que_queda && <em>{f.que_queda}</em>}
                    </span>
                  </li>
                ))}
              </ul>
            </Bloque>
          )}

          {/* O que se está a caer.

              Este bloque non di o que hai: di **o que se está a perder
              agora mesmo**, e é o único desta páxina que pode empeorar
              entre dúas visitas.

              Vai xusto despois do que catalogou a veciñanza porque é a
              mesma xente e a mesma visita: quen foi ata alí e sacou a foto
              foi quen marcou a caixa que di como estaba.

              Dúas cousas que non se poden confundir e por iso se din
              enteiras. A cifra conta as fichas TODAS do concello e non a
              mostra de doce que se amosa arriba. E os xacementos que se
              caen cóntanse pero non se sitúan: publicar onde hai un castro
              sen escavar en mal estado é sinalarllo a quen o vai furar. */}
          {(() => {
            const e = estado?.por_concello?.[ine];
            if (!e || !e.risco) return null;
            const pezas = (estado?.pezas || []).filter((p) => p.ine === ine);
            const sen = e.risco - pezas.length;
            return (
              <Bloque titulo="O que se está a caer" peza="estado_patrimonio" onEvidencia={onEvidencia} cifra={e.risco}
                frase={
                  `${reconto(e.risco, "elemento en mal ou moi mal estado",
                    "elementos en mal ou moi mal estado")} `
                  + `${e.risco === 1 ? "dos" : "dos"} ${gl(e.n)} que hai `
                  + "fichados aquí, segundo quen foi vela."}>
                <ul className="lista-cae">
                  {pezas.slice(0, 14).map((p) => (
                    <li key={p.id} className={p.cons === "Moi malo" ? "peor" : ""}>
                      <p className="v-nome">
                        {p.url
                          ? <a href={p.url} target="_blank" rel="noreferrer">{p.n}</a>
                          : p.n}
                        {p.tipo && <i>{p.tipo}</i>}
                      </p>
                      <p className="v-estado">
                        <span className={p.cons === "Moi malo" ? "v-cons v-mal" : "v-cons v-medio"}>
                          {p.cons === "Moi malo" ? "En moi mal estado" : "En mal estado"}
                        </span>
                        {p.maleza === "Si" && <span>Con maleza enriba</span>}
                        {p.acceso === "Non" && <span>Sen acceso</span>}
                        {p.lugar && <span>{p.lugar}</span>}
                      </p>
                    </li>
                  ))}
                </ul>
                <p className="fala-pe">
                  {pezas.length > 14
                    ? `Amósanse ${gl(14)} dos ${gl(pezas.length)} que se poden situar. `
                    : ""}
                  {sen > 0
                    ? `${reconto(sen, "é un xacemento e cóntase",
                        "son xacementos e cóntanse")} sen dicir onde están.`
                    : ""}
                </p>
              </Bloque>
            );
          })()}

          {/* As aldeas baleiras.

              Vai xusto antes das parroquias porque é a mesma cousa mirada
              do outro lado: a ficha parroquial di o que hai, e isto di o que
              deixou de haber. E cos nomes, porque un reconto sen nomes non
              se pode comprobar e ademais non lle di nada a ninguén. Unha
              aldea baleira ten nome, e ese nome é o que queda dela. */}
          {(() => {
            const b = baleiras?.por_concello?.[ine];
            if (!b || (!b.n && !b.dun)) return null;
            return (
              <Bloque titulo="As aldeas que quedaron baleiras" peza="aldeas_baleiras" onEvidencia={onEvidencia}
                frase={[
                  b.n
                    ? `${reconto(b.n, "aldea sen ninguén", "aldeas sen ninguén")} `
                      + `das ${gl(b.de)} que o nomenclátor conta neste concello.`
                    : "",
                  b.dun
                    ? `E ${reconto(b.dun, "cun só veciño", "cun só veciño")}.`
                      .replace("1 cun só veciño", "unha cun só veciño")
                    : "",
                ].filter(Boolean).join(" ")}>
                <ul className="lista-baleiras">
                  {b.nomes.slice(0, 40).map((n) => <li key={n}>{n}</li>)}
                  {b.nomes_dun.slice(0, 20).map((n) => (
                    <li key={`u-${n}`} className="dun">{n}<i>un veciño</i></li>
                  ))}
                </ul>
                {(b.nomes.length > 40 || b.nomes_dun.length > 20) && (
                  <p className="fala-pe">Amósanse as primeiras.</p>
                )}
              </Bloque>
            );
          })()}

          {/* O monte que é de todos.

              Preto dun cuarto de Galicia posúese así: nin público nin
              privado, senón dunha comunidade de veciños, indivisible e
              inalienable. É unha figura xurídica única en Europa e non
              estaba nesta páxina. */}
          {(() => {
            const m = montes?.por_concello?.[ine] as
              ({ n: number; ha: number; montes: Monte[] } | undefined);
            if (!m?.n) return null;
            const datados = m.montes.filter((x) => x.clasificado);
            const primeiro = datados.length
              ? datados.reduce((a, b) => (a.clasificado! < b.clasificado! ? a : b))
              : null;
            return (
              <Bloque titulo="O monte que é de todos" peza="montes" onEvidencia={onEvidencia}
                frase={`${reconto(m.n, "monte veciñal en man común",
                  "montes veciñais en man común")} que suman `
                  + `${gl(Math.round(m.ha))} hectáreas. Non son públicos nin `
                  + "privados: son dunha comunidade de veciños, e non se poden "
                  + "vender nin dividir."
                  + (primeiro
                    ? ` O primeiro clasificouse en ${primeiro.clasificado!.slice(0, 4)}.`
                    : "")}
                cifra={m.n}>
                <ul className="lista-montes">
                  {[...m.montes].sort((a, b) => (b.ha ?? 0) - (a.ha ?? 0))
                    .slice(0, 14).map((x, i) => (
                    <li key={`${x.n}-${i}`}>
                      <span className="q">{x.n}</span>
                      <span className="v">{x.ha ? `${gl(Math.round(x.ha))} ha` : ""}</span>
                      {x.clasificado && <i>{x.clasificado.slice(0, 4)}</i>}
                    </li>
                  ))}
                </ul>
                {m.montes.length > 14 && (
                  <p className="fala-pe">Amósanse os catorce máis grandes
                    dos {gl(m.montes.length)}.</p>
                )}
              </Bloque>
            );
          })()}

          {/* E as leiras que deixaron de ser mil.

              A maior transformación da paisaxe galega do século XX, e era
              invisible. Xuntáronse parcelas, abríronse pistas, arrincáronse
              valos e borráronse milleiros de microtopónimos, que é
              precisamente o que este proxecto colleitou con máis mimo. */}
          {(() => {
            const c = concentra?.por_concello?.[ine] as
              ({ n: number; ha: number; zonas: ZonaConcentrada[] } | undefined);
            if (!c?.n) return null;
            const antes = c.zonas.reduce((s, z) => s + (z.parcs ?? 0), 0);
            const despois = c.zonas.reduce((s, z) => s + (z.fincas ?? 0), 0);
            const anos = c.zonas.map((z) => z.acordo_firme).filter(Boolean) as string[];
            return (
              <Bloque titulo="Cando as leiras deixaron de ser mil" peza="concentracion" onEvidencia={onEvidencia}
                frase={`${reconto(c.n, "zona de concentración parcelaria",
                  "zonas de concentración parcelaria")} con acordo firme, `
                  + `sobre ${gl(Math.round(c.ha))} hectáreas.`
                  + (antes && despois
                    ? ` ${gl(antes)} parcelas quedaron en ${gl(despois)}.`
                    : "")
                  + (anos.length
                    ? ` Entre ${anos.sort()[0].slice(0, 4)} e `
                      + `${anos[anos.length - 1].slice(0, 4)}.`
                    : "")}
                cifra={c.n}>
                <ul className="lista-montes">
                  {[...c.zonas].sort((a, b) =>
                    (a.acordo_firme ?? "").localeCompare(b.acordo_firme ?? ""))
                    .slice(0, 14).map((z, i) => (
                    <li key={`${z.n}-${i}`}>
                      <span className="q">{z.n}</span>
                      <span className="v">{z.parcs && z.fincas
                        ? `${gl(z.parcs)} → ${gl(z.fincas)}` : ""}</span>
                      {z.acordo_firme && <i>{z.acordo_firme.slice(0, 4)}</i>}
                    </li>
                  ))}
                </ul>
                <p className="fala-pe">Á esquerda as parcelas que había e á
                  dereita as fincas que quedaron. En todas as 837 zonas de
                  Galicia con ambos os dous datos, as parcelas superan as
                  fincas: por iso se sabe cal é cal.</p>
              </Bloque>
            );
          })()}

          {/* ── E o mar, que tamén está repartido ────────────────────────
              Trinta e seis concellos teñen diante un anaco de ría dividido
              en cuadrículas con número, e cada unha ou ten unha batea con
              nome propio, ou está pedida, ou está libre. É a mesma idea que
              a concentración parcelaria, na auga.

              **Dise «fronte a» e nunca «de».** Ningunha batea está dentro
              dun concello: están no mar, e o que se sabe é a cal está máis
              preto. Un concello non ten bateas; tenas diante. */}
          {(() => {
            const b = bateas?.por_concello?.[ine];
            if (!b?.n) return null;
            return (
              <Bloque titulo="O mar repartido" peza="bateas"
                onEvidencia={onEvidencia} cifra={b.concesion}
                frase={`${reconto(b.concesion, "batea con concesión",
                  "bateas con concesión")} fronte a este concello`
                  + (b.libres
                    ? `, e ${gl(b.libres)} cuadrículas libres`
                    : "")
                  + (b.poligonos.length === 1
                    ? ", nun só polígono de cultivo."
                    : `, en ${gl(b.poligonos.length)} polígonos de cultivo.`)
                  + (b.solicitadas
                    ? b.solicitadas === 1
                      ? " Outra está pedida e aínda sen conceder."
                      : ` Outras ${gl(b.solicitadas)} están pedidas e aínda `
                        + "sen conceder."
                    : "")}>
                <ul className="lista-montes">
                  {b.poligonos.map((p) => (
                    <li key={p}><span className="q">{p}</span></li>
                  ))}
                </ul>
                <p className="fala-pe">Unha concesión é un permiso en vigor,
                  non unha batea vista dende o aire hoxe. E ningunha está
                  dentro do concello: están no mar, fronte a el.</p>
              </Bloque>
            );
          })()}

          <Parroquias ine={ine} sel={parroquiaSel} onSel={onParroquia} />

          <QueSabemos ine={ine} cobertura={cobertura} />

          <div className="accions">
            <button className="primaria" aria-pressed={orto} onClick={onOrto}>
              Ver en ortofoto</button>
            <button className="fantasma" onClick={onVoltar}>Volver a Galicia</button>
          </div>
          <p className="nota">Datos das colleitas do Arquivo NÓS. Cada cifra ten a
            súa fonte aberta e o que non se atopou dise que non se atopou.{" "}
            {/* A ligazón que se pode mandar. O estado do atlas vive no URL e
                iso funciona ben mentres alguén o teña aberto; unha páxina
                propia é o que se pode gardar, pegar nun grupo ou atopar
                buscando o nome. Di o mesmo, servido en texto. */}
            <a className="ir-a-ficha" href={`/lugar/${ine}`}>
              A páxina deste concello</a>.</p>
        </div>
      </div>
    </>
  );
}

/* A táboa OUTRAS vive en lib/frases.js. Non é un capricho de arquivo:
 * eran dez funcións de redacción que a porta de frases non vía, e dúas
 * delas non tiñan forma singular. «1 pombais» estaba a un concello de
 * distancia. Todo o que escribe unha frase ten que estar onde a porta a
 * poida xerar. */

/**
 * Un bloque da tarxeta: un título, unha frase, unha figura e, se hai, unha
 * lista que se abre.
 *
 * A orde é a contraria da que había, e ese é todo o cambio. Antes viña o
 * rótulo e a cifra, e a figura non existía: había que ler trinta filas
 * iguais para descubrir cal era interesante, e ninguén le trinta filas
 * iguais. Agora manda a frase, que xa di o que hai que saber; a figura vese
 * sempre, porque é o que convida; e a lista, que é o que menos se mira,
 * queda detrás dun clic.
 */
export function Bloque({ titulo, frase, cifra, pc, aberto, onAbrir, detalle,
  peza, peza2, onEvidencia, children }: {
  titulo: string; frase: string;
  cifra?: number; pc?: number;
  aberto?: boolean; onAbrir?: () => void;
  detalle?: FilaDetalle;
  /* De onde vén o que este bloque afirma.
   *
   * O proxecto leva escrito desde o primeiro día que unha fonte é sempre
   * alcanzable desde unha afirmación, e cumpríase a medias: había unha
   * folla de fontes con 36 entradas e 46 pezas que as citan, e ningún dos
   * dezasete bloques da ficha dicía cal era a súa. Para saber de onde saía
   * «1.581 bens catalogados» había que ir a outra pantalla e adiviñalo.
   *
   * Un bloque sen `peza` non é un bloque sen fonte: é un bloque que aínda
   * non a declarou, e a porta `evidencia.py` chámao polo seu nome. */
  peza?: string;
  /** A segunda fonte, cando o bloque di dúas cousas que non veñen do mesmo
   *  sitio. Só a usa «O que se produce aquí», que xunta as denominacións
   *  co eólico e o viñedo. */
  peza2?: string;
  onEvidencia?: (peza: string) => void;
  children?: React.ReactNode;
}) {
  const p = pc != null ? Math.round(pc * 100) : null;
  return (
    <section className="bloque">
      <header>
        <p className="micro">{titulo}</p>
        {cifra != null && cifra > 0 && <span className="bloque-cifra">{gl(cifra)}</span>}
      </header>
      <p className="bloque-frase">{frase}</p>
      {detalle?.ambiguo && !detalle?.sen_reconto && (
        <p className="aviso-detalle">Ollo con esta cifra: {detalle.ambiguo}</p>
      )}
      {detalle?.sen_reconto && (
        <p className="aviso-detalle">{detalle.sen_reconto}</p>
      )}
      {children}
      {p != null && cifra && !detalle?.sen_reconto ? (
        <div className="posicion">
          <span role="img" aria-label={`Por riba do ${p} % dos concellos de Galicia`}>
            <i style={{ width: `${Math.max(2, p)}%` }} /><b className="mediana" />
          </span>
          <em>por riba do <b>{p} %</b> dos concellos
            {p >= 90 ? " · dos que máis ten" : p <= 10 ? " · dos que menos ten" : ""}</em>
        </div>
      ) : null}
      {/* O pé do bloque: abrir a lista e ir á fonte, un ao lado do outro.
          Estiveron soltos, e a lista abríase ENTRE eles: ao despregar,
          «de onde vén» marchaba ao final de sesenta filas e o pé do bloque
          quedaba partido en dous anacos que non se entendían xuntos. Agora
          os dous controis son unha fila e a lista ábrese debaixo.

          O botón da lista só sae se hai lista. Sesenta concellos tiñan un
          «Ver a lista» que ao premelo daba unha desculpa: un control que
          só pode decepcionar é peor ca non ter control. */}
      {((onAbrir && !!detalle?.itens?.length) || ((peza || peza2) && onEvidencia)) && (
        <div className="bloque-pes">
          {onAbrir && !!detalle?.itens?.length && (
            <button className="ver-lista" aria-expanded={!!aberto} onClick={onAbrir}>
              {aberto ? "Pechar a lista" : "Ver a lista"}
            </button>
          )}
          {peza && onEvidencia && (
            <button className="de-onde" onClick={() => onEvidencia(peza)}>
              de onde vén
            </button>
          )}
          {peza2 && onEvidencia && (
            <button className="de-onde" onClick={() => onEvidencia(peza2)}>
              e o resto
            </button>
          )}
        </div>
      )}
      {onAbrir && aberto && !!detalle?.itens?.length && (
        <Detalle fila={detalle} n={cifra ?? 0} />
      )}
    </section>
  );
}
/**
 * O que hai detrás dunha cifra.
 *
 * Todo o que se pode ligar, lígase á súa fonte: as persoas a Wikidata, a
 * Gazeta ao PDF do BOE, o DOG á disposición. Que unha cifra se poida seguir
 * ata o documento é o que distingue isto dunha infografía.
 *
 * A represión entra por aquí pero non dá nomes, e dise por que. Non é un
 * oco: é unha decisión, e as decisións explícanse.
 */
export function Detalle({ fila, n }: { fila: FilaDetalle | undefined; n: number }) {
  if (!fila?.itens?.length) return null;
  const restan = Math.max(0, fila.n - fila.itens.length);
  return (
    <div className="detalle-fila">
      {fila.resumo && (
        <p className="resumo-rep">{fila.resumo.join(" · ")}</p>
      )}
      <ul>
        {fila.itens.map((x, i) => (
          <li key={`${x.t}-${i}`}>
            {x.img && <img src={x.img} alt="" loading="lazy" />}
            <span>
              {x.url
                ? <a href={x.url} target="_blank" rel="noreferrer">{x.t}</a>
                : x.t}
              {x.s && <i>{x.s}</i>}
            </span>
          </li>
        ))}
      </ul>
      {/* A cabeceira do bloque conta o catalogado e a lista conta o que ten
          coordenada e nome, que en patrimonio son 1.671 e 1.477. Eran dous
          recontos distintos presentados como se fosen o mesmo. */}
      {n > fila.n && (
        <p className="fala-pe">A cifra de arriba, {n.toLocaleString("gl-ES")},
          é o total desta fonte neste concello. Aquí óllanse os
          {" "}{fila.n.toLocaleString("gl-ES")} que teñen ficha propia.</p>
      )}
      {/* «O resto está na colleita» non llo dicía nada a ninguén: colleita
          é como se chama aquí a recollida de datos, e quen le unha ficha
          non ten por que sabelo. E ademais non contestaba a pregunta que
          fai calquera que ve «60 de 658», que é onde están os outros 598.
          Están na fonte, e a fonte ábrese no botón que hai xusto debaixo. */}
      {/* Na represión as filas non son unha mostra do que se conta: son
          TIPOS de suceso. «Amósanse 3 de 508» líase como se houbese
          cincocentas oito filas e se ensinasen tres, e o que hai son tres
          tipoloxías sobre cincocentas oito persoas. */}
      {restan > 0 && !fila.sen_nomes && (
        <p className="fala-pe">Amósanse {fila.itens.length} de {fila.n.toLocaleString("gl-ES")}.
          {n > fila.n ? "" : " A lista enteira está na fonte, que se abre en "}
          {n > fila.n ? "" : <b>de onde vén</b>}{n > fila.n ? "" : "."}</p>
      )}
      {fila.nota && <p className="aviso-detalle">{fila.nota}</p>}
    </div>
  );
}

/**
 * As parroquias do concello.
 *
 * A parroquia é a unidade coa que a xente de aquí di de onde é. Ninguén é
 * «de Abegondo» a secas: é de Santaia, ou de Cabanas, e cada unha ten as
 * súas aldeas co seu nome. Os 3.785 dossiers levaban meses xerándose e non
 * se vían en ningures, así que aquí é onde saen.
 *
 * Cárganse cando se abre a tarxeta e non antes: son 313 ficheiros, un por
 * concello, e quen só mira o mapa non ten por que pagar ningún.
 */
export function Parroquias({ ine, sel, onSel }: {
  ine: string; sel: string | null;
  onSel: (uri: string | null, cadro?: number[]) => void;
}) {
  const [ps, setPs] = useState<Record<string, DossierParroquia> | null>(null);
  /* A concentración parcelaria por parroquia. Un ficheiro para as 1.044
     que a tiveron, e pídese só ao abrir unha ficha: quen mira o mapa non
     ten por que pagalo. */
  const [cp, setCp] = useState<Record<string, ConcentracionParroquia> | null>(null);

  useEffect(() => {
    let vivo = true;
    setPs(null);
    fetch(`/datos/parroquias-dossier/${ine}.json`)
      .then((r) => (r.ok ? r.json() : {}))
      .then((d) => { if (vivo) setPs(d); })
      .catch(() => { if (vivo) setPs({}); });
    return () => { vivo = false; };
  }, [ine]);

  /* A concentración pídese unha vez por sesión e non por concello: é un só
     ficheiro coas 1.044 parroquias que a tiveron. */
  useEffect(() => {
    let vivo = true;
    fetch("/datos/concentracion-parroquia.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => { if (vivo && d?.parroquias) setCp(d.parroquias); })
      .catch(() => {});
    return () => { vivo = false; };
  }, []);

  const lista = Object.entries(ps ?? {})
    .sort((a, b) => a[1].n.localeCompare(b[1].n, "gl"));
  if (!ps || !lista.length) return null;

  return (
    <div className="parroquias">
      <p className="micro">As súas parroquias</p>
      <p className="intro">{lista.length === 1
        ? "Ten unha soa parroquia."
        : `Ten ${lista.length} parroquias. Preme nunha para ver as súas aldeas.`}</p>
      {lista.map(([uri, p]) => {
        const abre = sel === uri;
        // O nome vén como «Abegondo (Santaia)»: diante o lugar e entre
        // parénteses a advocación, que é a que distingue dúas parroquias
        // que se chaman igual.
        const m = p.n.match(/^(.*?)\s*\((.*)\)\s*$/);
        return (
          <div key={uri} className={`parroquia${abre ? " aberta" : ""}`}>
            <button aria-expanded={abre}
              onClick={() => onSel(abre ? null : uri, p.b ?? undefined)}>
              <span className="nom">{m ? m[1] : p.n}
                {m && <i>{m[2]}</i>}</span>
              {/* Non se chama «cifras»: esa clase xa é a caixa
                  flotante da despoboación, que vai en position
                  absolute, e este span quedaba fóra da fila
                  pisando a parroquia seguinte. Segunda vez que
                  pasa isto, despois de .conta. */}
              <span className="resumo">
                {p.aldeas?.length === 1 ? "unha aldea"
                  : p.aldeas?.length ? `${p.aldeas.length} aldeas`
                  : "sen aldeas rexistradas"}
                {p.patrimonio === 1 ? " · un ben catalogado"
                  : p.patrimonio ? ` · ${p.patrimonio} bens catalogados` : ""}
              </span>
            </button>
            {abre && (
              <div className="detalle">
                {p.aldeas?.length > 0 && (
                  <p className="aldeas">{p.aldeas.join(" · ")}</p>
                )}
                {p.patrimonio_mostra?.length > 0 && (
                  <>
                    <p className="micro">Do que aquí se conserva</p>
                    <ul>{p.patrimonio_mostra.map((x) => <li key={x}>{x}</li>)}</ul>
                    {p.patrimonio > p.patrimonio_mostra.length && (
                      <p className="fala-pe">e {p.patrimonio - p.patrimonio_mostra.length} máis.</p>
                    )}
                  </>
                )}
                {p.gastronomia?.length > 0 && (
                  <div className="selos">
                    {p.gastronomia.map((g) => (
                      <span key={g.n}>{g.n}{g.sub ? ` · ${g.sub}` : ""}</span>
                    ))}
                  </div>
                )}
                {p.oral?.length > 0 && (
                  <p className="fala-pe">{fraseOral(p.oral.length)}</p>
                )}

                {/* ── Cando as leiras deixaron de ser mil ──────────────
                    Este é o dato que ninguén ten a esta escala: cantas
                    parcelas había nesta parroquia antes da concentración e
                    cantas fincas quedaron despois. As zonas asígnanse pola
                    xeometría, non polo nome.

                    E os topónimos que caen dentro dunha zona concentrada
                    cóntanse, pero NON se di que a concentración os borrase.
                    Un nome pode sobrevivir á leira, e pode perderse sen que
                    houbese concentración ningunha. Dise o que se sabe e a
                    relación déixase a quen le. */}
                {(() => {
                  const c = cp?.[uri];
                  if (!c?.zonas?.length) return null;
                  const antes = c.zonas.reduce(
                    (t, z) => t + (z.parcelas_antes ?? 0), 0);
                  const despois = c.zonas.reduce(
                    (t, z) => t + (z.fincas_despois ?? 0), 0);
                  const ha = c.zonas.reduce((t, z) => t + z.ha, 0);
                  const anos = c.zonas.map((z) => (z.acordo || z.decreto || "")
                    .slice(0, 4)).filter(Boolean).sort();
                  return (
                    <div className="pa-concentra">
                      <p className="micro">Cando as leiras deixaron de ser mil</p>
                      <p className="fala-pe">
                        {/* `glMil` nas cantidades de catro cifras: «1582
                            hectáreas» e «3873 parcelas» lense coma anos. */}
                        {reconto(c.zonas.length, "zona de concentración",
                          "zonas de concentración")} nesta parroquia, sobre{" "}
                        {glMil(Math.round(ha))}{" "}
                        {Math.round(ha) === 1 ? "hectárea" : "hectáreas"}
                        {anos.length
                          ? anos[0] === anos[anos.length - 1]
                            ? `, con acordo firme en ${anos[0]}`
                            : `, con acordos firmes entre ${anos[0]} e `
                              + `${anos[anos.length - 1]}`
                          : ""}.
                        {antes && despois
                          ? ` Onde había ${glMil(antes)} parcelas quedaron `
                            + `${glMil(despois)} fincas.`
                          : ""}
                      </p>
                      {c.toponimos_dentro > 0 && (
                        <p className="fala-pe">
                          Dentro desas zonas hai{" "}
                          {reconto(c.toponimos_dentro, "topónimo recollido",
                            "topónimos recollidos")}. Non se sabe cantos
                          seguen a dicirse: o que se sabe é que a leira que
                          os levaba deixou de existir como tal.
                        </p>
                      )}
                    </div>
                  );
                })()}
                {!p.aldeas?.length && !p.patrimonio && !p.gastronomia?.length
                  && !cp?.[uri]?.zonas?.length && (
                  <p className="fala-pe">Buscamos e non atopamos nada desta
                    parroquia. Non quere dicir que non o haxa.</p>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

/**
 * O que se buscou aquí, incluído o que non se atopou.
 *
 * A tarxeta amosaba un bloque por fonte **se había dato**, así que unha
 * fonte baleira e unha fonte sen colleitar desaparecían igual. Non é o
 * mesmo: «buscamos gravacións orais neste concello e non hai ningunha» é
 * unha afirmación, e «aínda non miramos aquí» é un oco. Son 2.292
 * afirmacións de ausencia que estaban calculadas, servidas e sen amosar.
 *
 * Vai ao final da ficha porque é o que se le cando xa se leu todo o demais
 * e queda a pregunta de sempre: e disto non hai nada, ou é que non o
 * buscastes?
 */
export function QueSabemos({ ine, cobertura }: {
  ine: string; cobertura: Cobertura | null;
}) {
  const [aberto, setAberto] = useState(false);
  const c = cobertura?.por_concello?.[ine];
  if (!c || !cobertura) return null;
  const filas = Object.entries(c)
    .map(([k, v]) => ({ k, ...v, etiqueta: cobertura.fontes[k]?.etiqueta ?? k }))
    .sort((a, b) => a.etiqueta.localeCompare(b.etiqueta, "gl"));
  const baleiras = filas.filter((f) => f.estado === "baleiro").length;
  const sen = filas.filter((f) => f.estado === "sen_colleitar").length;
  return (
    <section className="bloque sabemos">
      <button className="cab-sabemos" aria-expanded={aberto}
        onClick={() => setAberto((v) => !v)}>
        <p className="micro">O que buscamos aquí</p>
        <span>{filas.length - baleiras - sen} de {filas.length} fontes teñen
          algo{baleiras ? `; ${baleiras} buscáronse e non hai nada` : ""}
          {sen ? `; ${sen} aínda non se miraron` : ""}.</span>
        <i aria-hidden="true">{aberto ? "−" : "+"}</i>
      </button>
      {aberto && (
        <>
          <ul className="lista-sabemos">
            {filas.map((f) => (
              <li key={f.k} className={f.estado}>
                <span className="e">{f.etiqueta}</span>
                <span className="v">{f.estado === "hai"
                  ? gl(f.n)
                  : f.estado === "baleiro" ? "nada" : "sen mirar"}</span>
              </li>
            ))}
          </ul>
          <p className="nota-sabemos">{cobertura.nota}</p>
        </>
      )}
    </section>
  );
}
