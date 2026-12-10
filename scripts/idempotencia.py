"""
Comproba que os derivados se poden recalcular dúas veces sen estragarse.

Isto naceu de perder o mesmo dato dúas veces. `partir_gazeta()` movía os
recontos das formas históricas do nome ao ficheiro de detalle; na segunda
execución xa non estaban no ficheiro común, así que os recalculaba como cero
e a Gazeta baixaba de 108.856 mencións a 46.535. **Ninguén tocara un dato.**
Só se volvera executar unha orde que se supón que se pode volver executar.

Un derivado que non é idempotente é unha trampa: funciona, e degrádase cada
vez que se usa. E degrádase en silencio, porque o ficheiro segue tendo boa
pinta.

A proba é a máis simple posible: executar dúas veces e comparar os bytes.

    python scripts/idempotencia.py      # sae con 1 se algo cambia

Non entran aquí os conectores que baixan da rede: unha segunda execución
tráelles datos novos e é NORMAL que cambien. Compróbanse os derivados, que
son función pura do que xa hai en disco.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()


def hash_de(nomes: list[str]) -> dict[str, str]:
    saida = {}
    for n in nomes:
        p = WEB / n
        if p.is_dir():
            h = hashlib.sha256()
            for f in sorted(p.glob("*")):
                h.update(f.read_bytes())
            saida[n] = h.hexdigest()
        elif p.exists():
            saida[n] = hashlib.sha256(p.read_bytes()).hexdigest()
    return saida


def cargar(nome: str):
    """Carga un guión de scripts/ como módulo.

    O nome do ficheiro leva guión (`memoria-densidade.py`), que non vale como
    identificador de Python: por iso se importa por ruta e non por nome.
    """
    ruta = RAIZ / "scripts" / f"{nome}.py"
    spec = importlib.util.spec_from_file_location(nome.replace("-", "_"), ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# Cada derivado, coa orde que o xera e os ficheiros que toca.
DERIVADOS = [
    ("partición da Gazeta", lambda: cargar("adelgazar").partir_gazeta(),
     ["gazeta.json", "gazeta"]),
    ("densidade documental", lambda: cargar("memoria-densidade").main(),
     ["memoria-densidade.json"]),
    ("índice de cobertura", lambda: cargar("cobertura").main(),
     ["cobertura.json"]),
    ("cifras da portada", lambda: cargar("cifras").main(),
     ["cifras.json"]),
    # Os oito que faltaban. A cadea ten doce pasos que escriben e esta porta
    # miraba catro: os outros oito podían degradarse ao recalcularse e
    # ninguén se ía enterar ata que alguén contase a man.
    #
    # Non entran `normalizar` nin `asignar-por-xeometria`, e non é un
    # descoido: os dous reescriben o dato **no sitio**, así que executalos
    # dúas veces é precisamente o que fai a cadea normal e o que teñen que
    # aguantar. O que se comproba deles é outra cousa, que é que a segunda
    # pasada non atope nada que arranxar.
    ("dossier de parroquias", lambda: cargar("parroquias-dossier").main(),
     ["parroquias-dossier"]),
    ("detalle por concello", lambda: cargar("detalle-concello").main(),
     ["detalle"]),
    ("figuras por concello", lambda: cargar("figuras-concello").main(),
     ["figuras"]),
    ("datos do atlas", lambda: cargar("atlas-datos").main(),
     ["atlas/concellos.json", "atlas/censos.json", "atlas/conta.json",
      "atlas/demografia.json", "atlas/busca.json"]),
    ("folla de fontes", lambda: cargar("atribucions").main(),
     ["atlas/fontes.json"]),
    ("resumos das colleitas", lambda: cargar("resumos-colleitas").main(),
     ["dog-resumo.json"]),
    ("gastronomía", lambda: cargar("gastronomia").main(),
     ["gastronomia.json"]),
    ("aldeas asolagadas", lambda: cargar("encoros-aldeas").main(),
     ["encoros-aldeas.json"]),
]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos = 0

    for etiqueta, orde, ficheiros in DERIVADOS:
        try:
            # A primeira execución deixa o estado nun punto coñecido.
            silenciar(orde)
            antes = hash_de(ficheiros)
            silenciar(orde)
            despois = hash_de(ficheiros)
        except Exception as e:              # noqa: BLE001
            print(f"  ✗ {etiqueta:26} non se puido executar: {type(e).__name__}: {e}")
            fallos += 1
            continue

        cambiados = [k for k in antes if antes.get(k) != despois.get(k)]
        if cambiados:
            fallos += 1
            print(f"  ✗ {etiqueta:26} CAMBIA ao repetirse: {', '.join(cambiados)}")
            diagnostico(cambiados)
        else:
            print(f"  ✓ {etiqueta:26} estable ({len(ficheiros)} saída(s))")

    print(f"\n  {'todos os derivados son idempotentes' if not fallos else f'{fallos} derivado(s) que se degradan ao repetirse'}")
    return 1 if fallos else 0


class _Sumidoiro(io.StringIO):
    """Un StringIO que aguanta o que os guións lle piden a stdout.

    Todos empezan con `sys.stdout.reconfigure(encoding="utf-8")`, que un
    StringIO pelado non ten. Sen isto, os tres derivados fallaban aquí e a
    proba dicía que "se degradan ao repetirse" cando o que pasaba é que non
    chegaran a executarse. Un falso positivo é tan malo coma un falso negativo.
    """

    def reconfigure(self, **kwargs):  # noqa: D102
        return None


def silenciar(orde):
    """Executa a orde sen encher a pantalla coa súa saída."""
    with contextlib.redirect_stdout(_Sumidoiro()):
        orde()


def diagnostico(ficheiros: list[str]) -> None:
    """Se algo cambiou, dise QUE cambiou: un hash distinto non axuda a nada."""
    for n in ficheiros:
        p = WEB / n
        if p.is_file() and p.suffix == ".json":
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if isinstance(doc, dict) and "por_concello" in doc:
                v = doc["por_concello"]
                print(f"      {n}: {len(v)} entradas en por_concello")


if __name__ == "__main__":
    raise SystemExit(main())
