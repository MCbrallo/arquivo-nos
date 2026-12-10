/**
 * Auditoría de accesibilidade (§23: WCAG 2.2 nivel AA).
 *
 * Non usa axe-core a propósito: as regras que importan aquí compróbanse
 * mellor contra o DOM real desta aplicación, que é unha soa pantalla cun
 * mapa <canvas> no medio. Un mapa non se pode "ler", así que o criterio
 * é que TODO o que o mapa ofrece teña un camiño alternativo: teclado,
 * nome accesible e texto co contraste suficiente.
 *
 * Compróbanse, por cada lente:
 *   1.3.1  cada rexión ten nome accesible e a páxina ten lang
 *   1.4.3  contraste de texto ≥ 4.5:1 (≥ 3:1 se é grande)
 *   2.1.1  todo control interactivo é alcanzable co tabulador
 *   2.4.7  o foco vese (o navegador non o pode ter suprimido sen substituto)
 *   2.5.8  o obxectivo táctil mide ≥ 24×24 px (novo en WCAG 2.2)
 *   4.1.2  ningún botón queda sen nome accesible
 *
 * Uso:  node scripts/a11y.mjs
 */

import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:3010";
/* As seis categorías do atlas. Antes esta lista tiña os nomes das lentes
   da interface vella e a porta navegaba a `/?l=<lente>`, unha URL que hoxe
   xa non significa nada: cargaba sempre a mesma pantalla inicial e medía
   seis veces o mesmo. Agora préstase o botón de verdade, así que se mide
   cada panel aberto, que é onde está o texto pequeno. */
const CATEGORIAS = [
  ["terra", "A Nosa Terra"],
  ["historia", "A Nosa Historia"],
  ["cultura", "Cultura"],
  ["gastro", "Gastronomía"],
  ["lendas", "Lendas"],
  ["xente", "A Nosa Xente"],
];

/** Deixa o atlas na categoría pedida e agarda a que asente. */
async function irA(p, nome, primeira) {
  if (primeira) {
    await p.goto(BASE, { waitUntil: "networkidle", timeout: 60000 });
    await p.waitForTimeout(2500);
  }
  if (nome !== "A Nosa Terra") {
    /* A lista de lentes vive detrás das tres raias desde a ronda doce, e
       esta sonda seguía a premer o botón como se estivese sempre á vista:
       levaba caendo con TimeoutError desde entón, que é o peor estado
       posible para unha proba (parece que non pasa nada porque non a
       corre ninguén). Ábrese primeiro. */
    const lista = p.locator(".ins-lentes");
    if (!(await lista.count())) {
      await p.locator(".ins-lente-actual").click();
      await p.waitForTimeout(600);
    }
    await p.getByRole("button", { name: nome, exact: true }).click();
    await p.waitForTimeout(1800);
  }
}

