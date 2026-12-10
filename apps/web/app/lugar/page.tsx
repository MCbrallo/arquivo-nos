import type { Metadata } from "next";
import Link from "next/link";
import { osConcellos, gl } from "@/lib/lugares";
import "./lugar.css";

/**
 * O índice dos 313.
 *
 * Existe por dúas razóns e as dúas importan igual. Unha: sen el, as
 * trescentas trece páxinas de lugar serían illas ás que só se chega polo
 * mapa do sitio, e unha páxina á que ninguén liga é unha páxina que ninguén
 * atopa. Dúas: hai xente que non quere un mapa, quere unha lista co nome do
 * seu concello, e ata hoxe non a había.
 */

export const metadata: Metadata = {
  title: "Os 313 concellos de Galicia · ARQUIVO NÓS",
  description:
    "A lista dos 313 concellos de Galicia, cada un coa súa páxina: canta "
    + "xente ten e canta tivo, o que se conserva, a xente que naceu alí e o "
    + "que aínda non atopamos.",
  alternates: { canonical: "/lugar" },
};

const PROVINCIAS = ["A Coruña", "Lugo", "Ourense", "Pontevedra"];

export default function Paxina() {
  const todos = osConcellos();
  return (
    <main className="lugar">
      <div className="lugar-dentro">
        <header className="lugar-cab">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/simbolos/logo.svg" alt="" />
          <Link href="/" className="lugar-marca">ARQUIVO <b>NÓS</b></Link>
        </header>

        <p className="lugar-onde">Índice</p>
        <h1>Os {gl(todos.length)} concellos</h1>
        <p className="lugar-destaque">
          Cada un coa súa páxina: canta xente ten e canta tivo, o que se
          conserva, e tamén o que se buscou e non hai.
        </p>
        <Link href="/" className="lugar-abrir">Volver ao mapa</Link>

        {PROVINCIAS.map((p) => {
          const seus = todos.filter((c) => c.provincia === p);
          if (!seus.length) return null;
          return (
            <section key={p} className="lugar-indice">
              <h2>{p} <span style={{ fontSize: 15, opacity: .6 }}>
                {gl(seus.length)}</span></h2>
              <ul className="lugar-lista">
                {seus.map((c) => (
                  <li key={c.ine}>
                    <Link href={`/lugar/${c.ine}`}>{c.n}</Link>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
    </main>
  );
}
