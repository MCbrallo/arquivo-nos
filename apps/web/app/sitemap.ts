import type { MetadataRoute } from "next";
import { osConcellos } from "@/lib/lugares";

/**
 * O mapa do sitio, xerado dos datos e non escrito a man.
 *
 * Son a portada, as sete lentes e as 313 páxinas de lugar. Os concellos
 * lense de `indice.json`: se mañá hai un máis, o mapa do sitio entérase
 * só, que é a mesma regra que rexe todo o demais.
 */
const CASA = "https://arquivonos.com";

/* As mesmas sete de `CATEGORIAS` en lib/atlas.ts. Escríbense aquí porque
   importar o módulo do atlas arrastraría MapLibre a un ficheiro que corre
   no servidor. Unha lista escrita envellece: por iso a porta `social.py`
   compáraa con `CATEGORIAS`. */
const LENTES = ["terra", "destacados", "historia", "cultura", "gastro",
                "lendas", "xente"];

export default function sitemap(): MetadataRoute.Sitemap {
  const hoxe = new Date();
  return [
    { url: CASA, lastModified: hoxe, changeFrequency: "weekly", priority: 1 },
    { url: `${CASA}/lugar`, lastModified: hoxe,
      changeFrequency: "monthly", priority: 0.9 },
    ...LENTES.map((l) => ({
      url: `${CASA}/?lente=${l}`,
      lastModified: hoxe,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
    ...osConcellos().map((c) => ({
      url: `${CASA}/lugar/${c.ine}`,
      lastModified: hoxe,
      changeFrequency: "monthly" as const,
      priority: 0.8,
    })),
  ];
}
