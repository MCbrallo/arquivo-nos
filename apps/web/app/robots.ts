import type { MetadataRoute } from "next";

/**
 * Que pode mirar un buscador.
 *
 * Todo menos `/datos/`, que non son páxinas senón os ficheiros de dato que
 * a aplicación baixa: xeojsóns de varios megas, series censais, capas de
 * puntos. Indexalos non lle serve a ninguén que busque «que hai en
 * Sarreaus», e gasta o orzamento de rastrexo en cousas que non se len.
 *
 * Os datos seguen sendo públicos e alcanzables: o que se pide é que non
 * se indexen, non que non se poidan abrir. O rexistro de fontes da páxina
 * segue dicindo de onde sae cada un.
 */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: "*", allow: "/", disallow: ["/datos/", "/glyphs/"] }],
    sitemap: "https://arquivonos.com/sitemap.xml",
    host: "https://arquivonos.com",
  };
}
