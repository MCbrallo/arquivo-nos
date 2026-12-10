/**
 * As contas de cor, e nada máis.
 *
 * Isto estaba dentro de `cores.mjs`, que ademais de calcular le o código,
 * compara as paletas e imprime un informe. Mentres foi o único que as
 * usaba, dou igual.
 *
 * Deixou de dar igual o día que `paleta.py` quixo usar a MESMA fórmula
 * para medir a paleta contra as fotografías de 1956: ao importar
 * `cores.mjs` executábase tamén o informe, e a saída viña coa auditoría
 * pegada diante do JSON.
 *
 * A alternativa era copiar CIEDE2000 nun segundo sitio. Dúas copias da
 * mesma conta acaban sendo dúas contas distintas, e a que falla é a que
 * ninguén mira. Así que se parte: aquí as contas, alí o informe.
 */


/* ── cor ────────────────────────────────────────────────────────────────── */

const lineal = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const rgb = (hex) => {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255].map((x) => x / 255);
};

function lab(hex) {
  const [r, g, b] = rgb(hex).map(lineal);
  const X = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047;
  const Y = r * 0.2126 + g * 0.7152 + b * 0.0722;
  const Z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883;
  const f = (x) => (x > 0.008856 ? Math.cbrt(x) : 7.787 * x + 16 / 116);
  return [116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))];
}

/** CIEDE2000. A fórmula longa, porque as curtas mentiron aquí antes. */
export function deltaE(hexA, hexB) {
  const [L1, a1, b1] = lab(hexA);
  const [L2, a2, b2] = lab(hexB);
  const C1 = Math.hypot(a1, b1);
  const C2 = Math.hypot(a2, b2);
  const Cm = (C1 + C2) / 2;
  const G = 0.5 * (1 - Math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)));
  const A1 = (1 + G) * a1;
  const A2 = (1 + G) * a2;
  const Cp1 = Math.hypot(A1, b1);
  const Cp2 = Math.hypot(A2, b2);
  const gr = (x) => (x < 0 ? x + 360 : x);
  const h1 = Cp1 === 0 ? 0 : gr((Math.atan2(b1, A1) * 180) / Math.PI);
  const h2 = Cp2 === 0 ? 0 : gr((Math.atan2(b2, A2) * 180) / Math.PI);
  const dL = L2 - L1;
  const dC = Cp2 - Cp1;
  let dh = 0;
  if (Cp1 * Cp2 !== 0) {
    dh = h2 - h1;
    if (dh > 180) dh -= 360;
    else if (dh < -180) dh += 360;
  }
  const dH = 2 * Math.sqrt(Cp1 * Cp2) * Math.sin((dh * Math.PI) / 360);
  const Lm = (L1 + L2) / 2;
  const Cpm = (Cp1 + Cp2) / 2;
  let hm = h1 + h2;
  if (Cp1 * Cp2 !== 0) {
    if (Math.abs(h1 - h2) > 180) hm += hm < 360 ? 360 : -360;
    hm /= 2;
  }
  const T = 1 - 0.17 * Math.cos(((hm - 30) * Math.PI) / 180)
    + 0.24 * Math.cos((2 * hm * Math.PI) / 180)
    + 0.32 * Math.cos(((3 * hm + 6) * Math.PI) / 180)
    - 0.2 * Math.cos(((4 * hm - 63) * Math.PI) / 180);
  const Sl = 1 + (0.015 * (Lm - 50) ** 2) / Math.sqrt(20 + (Lm - 50) ** 2);
  const Sc = 1 + 0.045 * Cpm;
  const Sh = 1 + 0.015 * Cpm * T;
  const Rt = -2 * Math.sqrt(Cpm ** 7 / (Cpm ** 7 + 25 ** 7))
    * Math.sin((60 * Math.exp(-(((hm - 275) / 25) ** 2)) * Math.PI) / 180);
  return Math.sqrt(
    (dL / Sl) ** 2 + (dC / Sc) ** 2 + (dH / Sh) ** 2
    + Rt * (dC / Sc) * (dH / Sh),
  );
}

/**
 * Simulación de dicromacía polo método de Brettel, Viénot e Mollon, na
 * versión de matriz de Viénot 1999, que é a que usan as ferramentas de
 * accesibilidade e a que se pode reproducir.
 */
const MATRICES = {
  protanopia: [
    [0.11238, 0.88762, 0], [0.11238, 0.88762, 0], [0.00401, -0.00401, 1],
  ],
  deuteranopia: [
    [0.29275, 0.70725, 0], [0.29275, 0.70725, 0], [-0.02234, 0.02234, 1],
  ],
};
const M_LMS = [
  [17.8824, 43.5161, 4.11935],
  [3.45565, 27.1554, 3.86714],
  [0.0299566, 0.184309, 1.46709],
];
const M_RGB = [
  [0.080944, -0.13050, 0.116721],
  [-0.010248, 0.054019, -0.113614],
  [-0.000365, -0.004122, 0.693513],
];
const mul = (M, v) => M.map((f) => f[0] * v[0] + f[1] * v[1] + f[2] * v[2]);
const hexa = (v) => "#" + v.map((x) => {
  const c = Math.round(Math.max(0, Math.min(1, x)) * 255);
  return c.toString(16).padStart(2, "0");
}).join("");

export function simular(hex, tipo) {
  if (tipo === "normal") return hex;
  const lms = mul(M_LMS, rgb(hex).map(lineal));
  const fin = mul(M_RGB, mul(MATRICES[tipo], lms));
  const gamma = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
  return hexa(fin.map(gamma));
}

/* Os limiares. Por baixo destes dous non se distinguen. */
export const LIMIAR = { normal: 12, protanopia: 9, deuteranopia: 9 };
