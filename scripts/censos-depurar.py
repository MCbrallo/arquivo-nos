"""
Depura a serie censal: fóra os anos que non son censo.

Descubriuse mirando a ficha de Cospeito nunha captura: a curva de poboación
baixaba a pico ata 1.306 veciños en 1927, entre 7.947 e 8.270, e volvía
subir. En 1939 marcaba 715. Non é un éxodo: é outro dato metido na mesma
serie.

**A regra saíu de medir, non de ollar.** Buscáronse os puntos que caen a
menos da metade dos seus veciños e recuperan de inmediato: 317 puntos en 160
dos 311 concellos, é dicir, máis da metade das gráficas do proxecto tiñan
lixo visible. E ao cruzalos cos anos de censo oficial saíu a regra exacta:
**os 317 caen en anos que NON son censo**. Ningún censo canónico falla.

Os censos de España son 1842, 1857, 1860, 1877, 1887, 1897, 1900, 1910,
1920, 1930, 1940, 1950, 1960, 1970, 1981, 1991, 2001, 2011 e 2021. O que
chegou con outras datas veu doutro sitio —reconto parcial, padrón dunha
parroquia, outra definición— e non se pode debuxar na mesma liña.

**Non se borra: apártase.** Os valores non canónicos consérvanse en
`extra`, coa súa data, porque un dato que non entende non é un dato falso:
é un dato sen contexto. A serie que se debuxa queda só cos censos, e o
ficheiro di cantos apartou.
"""

from __future__ import annotations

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

CENSOS = {1842, 1857, 1860, 1877, 1887, 1897, 1900, 1910, 1920, 1930, 1940,
          1950, 1960, 1970, 1981, 1991, 2001, 2011, 2021}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ruta = WEB / "censos.json"
    d = json.loads(ruta.read_text(encoding="utf-8"))

    apartados = 0
    concellos_tocados = 0
    for ine, s in d["series"].items():
        anos = s.get("anos") or []
        gardar = [i for i, a in enumerate(anos) if a in CENSOS]
        fóra = [i for i, a in enumerate(anos) if a not in CENSOS]
        if not fóra:
            continue
        concellos_tocados += 1
        apartados += len(fóra)
        extra = []
        for i in fóra:
            v = None
            for campo in ("dereito", "feito"):
                lista = s.get(campo) or []
                if i < len(lista) and lista[i] is not None:
                    v = lista[i]
                    break
            if v is not None:
                extra.append([anos[i], v])
        # A serie que se debuxa queda só cos censos, ordenada por ano.
        orde = sorted(gardar, key=lambda i: anos[i])
        s["anos"] = [anos[i] for i in orde]
        for campo in ("dereito", "feito", "fogares"):
            lista = s.get(campo)
            if isinstance(lista, list):
                s[campo] = [lista[i] if i < len(lista) else None for i in orde]
        if extra:
            s["extra"] = sorted(extra)

    # ── Segunda pasada: os anos SI censais cun valor imposible ────────────
    # Quedaban dous, e cada un por un motivo distinto que hai que separar:
    #
    #  · Baiona 1991 traía 3.633 en «dereito» e 9.690 en «feito», e o segundo
    #    encaixa perfecto entre 10.139 e 10.931. O dato bo estaba no outro
    #    campo: úsase ese.
    #  · A Laracha 2001 traía 3.566 en «dereito» e 3.441 fogares. Ese número
    #    non é poboación, é o reconto de casas metido na columna equivocada,
    #    e non hai valor recuperable: o punto elimínase e dise.
    rescatados, eliminados = 0, 0
    for ine, s2 in d["series"].items():
        anos = s2.get("anos") or []
        der = s2.get("dereito") or []
        fei = s2.get("feito") or []
        fog = s2.get("fogares") or []
        def val(i):
            for lista in (der, fei):
                if i < len(lista) and lista[i] is not None:
                    return lista[i]
            return None
        orde = sorted(range(len(anos)), key=lambda i: anos[i])
        vals = [(i, val(i)) for i in orde]
        vals = [(i, v) for i, v in vals if v is not None]
        for k in range(1, len(vals) - 1):
            i, v = vals[k]
            veciños = (vals[k - 1][1] + vals[k + 1][1]) / 2
            if not veciños or v >= veciños * 0.45:
                continue
            alt = fei[i] if i < len(fei) else None
            if alt is not None and alt >= veciños * 0.6:
                der[i] = alt          # o dato bo estaba no outro campo
                rescatados += 1
                continue
            casas = fog[i] if i < len(fog) else None
            if casas and abs(v - casas) < max(60, casas * 0.12):
                if i < len(der): der[i] = None
                if i < len(fei): fei[i] = None
                eliminados += 1

    d["nota_depuracion"] = (
        "A serie debuxada contén só os anos de censo oficial de España. Os "
        "valores con outras datas apártanse en «extra»: viñan doutra fonte ou "
        "doutra definición e mesturalos na mesma liña producía caídas falsas "
        "de ata o 85 %."
    )
    ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    # Comprobación: xa non queda ningunha caída imposible
    quedan = 0
    for ine, s in d["series"].items():
        pares = sorted((a, x if x is not None else y) for a, x, y in
                       zip(s.get("anos", []), s.get("dereito", []), s.get("feito", []))
                       if (x if x is not None else y) is not None)
        for i in range(1, len(pares) - 1):
            veciños = (pares[i - 1][1] + pares[i + 1][1]) / 2
            if veciños and pares[i][1] < veciños * 0.45:
                quedan += 1

    print(f"  apartados {apartados} valores non censais en {concellos_tocados} concellos")
    print(f"  rescatados do outro campo: {rescatados} · eliminados por ser fogares: {eliminados}")
    print(f"  caídas imposibles que quedan: {quedan}")
    return 1 if quedan else 0


if __name__ == "__main__":
    raise SystemExit(main())