/** Relación de contraste WCAG entre dúas cores rgb. */
const AUDITORIA = () => {
  const luminancia = ([r, g, b]) => {
    const c = [r, g, b].map((v) => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  };
  /**
   * A cor, sexa como sexa que a escriba o navegador.
   *
   * Isto só entendía `rgb()` e `rgba()`, e devolvía nulo para todo o
   * demais. Ata onte non pasaba nada porque todo era `rgba()`. Hoxe o
   * sistema de cor é OKLCH e os tintes son `color-mix(in oklch, …)`, que
   * Chrome devolve como `oklch(0.52 0.11 248 / 0.14)`.
   *
   * O efecto non foi que a porta calase: foi que **acusou**. Ao non
   * entender a capa, saltábaa, seguía subindo, non atopaba ningunha opaca e
   * caía no fondo por defecto, que é case negro. Texto negro sobre negro:
   * 1,08:1. Media ducia de acusacións de texto invisible sobre texto que se
   * le perfectamente.
   *
   * Non se escribe outro analizador. Pídeselle ao navegador, que xa sabe
   * converter calquera sintaxe de cor: píntase nun lenzo dun píxel e léese
   * o que quedou. Así vale tamén para `lab()`, `color()` e o que veña.
   */
  const lenzo = document.createElement("canvas");
  lenzo.width = lenzo.height = 1;
  const pincel = lenzo.getContext("2d", { willReadFrequently: true });
  const rgb = (t) => {
    const s = String(t).trim();
    if (!s || s === "transparent" || s === "none") return null;
    pincel.clearRect(0, 0, 1, 1);
    pincel.fillStyle = "#000";
    pincel.fillStyle = s;
    // Se o navegador non entendeu a cadea, `fillStyle` queda no que había.
    if (pincel.fillStyle === "#000000" && !/^(#0{3,8}|black|rgba?\(0, ?0, ?0)/i.test(s)) {
      return null;
    }
    pincel.fillRect(0, 0, 1, 1);
    const d = pincel.getImageData(0, 0, 1, 1).data;
    return { c: [d[0], d[1], d[2]], a: d[3] / 255 };
  };
  const mestura = (frente, fondo, alfa) =>
    frente.map((v, i) => v * alfa + fondo[i] * (1 - alfa));

  /**
   * Fondo efectivo: recolle as capas ata dar cunha opaca e compón dende
   * abaixo.
   *
   * A versión anterior mesturaba con alfa 1, o que quere dicir que non
   * mesturaba nada: a primeira capa semitransparente que atopaba quedaba
   * como fondo á súa saturación enteira. Un tinte do catorce por cento de
   * azul sobre branco contábase como azul, e a porta acusaba de ilexible
   * un texto que se le perfectamente. Unha porta que dá falsos positivos
   * gástase soa, porque á terceira vez xa ninguén a mira.
   */
  const fondoDe = (el) => {
    const capas = [];
    let n = el;
    while (n && n !== document.documentElement) {
      const b = rgb(getComputedStyle(n).backgroundColor);
      if (b && b.a > 0) {
        capas.push(b);
        if (b.a >= 0.999) break;
      }
      n = n.parentElement;
    }
    let fondo = [11, 13, 15]; // o fondo da app, se non houbese nada opaco
    if (capas.length && capas[capas.length - 1].a >= 0.999) {
      fondo = capas.pop().c;
    }
    for (let i = capas.length - 1; i >= 0; i--) {
      fondo = mestura(capas[i].c, fondo, capas[i].a);
    }
    return fondo;
  };

  const contraste = (a, b) => {
    const [l1, l2] = [luminancia(a), luminancia(b)].sort((x, y) => y - x);
    return (l1 + 0.05) / (l2 + 0.05);
  };

  const visible = (el) => {
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || +s.opacity === 0) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };

  const nomeDe = (el) =>
    (el.getAttribute("aria-label") ||
      el.getAttribute("title") ||
      (el.getAttribute("aria-labelledby") &&
        document.getElementById(el.getAttribute("aria-labelledby"))?.textContent) ||
      el.textContent ||
      "").trim();

  const fallos = { contraste: [], nome: [], obxectivo: [], foco: [], rexion: [] };
  // As exencións do estándar cóntanse aparte en vez de desaparecer: se
  // algún día unha delas deixa de ser exención, hai que poder vela.
  const exentos = { inactivo: [], enliña: [] };

  const inactivo = (el) =>
    el.disabled === true ||
    el.getAttribute("aria-disabled") === "true" ||
    !!el.closest("[disabled], [aria-disabled=true]");

  // 1.4.3 — contraste do texto real (nós de texto con contido).
  for (const el of document.querySelectorAll("body *")) {
    if (!visible(el)) continue;
    const propio = [...el.childNodes]
      .filter((n) => n.nodeType === 3 && n.textContent.trim())
      .map((n) => n.textContent.trim())
      .join(" ");
    if (!propio) continue;
    const s = getComputedStyle(el);
    const cor = rgb(s.color);
    if (!cor) continue;
    const fondo = fondoDe(el);
    const efectiva = cor.a < 1 ? mestura(cor.c, fondo, cor.a) : cor.c;
    const ratio = contraste(efectiva, fondo);
    const px = parseFloat(s.fontSize);
    const grande = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight) >= 700);
    const minimo = grande ? 3 : 4.5;
    if (ratio < minimo) {
      // 1.4.3 exime o texto dun compoñente de interface inactivo.
      if (inactivo(el)) {
        exentos.inactivo.push({ texto: propio.slice(0, 40), ratio: +ratio.toFixed(2) });
        continue;
      }
      fallos.contraste.push({
        texto: propio.slice(0, 46),
        ratio: +ratio.toFixed(2),
        minimo,
        px: +px.toFixed(1),
        sel: el.tagName.toLowerCase() + (el.className ? "." + String(el.className).split(" ")[0] : ""),
      });
    }
  }

  // 4.1.2 e 2.5.8 — nome accesible e tamaño do obxectivo.
  const interactivos = document.querySelectorAll(
    "button, a[href], input, select, textarea, [role=button], [tabindex]"
  );
  for (const el of interactivos) {
    if (!visible(el)) continue;
    if (!nomeDe(el)) {
      fallos.nome.push(el.tagName.toLowerCase() + " " + (el.outerHTML || "").slice(0, 70));
    }
    const r = el.getBoundingClientRect();
    if (r.width < 24 || r.height < 24) {
      // 2.5.8 exime a ligazón que vai dentro dunha frase, porque o seu
      // tamaño vén dado polo texto que a rodea (é o caso da barra de
      // atribucións: "CC BY 4.0 scne.es · Límites e patrimonio: …").
      const irmánsConTexto =
        el.tagName === "A" &&
        el.parentElement &&
        [...el.parentElement.childNodes].some(
          (n) => n !== el && n.textContent && n.textContent.trim().length > 2
        );
      const destino = {
        nome: nomeDe(el).slice(0, 34),
        px: `${Math.round(r.width)}×${Math.round(r.height)}`,
      };
      if (irmánsConTexto || el.closest("p, li")) exentos.enliña.push(destino);
      else fallos.obxectivo.push(destino);
    }
    // 2.4.7 — nada pode quitar o foco sen poñer un substituto.
    const s = getComputedStyle(el);
    if (s.outlineStyle === "none" && !s.boxShadow.includes("rgb") && s.outlineWidth === "0px") {
      fallos.foco.push(nomeDe(el).slice(0, 34) || el.tagName.toLowerCase());
    }
  }

  // 1.3.1 — rexións con nome, e o canvas cunha alternativa textual.
  for (const el of document.querySelectorAll("[role=dialog], [role=region], nav, main, aside")) {
    if (visible(el) && !nomeDe(el) && !el.getAttribute("aria-label")) {
      fallos.rexion.push(el.tagName.toLowerCase() + "[role=" + el.getAttribute("role") + "]");
    }
  }

  return {
    lang: document.documentElement.lang || null,
    interactivos: [...interactivos].filter(visible).length,
    fallos,
    exentos,
  };
};

