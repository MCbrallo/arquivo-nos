"""
Os que marcharon, e a onde foron. Do IGE, por concello.

## O oco que isto tapa

Este atlas debuxa a curva de poboación de 313 concellos, e esa curva **é** a
emigración. Dise que un concello perdeu o oitenta e cinco por cento da súa
xente e non se di a onde foi. É o oco máis grande que temos.

## As tres táboas, e cal serve para que

O IGE publica, na operación **Indicadores migratorios** (0201008), vinte
táboas. Tres chegan ao concello e din o que fai falla:

| Táboa | Que dá | Clase |
|---|---|---|
| **9808** | saldo migratorio por ano, dividido en **interior** e **exterior** | absoluto |
| **9812** | taxas brutas de emigración e inmigración | por mil |
| **9825** | onde viven os galegos do estranxeiro deste concello | reparto |

**Unha advertencia que custou unha comprobación.** As táboas 9815, 9816 e
9825 chámanse «Distribución …» e devolven **porcentaxes, non persoas**: a
fila «Total» vale sempre 100,00. A 9816, que polo título parecía dar cantos
galegos do estranxeiro naceron en cada concello, o que dá é que parte deles
naceu en Galicia, noutra comunidade ou fóra. Non é un reconto. A que conta
xente de verdade é a **9808**.

## O que se pode dicir e o que non

**Saldo exterior** é entradas menos saídas co estranxeiro nun ano. Un saldo
de menos vinte non son vinte emigrantes: son vinte máis dos que volveron.
Dise así.

**E o reparto por país é dos vivos e inscritos hoxe**, non da emigración
histórica. Un concello que baleirou cara a Cuba en 1920 e cuxos emigrantes
morreron xa non ten a Cuba na lista. Iso tamén se di, ou o mapa entenderíase
ao revés.

## Licenza

O IGE é a mesma fonte da serie de poboación (táboa 1558), cos seus termos xa
verificados. O aviso literal de non certificación viaxa no dato para que a
interface non poida esquecelo.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ige-api-datos"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
LOTE = 40          # concellos por petición: estas táboas pesan máis ca a 1558

AVISO_IGE = (
    "Este produto emprega a API de datos do Instituto Galego de Estatística "
    "(IGE), pero non está certificado ou aprobado polo IGE"
)

SALDO = 9808       # saldo migratorio, absoluto, por concello e ano
TAXAS = 9812       # taxas brutas de emigración e inmigración
DESTINO = 9825     # onde viven os do estranxeiro, en reparto


def _codigos(raiz: Path) -> list[str]:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*")
                   if p.is_dir() and not p.name.endswith("-puntos"))
    if not lotes:
        raise FileNotFoundError("Executa antes: arquivo-nos lugares ingerir")
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    return sorted(f"{int(f['properties']['CODCONC']):05d}" for f in fc["features"])


def _pedir(c: httpx.Client, taboa: int, codigos: list[str], gardar: Path) -> dict:
    sel = "9912:" + ":".join(codigos)
    url = f"https://www.ige.gal/igebdt/igeapi/json/datos/{taboa}/{sel}"
    r = c.get(url)
    r.raise_for_status()
    # A resposta vén en ISO-8859-1 aínda que non o declare ben.
    texto = r.content.decode("iso-8859-1")
    gardar.write_text(texto, encoding="utf-8")
    return json.loads(texto)


def _numero(x: str) -> float | None:
    try:
        return float((x or "").strip())
    except ValueError:
        return None


def ingerir_emigracion(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    codigos = _codigos(raiz)
    instante = dt.datetime.now(dt.timezone.utc)
    destino = (raiz / "data" / "bronze" / "ige-emigracion"
               / instante.strftime("%Y-%m-%dT%H%M%SZ"))
    destino.mkdir(parents=True, exist_ok=True)

    saldos: dict[str, dict[int, dict[str, float]]] = {}
    taxas: dict[str, dict[str, float]] = {}
    onde: dict[str, list[list]] = {}
    anos: set[int] = set()

    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        for i in range(0, len(codigos), LOTE):
            lote = codigos[i:i + LOTE]
            n = i // LOTE

            # ── 1. o saldo, que é o que conta persoas ────────────────────
            d = _pedir(c, SALDO, lote, destino / f"saldo-{n:02d}.json")
            v = d["variables"]
            iA, iS, iI, iQ, iE, iD = (v.index("CodTempo"), v.index("Sexo"),
                                      v.index("Grupo de idade"),
                                      v.index("Saldo migratorio"),
                                      v.index("CodEspazo"), v.index("DatoN"))
            for f in d["datos"]:
                if f[iS] != "Total" or f[iI] != "Total":
                    continue
                val = _numero(f[iD])
                if val is None:
                    continue
                ano = int(f[iA])
                anos.add(ano)
                # «Saldo migratorio exterior» → exterior; «total» → total.
                cal = ("exterior" if "exterior" in f[iQ]
                       else "interior" if "interior" in f[iQ] else "total")
                saldos.setdefault(f[iE], {}).setdefault(ano, {})[cal] = val

            # ── 2. as taxas do último ano ────────────────────────────────
            d = _pedir(c, TAXAS, lote, destino / f"taxas-{n:02d}.json")
            v = d["variables"]
            iA, iS, iQ, iE, iD = (v.index("CodTempo"), v.index("Sexo"),
                                  v.index("Indicador"), v.index("CodEspazo"),
                                  v.index("DatoN"))
            ultimo = max(int(f[iA]) for f in d["datos"])
            for f in d["datos"]:
                if f[iS] != "Total" or int(f[iA]) != ultimo:
                    continue
                if f[iQ] != "Taxa bruta de emigración exterior":
                    continue
                val = _numero(f[iD])
                if val is not None:
                    taxas[f[iE]] = {"ano": ultimo, "emigracion_exterior": val}

            # ── 3. a onde foron, en reparto ──────────────────────────────
            d = _pedir(c, DESTINO, lote, destino / f"destino-{n:02d}.json")
            v = d["variables"]
            iA, iS, iI, iL, iE, iD = (v.index("CodTempo"), v.index("Sexo"),
                                      v.index("Grupo de idade"),
                                      v.index("Lugar de residencia"),
                                      v.index("CodEspazo"), v.index("DatoN"))
            ultimo = max(int(f[iA]) for f in d["datos"])
            # Os continentes non se mesturan cos países: «América 88,99» e
            # «Uruguai 27,13» son o mesmo reparto a dous niveis, e sumalos
            # daría douscentos por cento.
            CONTINENTES = {"América", "Europa", "África", "Asia", "Oceanía",
                           "Total"}
            for f in d["datos"]:
                if (f[iS] != "Total" or f[iI] != "Total"
                        or int(f[iA]) != ultimo or f[iL] in CONTINENTES):
                    continue
                val = _numero(f[iD])
                if val:
                    onde.setdefault(f[iE], []).append([f[iL], round(val, 2)])
            for k in onde:
                onde[k].sort(key=lambda x: -x[1])

    por_concello = {}
    for ine in codigos:
        s = saldos.get(ine) or {}
        if not s and ine not in onde:
            continue
        serie = sorted((a, v) for a, v in s.items())
        por_concello[ine] = {
            # A serie do saldo exterior, ano a ano. É a única cifra absoluta
            # que estas táboas dan por concello.
            "exterior": [[a, v.get("exterior")] for a, v in serie
                         if v.get("exterior") is not None],
            "interior": [[a, v.get("interior")] for a, v in serie
                         if v.get("interior") is not None],
            "taxa": taxas.get(ine),
            "destinos": (onde.get(ine) or [])[:8],
        }

    doc = {
        "actualizado": instante.date().isoformat(),
        "fonte": "IGE, Indicadores migratorios (operación 0201008), táboas "
                 "9808 (saldo migratorio), 9812 (taxas) e 9825 (lugar de "
                 "residencia dos galegos no estranxeiro)",
        "url": "https://www.ige.gal/web/mostrar_actividade_estatistica.jsp"
               "?codigo=0201008",
        "aviso": AVISO_IGE,
        "nota_saldo": "O saldo exterior é a diferenza entre quen chega do "
                      "estranxeiro e quen marcha nun ano. Un saldo de menos "
                      "vinte non son vinte emigrantes: son vinte máis dos "
                      "que volveron.",
        "nota_destinos": "O reparto por país é dos galegos vivos e inscritos "
                         "hoxe no rexistro de residentes no exterior, non da "
                         "emigración histórica. Un concello que marchou a "
                         "Cuba en 1920 e cuxos emigrantes morreron xa non ten "
                         "a Cuba nesta lista.",
        "anos": sorted(anos),
        "por_concello": por_concello,
    }
    saida = raiz / "data" / "silver" / "emigracion.json"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    return {
        "concellos": len(por_concello),
        "anos": (min(anos), max(anos)) if anos else None,
        "con_destinos": sum(1 for v in por_concello.values() if v["destinos"]),
        "bronce": str(destino),
    }
