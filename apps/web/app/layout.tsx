import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Metadata } from "next";
import { IBM_Plex_Mono, Instrument_Sans } from "next/font/google";
import localFont from "next/font/local";
import "@fontsource/redaction/latin-400.css";
import "@fontsource/redaction/latin-700.css";
import "@fontsource/redaction-35/latin-400.css";
import "@fontsource/redaction-70/latin-400.css";
import "./globais.css";

/**
 * As catro voces do arquivo.
 *
 * Antes eran dúas, Fraunces e Instrument Sans, e servían para distinguir un
 * título dun parágrafo. Isto é outra cousa: **cada voz di que clase de cousa
 * está a falar**, e unha delas di canto o sabemos.
 *
 * Cárganse todas desde o noso propio dominio. Non é comodidade: unha ligazón
 * a un servidor de tipos alleo faría que cada visita llo dixese a un
 * terceiro, e este proxecto non ten por que contarlle a ninguén quen mira o
 * mapa de Galicia.
 *
 * ## 1. A voz da casa: Galicia Futura
 *
 * Tres tipos modulares monoespaciados de Costa para a Cidade da Cultura.
 * Cada un por separado é ilexible, un terzo de cada letra; **superpostos os
 * tres, lese**. Pesan catro kilobytes cada un.
 *
 * Ten dúas limitacións que mandan sobre como se usa, e non son opinión:
 * **non ten maiúsculas** (só a a z) e non ten todos os signos. Si ten os
 * acentos galegos completos, que é o que fai posible usala aquí. Polo tanto
 * úsase **sempre en minúscula** e só en texto que escribimos nós, e hai unha
 * porta (`scripts/glifos.py`) que comproba que ningunha frase leve un signo
 * que a tipografía non teña. Un cadrado baleiro na pantalla é un erro noso,
 * non da tipografía.
 *
 * ## 2. A voz de lectura, e o eixo de certeza: Redaction
 *
 * Redaction ten **sete graos de degradación da mesma letra**. Nun proxecto
 * sobre a perda iso non é un efecto: é un eixo semántico, e os datos para
 * asignalo xa se calculan en cada construción.
 *
 *   grao 0    o que se comprobou contra a fonte viva
 *   grao 35   o reconto que houbo que retirar por non poder sosterse
 *   grao 70   o que xa non está: aldeas baleiras, asolagadas, parcelas
 *
 * **Non se usan os graos 10 e 100.** O 10 non se distingue do 0 e cargalo
 * sería peso sen información. O 100 é o máis expresivo de todos e por iso
 * mesmo se descarta: rompe a letra ata un punto que non se pode defender
 * diante da porta de accesibilidade. Neste proxecto o que non se pode
 * defender non se publica, e iso vale tamén para o que é bonito.
 *
 * Os graos 35 e 70 só se usan en tamaño de display, nunca en texto de
 * lectura, e hai preferencia para apagalos.
 *
 * ## 3. A voz de rexistro: IBM Plex Mono
 *
 * Códigos INE, coordenadas, datas, licenzas, números de ficha. Esta voz non
 * existía e é a que máis traballo fai: un `gal:concello:ine:36008` en
 * monoespaciada dentro dunha ficha en serif di só coa forma «isto é o
 * expediente, aquilo é a persoa». Hoxe todo ía coa mesma letra e por iso
 * houbo que pregar os códigos ao final para que non molestasen.
 *
 * ## 4. A voz de interface: Instrument Sans
 *
 * Botóns, rótulos e controis. Segue igual porque segue estando ben.
 */
const casa = localFont({
  src: [
    { path: "../public/tipos/GaliciaFutura-01-Regular.otf", weight: "400", style: "normal" },
  ],
  display: "swap",
  variable: "--tipo-casa-1",
});
const casa2 = localFont({
  src: [
    { path: "../public/tipos/GaliciaFutura-02-Regular.otf", weight: "400", style: "normal" },
  ],
  display: "swap",
  variable: "--tipo-casa-2",
});
const casa3 = localFont({
  src: [
    { path: "../public/tipos/GaliciaFutura-03-Regular.otf", weight: "400", style: "normal" },
  ],
  display: "swap",
  variable: "--tipo-casa-3",
});

const rexistro = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  display: "swap",
  variable: "--tipo-mono",
});

const sans = Instrument_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
  variable: "--tipo-sans",
});

/* O sitio en vivo. Sen `metadataBase` os URL relativos das imaxes sociais
   non se resolven e a tarxeta sae sen imaxe: é o fallo máis común e o máis
   silencioso, porque en local funciona igual. */