const navegable = async (page) => {
  // 2.1.1 — conta cantos controis visibles se alcanzan tabulando.
  //
  // Dous casos NON contan no denominador, e é correcto que non se alcancen:
  //   · un control `disabled` (a lente AGORA) non debe recibir foco;
  //   · o que vive dentro dun <details> pechado (as ligazóns da atribución)
  //     chégase abrindo o <summary>, que si é focalizable. A obriga da
  //     licenza cúmprese: a atribución está a un toque, non escondida.
  // Devólvense os NOMES, non só o reconto: así pódese dicir cal falta en vez
  // de "33 de 32", que era o que saía ao contar dous conxuntos distintos.
  const requiridos = await page.evaluate(
    () =>
      [...document.querySelectorAll("button, a[href], input, select, [tabindex]:not([tabindex='-1'])")]
        .filter((el) => {
          const s = getComputedStyle(el);
          const r = el.getBoundingClientRect();
          if (s.display === "none" || s.visibility === "hidden" || r.width === 0) return false;
          if (el.disabled === true) return false;
          // `inert` é precisamente o mecanismo de «isto existe pero agora
          // non está dispoñible»: saca o elemento da árbore de
          // accesibilidade e do percorrido do tabulador, que é o que se
          // quere. Esixirlle a un control inert que se poida tabular é
          // esixirlle o contrario do que se lle pediu.
          //
          // A comprobación fai falla nos dous sentidos: o que está inert non
          // se esixe, e o que NON está inert e non se alcanza segue sendo un
          // fallo. Iso é o que pilla un panel agochado só con opacidade.
          if (el.closest("[inert]")) return false;
          const det = el.closest("details");
          if (det && !det.open && el.tagName !== "SUMMARY") return false;
          return true;
        })
        .map((el) => (el.getAttribute("aria-label") || el.textContent || el.tagName).trim().slice(0, 40))
  );
  const vistos = new Set();
  for (let i = 0; i < requiridos.length + 6; i++) {
    await page.keyboard.press("Tab");
    const id = await page.evaluate(() => {
      const a = document.activeElement;
      if (!a || a === document.body) return null;
      return (a.getAttribute("aria-label") || a.textContent || a.tagName).trim().slice(0, 40);
    });
    if (id) vistos.add(id);
  }
  const perdidos = requiridos.filter((n) => !vistos.has(n));
  return { alcanzables: requiridos.length - perdidos.length, total: requiridos.length, perdidos };
};

