/**
 * A porta de cor para a paleta medida, coa MESMA fórmula que vixía o mapa.
 *
 * Non se reescribe CIEDE2000 aquí nin en Python. `scripts/paleta.py` fai o
 * traballo de imaxe, que é onde Python é bo, e mándalle as candidatas a
 * esta porta, que importa `deltaE` e `simular` de `cores.mjs`.
 *
 * Se algún día se corrixe a fórmula, corríxese nun sitio e as dúas portas
 * cambian á vez. Dúas copias da mesma conta acaban sempre en dúas contas
 * distintas, e a que falla é a que ninguén mira.
 *
 * Entrada por stdin: `{"cores": ["#aabbcc", ...]}`
 * Saída por stdout: `{"pasan": [...], "chocan": [{a, b, vision, de}]}`
 */
import { deltaE, simular, LIMIAR } from "./cor.mjs";

const entrada = JSON.parse(await new Promise((ok) => {
  let b = ""; process.stdin.on("data", (d) => (b += d)); process.stdin.on("end", () => ok(b));
}));

const pasan = [];
const chocan = [];
for (const cor of entrada.cores) {
  let choque = null;
  for (const xa of pasan) {
    for (const vision of Object.keys(LIMIAR)) {
      const d = deltaE(simular(cor, vision), simular(xa, vision));
      if (d < LIMIAR[vision]) { choque = { a: cor, b: xa, vision, de: +d.toFixed(1) }; break; }
    }
    if (choque) break;
  }
  if (choque) chocan.push(choque); else pasan.push(cor);
}
process.stdout.write(JSON.stringify({ pasan, chocan }));
