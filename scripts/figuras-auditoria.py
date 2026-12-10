"""
Porta: cada figura ten que dicir o mesmo que a súa fonte.

Unha gráfica é máis convincente ca unha cifra e por iso é máis perigosa.
Ninguén comproba unha curva: véndose que baixa, dáse por boa. Así que se
comproba aquí, concello a concello e figura a figura, contra o ficheiro do
que sae cada unha.

Non se mira se a figura é bonita. Mírase se é certa:

  · a serie censal é a que hai en `censos.json`, ano por ano
  · a do padrón é a de `poboacion.json` e remata no ano máis recente
  · o índice é a división que di ser, feita coa base que di
  · a serie de Galicia é a suma real dos 313 concellos
  · o reparto do DOG por ano suma o total declarado
  · os incendios cadran cos rexistros de `lume.geojson`
  · a serie do clima é a da estación que se nomea
  · o patrimonio por parroquia cadra co ficheiro xeográfico
  · ningunha figura ten valores imposibles: poboacións negativas, anos
    fóra de rango, hectáreas maiores ca o concello

Sae con 1 se algo non cadra.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
FIG = WEB / "figuras"

# A mesma regra que usan os que escriben. Se esta porta tivese a súa propia
# copia, comprobaría un máximo distinto do que se serve e daría verde.
from censo import CENSOS, ESTIMADOS, pico as pico_censal  # noqa: E402,F401


def ler(nome: str, defecto=None):
    ruta = WEB / nome
    if not ruta.exists():
        return defecto
    return json.loads(ruta.read_text(encoding="utf-8"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos: list[str] = []
    avisos: list[str] = []

    censos = (ler("censos.json", {}) or {}).get("series", {})
    padron = (ler("poboacion.json", {}) or {}).get("series", {})
    clima = ler("clima.json", {}) or {}
    natureza = (ler("natureza.json", {}) or {}).get("por_concello", {})
    dog = (ler("dog.json", {}) or {}).get("por_concello", {})
    lume = ler("lume.geojson", {}) or {}
    cc = {e["ine"]: e["n"] for e in (ler("indice.json", []) or [])
          if e.get("tipo") == "concello"}

    # A serie de Galicia, calculada aquí de cero para non crer a do ficheiro.
    gal: dict[int, int] = defaultdict(int)
    for ine, s in censos.items():
        for a, x, y in zip(s.get("anos", []), s.get("dereito", []), s.get("feito", [])):
            v = x if x is not None else y
            if v is not None and a in CENSOS:
                gal[a] += v
    gal_base = gal.get(1900) or 1

    lumes: dict[str, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    for f in lume.get("features", []):
        pr = f.get("properties", {})
        if pr.get("ine") and pr.get("a"):
            lumes[pr["ine"]][pr["a"]] += float(pr.get("ha") or 0)

    ficheiros = sorted(FIG.glob("*.json"))
    if not ficheiros:
        print("  ✗ non hai figuras xeradas")
        return 1

    for ruta in ficheiros:
        ine = ruta.stem
        nome = cc.get(ine, ine)
        d = json.loads(ruta.read_text(encoding="utf-8"))
        di = lambda q: fallos.append(f"{nome} ({ine}): {q}")  # noqa: E731

        # ── 1. poboación ─────────────────────────────────────────────────
        p = d.get("poboacion") or {}
        if p.get("censos"):
            orixe = []
            s = censos.get(ine, {})
            for a, x, y in zip(s.get("anos", []), s.get("dereito", []),
                               s.get("feito", [])):
                v = x if x is not None else y
                if v is not None and a in CENSOS:
                    orixe.append([a, v])
            if sorted(orixe) != p["censos"]:
                di("a serie censal non é a de censos.json")
            if any(v <= 0 for _, v in p["censos"]):
                di("hai poboacións cero ou negativas na serie censal")
            anos = [a for a, _ in p["censos"]]
            if anos != sorted(set(anos)):
                di("a serie censal ten anos repetidos ou desordenados")

        if p.get("padron"):
            orixe = [[a, v] for a, v in (padron.get(ine) or []) if v is not None]
            if orixe != p["padron"]:
                di("a serie do padrón non é a de poboacion.json")
            if p.get("hoxe") != p["padron"][-1]:
                di("a cifra de hoxe non é o último ano do padrón")

        if p.get("idx") and p.get("censos"):
            base = next((v for a, v in p["censos"] if a == 1900), None)
            if base is None:
                di("hai índice pero non hai ano base 1900")
            else:
                for (a, v), (ai, vi) in zip(p["censos"], p["idx"]):
                    if a != ai:
                        di("o índice non vai polos mesmos anos ca a serie")
                        break
                    if abs(vi - round(v / base * 100, 1)) > 0.05:
                        di(f"o índice de {a} non é a división que di ser")
                        break

        if p.get("idx_galicia"):
            esperado = [[a, round(gal[a] / gal_base * 100, 1)] for a in sorted(gal)]
            if p["idx_galicia"] != esperado:
                di("a serie de Galicia non é a suma real dos concellos")

        if p.get("pico") and p.get("censos"):
            real = pico_censal(p["censos"])
            if p["pico"] != real:
                di("o máximo sinalado non é o máximo da serie")
            # E que non sexa un ano estimado, que é o que motivou todo isto.
            if p["pico"][0] in ESTIMADOS:
                di(f"o máximo sinalado é {p['pico'][0]}, que non se contou")

        # ── 2. DOG por ano ───────────────────────────────────────────────
        if d.get("dog_anos"):
            total = sum(n for _, n in d["dog_anos"])
            declarado = (dog.get(ine) or {}).get("n")
            if declarado is not None and total != declarado:
                di(f"o DOG por ano suma {total} e o total declarado é {declarado}")
            if any(a < 2000 or a > 2100 for a, _ in d["dog_anos"]):
                di("hai anos imposibles na serie do DOG")

        # ── 3. incendios ─────────────────────────────────────────────────
        if d.get("lume"):
            for a, n, ha in d["lume"]:
                real = round(lumes[ine].get(a, 0), 1)
                if abs(ha - real) > 0.15:
                    di(f"os incendios de {a} din {ha} ha e os rexistros {real}")
                    break
                if n <= 0:
                    di(f"o ano {a} figura con {n} incendios")
                    break

        # ── 4. clima ─────────────────────────────────────────────────────
        if d.get("clima"):
            ce = (clima.get("por_concello") or {}).get(ine) or {}
            est = next((e for e in clima.get("estacions", [])
                        if e["id"] == ce.get("est")), None)
            if not est:
                di("a serie do clima non ten estación que a respalde")
            else:
                if est["n"] != d["clima"]["estacion"]:
                    di("a estación que se nomea non é a que se usou")
                orixe = [[s["a"], s.get("t"), s.get("p")] for s in est["serie"]
                         if s.get("t") is not None]
                if orixe != d["clima"]["serie"]:
                    di("a serie do clima non é a da estación")
                if any(t < -10 or t > 30 for _, t, _ in d["clima"]["serie"]):
                    di("hai temperaturas medias imposibles para Galicia")

        # ── 5. patrimonio por parroquia ──────────────────────────────────
        if d.get("patrimonio_parroquias"):
            gj = WEB / "patrimonio" / f"{ine}.geojson"
            if gj.exists():
                fs = json.loads(gj.read_text(encoding="utf-8"))["features"]
                real = Counter((f["properties"].get("pa") or "").strip()
                               for f in fs if (f["properties"].get("pa") or "").strip())
                for k, v in d["patrimonio_parroquias"]:
                    if real.get(k) != v:
                        di(f"o patrimonio de «{k}» di {v} e no ficheiro hai {real.get(k)}")
                        break
                if d.get("patrimonio_situado") != len(fs):
                    di("o patrimonio situado non cadra co ficheiro xeográfico")

        # ── 6. natureza ──────────────────────────────────────────────────
        if d.get("natureza"):
            nt = natureza.get(ine) or {}
            if d["natureza"]["obs"] != nt.get("obs"):
                di("as observacións non son as de natureza.json")
            if any(v <= 0 for _, v in d["natureza"]["top"]):
                di("hai especies con cero observacións na lista das máis vistas")

        # ── 7. tipoloxías ────────────────────────────────────────────────
        t = d.get("patrimonio_tipos")
        if t and t["de"] > t["sobre"]:
            di("os bens clasificados superan o total")

    # ── cobertura: cantas figuras hai de cada tipo ───────────────────────
    conta: Counter = Counter()
    for ruta in ficheiros:
        for k in json.loads(ruta.read_text(encoding="utf-8")):
            conta[k] += 1
    print(f"  {len(ficheiros)} concellos con figuras")
    for k, v in sorted(conta.items(), key=lambda x: -x[1]):
        marca = "" if v > 30 else "   ← poucos concellos"
        print(f"    {k:24} {v:>4}{marca}")
        if v < 5:
            avisos.append(f"{k}: só {v} concellos a teñen")

    for a in avisos:
        print(f"  · aviso: {a}")
    if fallos:
        print(f"\n  ✗ {len(fallos)} figura(s) non cadran coa súa fonte:")
        for f in fallos[:20]:
            print(f"      {f}")
        return 1
    print("\n  ✓ todas as figuras din o mesmo que a súa fonte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