const CASA = new URL("https://arquivonos.com");
const TITULO = "ARQUIVO NÓS · A memoria do noso país";
/* A miniatura que se ve ao pegar a ligazón. Debúxaa
   `scripts/tarxeta-social.mjs` coa xeometría real dos concellos e coas
   cifras do dato, e vive no repo: unha imaxe social que só existise
   despois de construír non se vería nas dúas primeiras semanas, que son
   as que importan. A porta `social.py` comproba que siga aí e que diga o
   que din os datos de hoxe. */
/* As cifras dos datos estruturados lense do mesmo ficheiro que as le todo
   o demais, e lense aquí porque isto é un compoñente de servidor: pásalle
   ao HTML xa resolto e non chega nin un byte de máis ao navegador. A regra
   da casa non ten excepción por ser un bloque que só len as máquinas. */
const CIFRAS = JSON.parse(readFileSync(
  join(process.cwd(), "public", "datos", "cifras.json"), "utf-8")) as
  Record<string, number>;
const gl = (n: number) => n.toLocaleString("gl-ES");

const TARXETA = {
  url: "/social/tarxeta.png",
  width: 1200,
  height: 630,
  alt: "ARQUIVO NÓS, a memoria do noso país: o atlas de Galicia, "
    + "coa silueta dos seus concellos debuxada",
  type: "image/png",
};
const DESCRICION =
  "Un atlas de Galicia lugar por lugar: territorio, patrimonio, historia, "
  + "cultura e fala sobre un só mapa. Cada dato leva a fonte da que sae.";

export const metadata: Metadata = {
  // Sen raia: nesta casa non se usan guións nin raias no texto que le a xente.
  metadataBase: CASA,
  title: TITULO,
  description: DESCRICION,
  applicationName: "Arquivo NÓS",
  authors: [{ name: "Michael Cebral", url: "https://mcebral.com" }],
  creator: "Michael Cebral",
  keywords: [
    "Galicia", "atlas", "memoria territorial", "patrimonio galego",
    "concellos", "parroquias", "toponimia", "historia de Galicia",
    "camiños de Santiago", "despoboación", "datos abertos",
  ],
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    locale: "gl_ES",
    url: CASA.toString(),
    siteName: "Arquivo NÓS",
    title: TITULO,
    description: DESCRICION,
    images: [TARXETA],
  },
  twitter: {
    card: "summary_large_image",
    title: TITULO,
    description: DESCRICION,
    images: [TARXETA],
  },
  robots: {
    index: true, follow: true,
    googleBot: { index: true, follow: true, "max-image-preview": "large" },
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // Un só modo, o claro: retiráronse o escuro e o arquivo. O atributo
    // queda porque os tokens de `modos.css` colgan del.
    <html lang="gl" data-modo="claro"
      className={`${casa.variable} ${casa2.variable} ${casa3.variable} `
        + `${rexistro.variable} ${sans.variable}`}>
      <body>
        {/* JSON-LD: dille a un buscador que isto é un sitio con datos, de
            quen é e con que licenza. Non repite nada que non estea xa na
            páxina. */}
        <script type="application/ld+json" suppressHydrationWarning
          dangerouslySetInnerHTML={{ __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "WebSite",
            name: "Arquivo NÓS",
            alternateName: "ARQUIVO NÓS",
            url: CASA.toString(),
            description: DESCRICION,
            inLanguage: "gl",
            author: { "@type": "Person", name: "Michael Cebral",
                      url: "https://mcebral.com" },
            about: { "@type": "Place", name: "Galicia" },
            image: CASA.toString() + "social/tarxeta.png",
          }) }} />
        {/* E o que é de verdade: un conxunto de datos sobre Galicia. As
            cifras veñen de `cifras.json` polo xerador de `datos.ts`, non
            de aquí: nesta casa non se escribe un número a man nin nun
            bloque que só len as máquinas. */}
        <script type="application/ld+json" suppressHydrationWarning
          dangerouslySetInnerHTML={{ __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "Dataset",
            name: "Arquivo NÓS, atlas da memoria territorial de Galicia",
            description: `${gl(CIFRAS.concellos)} concellos, `
              + `${gl(CIFRAS.parroquias)} parroquias e `
              + `${gl(CIFRAS.toponimos)} topónimos de Galicia, cada un coa `
              + "fonte oficial da que sae.",
            url: CASA.toString(),
            inLanguage: "gl",
            license: "https://creativecommons.org/licenses/by/4.0/",
            creator: { "@type": "Person", name: "Michael Cebral",
                       url: "https://mcebral.com" },
            spatialCoverage: { "@type": "Place", name: "Galicia",
                               address: { "@type": "PostalAddress",
                                          addressCountry: "ES" } },
            keywords: ["Galicia", "toponimia", "patrimonio", "parroquias",
                       "memoria territorial"],
          }) }} />
        {children}
      </body>
    </html>
  );
}
