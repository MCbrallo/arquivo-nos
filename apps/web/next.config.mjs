/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // O paquete core está fóra de apps/web: hai que deixar que Next o compile.
  transpilePackages: [],
  experimental: {
    // Permite importar tokens.css desde ../../packages/core
    externalDir: true,
  },
  /**
   * Os datos poden gardarse; o HTML non.
   *
   * Next serve `public/` con `max-age=0`, así que na segunda visita o
   * navegador nin sequera pregunta: volve baixar os catrocentos kB enteiros.
   * En 3G iso son os mesmos quince segundos de espera cada vez que alguén
   * volve, para uns ficheiros que só cambian cando corre `construir.py`.
   *
   * Unha hora de caché e un día de `stale-while-revalidate`: quen volve o
   * mesmo día ve o mapa ao instante e a actualización baixa por detrás.
   */
  async headers() {
    return [
      {
        source: "/datos/:ruta*",
        headers: [
          { key: "Cache-Control",
            value: "public, max-age=3600, stale-while-revalidate=86400" },
        ],
      },
      {
        source: "/atlas/:ruta*",
        headers: [
          { key: "Cache-Control",
            value: "public, max-age=86400, stale-while-revalidate=604800" },
        ],
      },
    ];
  },
};

export default nextConfig;
