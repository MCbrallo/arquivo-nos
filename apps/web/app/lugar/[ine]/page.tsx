import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { osConcellos, oLugar, asFontes, gl, daDe } from "@/lib/lugares";
import "../lugar.css";

/**
 * Unha páxina por concello. Trescentas trece, xeradas na construción.
 *
 * O atlas é unha soa páxina e o lugar vai no URL, así que para un buscador
 * este sitio tiña unha entrada e ningún contido. Isto non engade dato: colle
 * o que xa hai e dállo servido en HTML, co seu título, a súa descrición e as
 * súas fontes.
 *
 * A regra que non se salta: **estas páxinas non poden dicir nada que o atlas
 * non diga**. Nin unha frase de máis, nin un adxectivo que non sosteña unha
 * fonte. Se algún día se desvían, o problema non é que quedasen vellas: é
 * que hai dúas versións do mesmo e ningunha das dúas é a boa.
 */

export const dynamicParams = false;

/** Unha cifra por cento con un decimal, e coa coma que se usa en galego. */
const perCento = (parte: number, todo: number) =>
  ((parte / todo) * 100).toFixed(1).replace(".", ",");

export function generateStaticParams() {
  return osConcellos().map((c) => ({ ine: c.ine }));
}

/* En Next 15 `params` chega como promesa, tamén nas rutas estáticas: o
   armazón resérvase o dereito a resolvelo tarde. Hai que agardala. */
export async function generateMetadata(
  { params }: { params: Promise<{ ine: string }> }): Promise<Metadata> {
  const l = oLugar((await params).ine);
  if (!l) return {};
  const anacos = [
    `${gl(l.parroquias)} parroquias`,
    l.hoxe ? `${gl(l.hoxe.xente)} veciños en ${l.hoxe.ano}` : null,
    l.censoDende ? `censos desde ${l.censoDende}` : null,
  ].filter(Boolean);
  return {
    title: `${l.n}, na provincia ${daDe(l.provincia)} · ARQUIVO NÓS`,
    /* «Todo o que sabemos de X» soaba a promesa e non a descrición. Isto di o que hai, que é o que
       precisa quen busca o nome dun concello. */
    description: `A memoria de ${l.n}: ${anacos.join(", ")}, `
      + "patrimonio, historia e xente, cada dato coa fonte da que sae.",
    alternates: { canonical: `/lugar/${l.ine}` },
    openGraph: {
      type: "article",
      locale: "gl_ES",
      title: `${l.n}, no ARQUIVO NÓS`,
      description: l.destaque
        ?? `O que sabemos de ${l.n}, coa fonte de cada dato.`,
      url: `https://arquivonos.com/lugar/${l.ine}`,
    },
  };
}

