import { chromium } from "playwright";
const TAM = [[360, 640, "360"], [390, 844, "390"], [414, 896, "414"]];
const LENTES = ["terra", "destacados", "historia", "cultura", "gastro", "lendas", "xente"];
const b = await chromium.launch();
const revisar = async (p, et) => {
  const r = await p.evaluate(() => {
    const W = innerWidth;
    const rolan = new Set([...document.querySelectorAll("main.atlas *")].filter(x=>{const o=getComputedStyle(x).overflowX;return o==="auto"||o==="scroll";}));
    const dentroDunRolador = (e)=>{let n=e.parentElement;while(n){if(rolan.has(n))return true;n=n.parentElement;}return false;};
    const vis = [...document.querySelectorAll("main.atlas *")].filter((e) => {
      const s = getComputedStyle(e);
      if (s.display === "none" || s.visibility === "hidden") return false;
      const b = e.getBoundingClientRect();
      return b.width > 2 && b.height > 2;
    });
    const fóra = [], pequenos = [];
    for (const e of vis) {
      const bb = e.getBoundingClientRect();
      if ((bb.right > W + 1 || bb.left < -1) && !dentroDunRolador(e)) {
        fóra.push(`${e.className.toString().slice(0,24) || e.tagName}@${Math.round(bb.left)}..${Math.round(bb.right)}`);
      }
      if ((e.tagName === "BUTTON" || e.tagName === "A") && e.offsetParent
          && (bb.height < 34 || bb.width < 34)) {
        pequenos.push(`${(e.className.toString().split(" ")[0]||e.tagName).slice(0,20)}:${Math.round(bb.width)}x${Math.round(bb.height)}`);
      }
    }
    return { rolaH: document.documentElement.scrollWidth > W + 1,
      fóra: [...new Set(fóra)].slice(0, 7), pequenos: [...new Set(pequenos)].slice(0, 7) };
  });
  const mal = r.rolaH || r.fóra.length || r.pequenos.length;
  console.log(`  ${et.padEnd(12)} ${mal ? "✗" : "ok"}`
    + (r.rolaH ? " ROLA-H" : "")
    + (r.fóra.length ? `\n      fóra: ${JSON.stringify(r.fóra)}` : "")
    + (r.pequenos.length ? `\n      tocar: ${JSON.stringify(r.pequenos)}` : ""));
};
for (const [w, h, nome] of TAM) {
  console.log(`\n══ ${nome} (${w}x${h}) ══`);
  for (const l of LENTES) {
    const p = await b.newPage({ viewport: { width: w, height: h },
      deviceScaleFactor: 2, isMobile: true, hasTouch: true });
    await p.addInitScript(() => localStorage.setItem("gos-coach", "visto"));
    await p.goto(`http://localhost:5000/?lente=${l}`, { waitUntil: "networkidle" });
    await p.waitForTimeout(7000);
    await revisar(p, l);
    await p.close();
  }
}
await b.close();