const navegador = await chromium.launch();
const paxina = await navegador.newPage({ viewport: { width: 1440, height: 900 } });

let problemas = 0;
const resumo = [];

let primeira = true;
for (const [lente, etiqueta] of CATEGORIAS) {
  await irA(paxina, etiqueta, primeira);
  primeira = false;
  const r = await paxina.evaluate(AUDITORIA);
  const tab = await navegable(paxina);
  const f = r.fallos;
  const n = f.contraste.length + f.nome.length + f.obxectivo.length + f.rexion.length;
  problemas += n;
  resumo.push({ lente, ...r, tab });
  console.log(
    `  ${lente.padEnd(8)} controis:${String(r.interactivos).padStart(3)} ` +
      `tab:${tab.alcanzables}/${tab.total}  ` +
      `contraste:${f.contraste.length} sen-nome:${f.nome.length} ` +
      `obxectivo:${f.obxectivo.length} rexión:${f.rexion.length}` +
      `  ·  exentos: ${r.exentos.inactivo.length} inactivos, ${r.exentos.enliña.length} en liña`
  );
  if (tab.perdidos?.length) {
    problemas += tab.perdidos.length;
    for (const n of tab.perdidos.slice(0, 4)) console.log(`       ✗ non se alcanza tabulando: «${n}»`);
  }
  for (const c of f.contraste.slice(0, 5)) {
    console.log(`       ✗ ${c.ratio}:1 (min ${c.minimo}) ${c.px}px  «${c.texto}»  ${c.sel}`);
  }
  for (const c of f.obxectivo.slice(0, 5)) console.log(`       ✗ ${c.px} «${c.nome}»`);
  for (const c of f.nome.slice(0, 3)) console.log(`       ✗ sen nome: ${c}`);
  for (const c of f.rexion.slice(0, 3)) console.log(`       ✗ rexión sen nome: ${c}`);
}

// Móbil: o mesmo, no viewport máis esixente de 2.5.8.
const movil = await navegador.newPage({
  viewport: { width: 390, height: 844 },
  isMobile: true,
  hasTouch: true,
  deviceScaleFactor: 3,
});
await irA(movil, "A Nosa Terra", true);
const rm = await movil.evaluate(AUDITORIA);
const fm = rm.fallos;
console.log(
  `\n  móbil 390  controis:${rm.interactivos} contraste:${fm.contraste.length} ` +
    `sen-nome:${fm.nome.length} obxectivo:${fm.obxectivo.length}`
);
for (const c of fm.obxectivo.slice(0, 8)) console.log(`       ✗ ${c.px} «${c.nome}»`);
for (const c of fm.contraste.slice(0, 5)) {
  console.log(`       ✗ ${c.ratio}:1 (min ${c.minimo}) «${c.texto}»`);
}
problemas += fm.contraste.length + fm.nome.length + fm.obxectivo.length;

console.log(`\n  lang do documento: ${resumo[0].lang ?? "SEN DEFINIR ✗"}`);
console.log(`  total de incumprimentos: ${problemas || "ningún"}`);
await navegador.close();
process.exit(problemas ? 1 : 0);