export default async function Paxina(
  { params }: { params: Promise<{ ine: string }> }) {
  const l = oLugar((await params).ine);
  if (!l) notFound();

  const hai = l.cobertura.filter((f) => f.estado === "hai");
  const baleiro = l.cobertura.filter((f) => f.estado === "baleiro");
  const sen = l.cobertura.filter((f) => f.estado === "sen_colleitar");

  /* Outros concellos da mesma provincia. Non é adorno: son as ligazóns que
     fan que estas trescentas trece páxinas sexan un sitio e non trescentos
     trece calexóns sen saída. */
  const veciños = osConcellos()
    .filter((c) => c.provincia === l.provincia && c.ine !== l.ine)
    .slice(0, 12);

  return (
    <main className="lugar">
      <div className="lugar-dentro">
        <header className="lugar-cab">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/simbolos/logo.svg" alt="" />
          <Link href="/" className="lugar-marca">ARQUIVO <b>NÓS</b></Link>
        </header>

        <p className="lugar-onde">Concello · {l.provincia}</p>
        <h1>{l.n}</h1>
        {l.destaque && <p className="lugar-destaque">{l.destaque}</p>}
        <Link href={`/?lugar=${l.ine}`} className="lugar-abrir">
          Ábreo no mapa
        </Link>

        <section>
          <h2>Cantos son, e cantos foron</h2>
          <div className="lugar-cifras">
            {l.hoxe && (
              <div>
                <span className="n">{gl(l.hoxe.xente)}</span>
                <span className="q">veciños en {l.hoxe.ano}</span>
              </div>
            )}
            {l.maiorCenso && (
              <div>
                <span className="n">{gl(l.maiorCenso.xente)}</span>
                <span className="q">o maior censo, en {l.maiorCenso.ano}</span>
              </div>
            )}
            <div>
              <span className="n">{gl(l.parroquias)}</span>
              <span className="q">parroquias</span>
            </div>
          </div>
          {l.hoxe && l.maiorCenso && (
            <p style={{ marginTop: 18 }}>
              {l.maiorCenso.xente > l.hoxe.xente
                ? <>No censo de {l.maiorCenso.ano} eran{" "}
                  <b>{gl(l.maiorCenso.xente - l.hoxe.xente)} máis</b> ca hoxe,
                  {" "}un {perCento(l.maiorCenso.xente - l.hoxe.xente,
                    l.maiorCenso.xente)} % daquel censo.</>
                : <>Nunca se censou aquí máis xente ca a que hai hoxe
                  {l.censoDende ? `, e a serie empeza en ${l.censoDende}` : ""}.</>}
              {" "}A cifra de hoxe é do padrón e a outra dun censo: compáranse,
              pero non son o mesmo reconto.
            </p>
          )}
        </section>

        <section>
          <h2>O que hai rexistrado</h2>
          <ul className="lugar-cobertura">
            {hai.map((f) => (
              <li key={f.chave}>
                <span className="que">{f.etiqueta}</span>
                <span className="conta">{gl(f.n)}</span>
                {f.nota && <span className="aviso">{f.nota}</span>}
              </li>
            ))}
          </ul>
        </section>

        {baleiro.length > 0 && (
          <section>
            <h2>O que se buscou e non hai</h2>
            <p>
              Isto non é un oco do arquivo: é o resultado de mirar. Nestas
              fontes buscouse en {l.n} e non apareceu nada.
            </p>
            <ul className="lugar-cobertura">
              {baleiro.map((f) => (
                <li key={f.chave}>
                  <span className="que">{f.etiqueta}</span>
                  <span className="nada">nada aquí</span>
                  {f.nota && <span className="aviso">{f.nota}</span>}
                </li>
              ))}
            </ul>
          </section>
        )}

        {sen.length > 0 && (
          <section>
            <h2>O que aínda non se mirou</h2>
            <p>
              E isto si é un oco, e dise. Un cero destes non significa que non
              haxa: significa que aquí aínda non buscamos.
            </p>
            <ul className="lugar-cobertura">
              {sen.map((f) => (
                <li key={f.chave}>
                  <span className="que">{f.etiqueta}</span>
                  <span className="nada">sen colleitar</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {veciños.length > 0 && (
          <section>
            <h2>Máis lugares {daDe(l.provincia)}</h2>
            <div className="lugar-veciños">
              {veciños.map((c) => (
                <Link key={c.ine} href={`/lugar/${c.ine}`}>{c.n}</Link>
              ))}
              <Link href="/lugar">Ver os 313</Link>
            </div>
          </section>
        )}

        <section className="lugar-fontes">
          <h2>De onde sae isto</h2>
          <ul>
            {asFontes().map((f) => (
              <li key={f.que}>
                <b>{f.que}:</b>{" "}
                <a href={f.url} rel="noopener">{f.quen}</a>. {f.aviso}
              </li>
            ))}
            <li>
              O resto de recontos e as súas fontes amósanse en cada capa do
              atlas e na folla de fontes de <Link href="/">arquivonos.com</Link>.
            </li>
          </ul>
        </section>
      </div>

      {/* O que un buscador entende: isto é un lugar, e o que hai del é un
          conxunto de datos con licenza e autor. */}
      <script type="application/ld+json" suppressHydrationWarning
        dangerouslySetInnerHTML={{ __html: JSON.stringify({
          "@context": "https://schema.org",
          "@type": "Place",
          name: l.n,
          url: `https://arquivonos.com/lugar/${l.ine}`,
          address: { "@type": "PostalAddress", addressRegion: l.provincia,
                     addressCountry: "ES" },
          containedInPlace: { "@type": "Place", name: "Galicia" },
          identifier: { "@type": "PropertyValue",
                        propertyID: "INE", value: l.ine },
          subjectOf: {
            "@type": "Dataset",
            name: `Datos de ${l.n} no Arquivo NÓS`,
            license: "https://creativecommons.org/licenses/by/4.0/",
            creator: { "@type": "Person", name: "Michael Cebral",
                       url: "https://mcebral.com" },
          },
        }) }} />
    </main>
  );
}
