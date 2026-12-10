"""
Que sabemos de cada lugar, e que NON sabemos porque aínda non se mirou.

Un mapa que non amosa nada nun concello está dicindo unha de dúas cousas
moi distintas, e ata hoxe non dicía cal:

  · «aquí non hai» — buscouse en toda Galicia e neste sitio non saíu nada.
  · «aquí non se mirou» — a fonte cóbrese por colleitas parciais e este
    concello aínda non entrou.

Confundilas é mentir por omisión. O fondo dixital cobre 207 dos 313
concellos: nos outros 106 a ficha quedaba en branco coma se non existise
nada publicado sobre eles, cando o que pasa é que a colleita OAI-PMH vai
pola metade.

Este guión escribe `cobertura.json`: por concello e por fonte, canto hai e
en que estado está. `sen_colleitar` é o valor que permite á interface dicir
a verdade en vez de calar.

    python scripts/cobertura.py
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

# Para cada fonte: como se le, e —o que importa— se a ausencia significa
# "non hai" ou "aínda non se mirou aquí".
#
#   completa=True   → percorreuse Galicia enteira; un cero é un cero real.
#   completa=False  → a fonte medra por colleitas; a ausencia non é un dato.
FONTES = {
    "patrimonio":  {"etiqueta": "Patrimonio catalogado", "completa": True},
    "bic":         {"etiqueta": "Bens de Interese Cultural", "completa": True},
    "ocultas":     {"etiqueta": "Galicia agochada", "completa": True},
    "senlleiras":  {"etiqueta": "Árbores senlleiras", "completa": True},
    "museos":      {"etiqueta": "Museos", "completa": True},
    "lonxas":      {"etiqueta": "Lonxas", "completa": True},
    "persoas":     {"etiqueta": "Persoas nacidas aquí", "completa": True},
    "gazeta":      {"etiqueta": "Mencións na Gazeta", "completa": True},
    "lume":        {"etiqueta": "Incendios (SIRFOG)", "completa": True},
    "lume_sat":    {"etiqueta": "Incendios (satélite)", "completa": True},
    "censo":       {"etiqueta": "Serie de poboación", "completa": True},
    "natureza":    {"etiqueta": "Observacións de natureza", "completa": True},
    "protexido":   {"etiqueta": "Espazos protexidos", "completa": True},
    "oral":        {"etiqueta": "Gravacións orais", "completa": True,
                    "nota": "arquivo do Museo do Pobo; un cero significa que "
                            "non se gravou aquí, non que non se cantase"},
    "represion":   {"etiqueta": "Vítimas da represión", "completa": True,
                    "nota": "recontos de Nomes e Voces; un cero significa que "
                            "non hai vítimas documentadas, non que non as houbese"},
    "imaxes":      {"etiqueta": "Imaxes", "completa": True,
                    "nota": "fotografías da categoría de Commons do concello e "
                            "das súas subcategorías; cada unha coa súa licenza"},
    "gastronomia": {"etiqueta": "Denominacións de orixe", "completa": True,
                    "nota": "das 36 denominacións, as 21 delimitadas por "
                            "territorio; as 15 de «toda Galicia» non se "
                            "reparten porque non informan de nada"},
    "encoros":     {"etiqueta": "Encoros e aldeas asolagadas", "completa": True,
                    "nota": "recompilación propia de prensa; onde as fontes "
                            "discrepan no ano, a discrepancia amósase"},
    "europeana":   {"etiqueta": "Fondos dixitais", "completa": True,
                    "nota": "pezas de Galiciana, do Arquivo Dixital de Galicia "
                            "e da prensa histórica que levan o nome do concello "
                            "no título; en trece concellos o nome é tamén unha "
                            "provincia ou unha palabra da paisaxe e o reconto "
                            "vai marcado"},
    "clima":       {"etiqueta": "Serie climática", "completa": True,
                    "nota": "a estación longa máis próxima, coa súa distancia; "
                            "non hai unha serie por concello"},
    # As dúas que medran por colleita:
    # O estado desta fonte NON se escribe a man: dedúcese da colleita real
    # (ver `estado_do_fondo()`). Levar "parcial: 201.800" nun literal era
    # garantía de que envellecese mal, e envelleceu: xa ían 281.800.
    "fondo":       {"etiqueta": "Fondo dixital histórico", "completa": None},
    # Buscouse nos 313 concellos, así que un cero NON é «non se mirou». O que
    # pasa é que a cartografía histórica nomea costas, cidades e provincias,
    # non cada concello rural. A ficha remite entón á liña do tempo, que si
    # cobre todo o territorio desde ≈1915.
    "mapas":       {"etiqueta": "Mapas antigos titulados", "completa": True,
                    "nota": "busca por nome, actual e histórico, no título das "
                            "coleccións de cartografía antiga de Wikimedia "
                            "Commons. Un cero significa que non hai ningún mapa "
                            "TITULADO así, non que o lugar non estea cartografado: "
                            "as follas do IGN de ≈1915 e ≈1930 cobren Galicia enteira."},
}


# O set `gal` de Hispana declara este total. Se algún día medra, o número
# sae do propio manifesto e non de aquí.
TOTAL_HISPANA = 341_359


def estado_do_fondo() -> tuple[bool, str]:
    """¿Está a colleita de Hispana rematada?

    Mírase o que hai en bronce, non o que alguén recorde. Mentres non se
    baixe todo o set, un concello sen fondo dixital pode ser un concello que
    aínda non entrou na colleita, e iso NON é ausencia.
    """
    manifestos = list((RAIZ / "data" / "bronze" / "hispana-oai").glob("*/manifesto.json"))
    baixados = sum(
        json.loads(m.read_text(encoding="utf-8"))["rexistros"] for m in manifestos
    )
    if baixados >= TOTAL_HISPANA:
        return True, (f"colleita completa: {baixados:,} rexistros do set galego "
                      f"de Hispana. Un cero aquí xa é un cero de verdade.")
    return False, (f"colleita OAI-PMH en curso: {baixados:,} dos {TOTAL_HISPANA:,} "
                   f"rexistros do set galego ({baixados / TOTAL_HISPANA:.0%})")


def contar_por_ine(nome: str) -> Counter:
    """Reconta as feicións dunha capa polo `ine` que xa levan (ADR-0040)."""
    doc = json.loads((WEB / nome).read_text(encoding="utf-8"))
    return Counter(
        f["properties"]["ine"]
        for f in doc["features"]
        if f["properties"].get("ine")
    )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    completa_fondo, nota_fondo = estado_do_fondo()
    FONTES["fondo"]["completa"] = completa_fondo
    FONTES["fondo"]["nota"] = nota_fondo

    inases = [
        f["properties"]["ine"]
        for f in json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))["features"]
    ]

    capas = {k: contar_por_ine(f"{k}.geojson")
             for k in ("bic", "ocultas", "senlleiras", "museos", "lonxas")}
    capas["lume"] = contar_por_ine("lume.geojson")
    capas["lume_sat"] = contar_por_ine("lume-effis.geojson")

    patrimonio = json.loads((WEB / "patrimonio.json").read_text(encoding="utf-8"))["por_concello"]
    persoas = json.loads((WEB / "persoas-resumo.json").read_text(encoding="utf-8"))["por_concello"]
    gazeta = json.loads((WEB / "gazeta.json").read_text(encoding="utf-8"))["por_concello"]
    fondo = json.loads((WEB / "memoria-resumo.json").read_text(encoding="utf-8"))["por_concello"]
    mapas = json.loads((WEB / "mapas-concello.json").read_text(encoding="utf-8"))["por_concello"]
    censos = json.loads((WEB / "censos.json").read_text(encoding="utf-8"))["series"]
    natureza = json.loads((WEB / "natureza.json").read_text(encoding="utf-8"))["por_concello"]
    protexido = json.loads((WEB / "redenatura-meta.json").read_text(encoding="utf-8"))["por_concello"]
    imaxes = json.loads((WEB / "imaxes-resumo.json").read_text(encoding="utf-8"))["por_concello"]
    represion = json.loads((WEB / "represion.json").read_text(encoding="utf-8"))["por_concello"]
    oral = json.loads((WEB / "oral.json").read_text(encoding="utf-8"))["por_concello"]
    europeana = json.loads((WEB / "europeana.json").read_text(encoding="utf-8"))["por_concello"]
    gastronomia = json.loads((WEB / "gastronomia.json").read_text(encoding="utf-8"))["por_concello"]
    encoros = json.loads((WEB / "encoros-aldeas.json").read_text(encoding="utf-8"))["por_concello"]
    clima_doc = json.loads((WEB / "clima.json").read_text(encoding="utf-8"))
    series = {e["id"]: len(e["serie"]) for e in clima_doc["estacions"]}
    clima = {k: series.get(v["est"], 0) for k, v in clima_doc["por_concello"].items()}

    # As fontes que medran por colleita saben ONDE miraron: o conxunto de
    # claves que teñen. Fóra dese conxunto, a ausencia non é información.
    mirados = {"fondo": set(fondo), "mapas": set(mapas)}

    por_concello, resumo = {}, Counter()
    for ine in inases:
        valores = {
            **{k: capas[k].get(ine, 0) for k in capas},
            "patrimonio": int(patrimonio.get(ine, 0) or 0),
            "persoas": int(persoas.get(ine, 0) or 0),
            "gazeta": int(gazeta.get(ine, {}).get("n_hist", 0) or 0),
            "fondo": int(fondo.get(ine, 0) or 0),
            "mapas": len(mapas.get(ine, []) or []),
            "censo": len(censos.get(ine, {}).get("anos", []) or []),
            "natureza": int(natureza.get(ine, {}).get("obs", 0) or 0),
            "protexido": len(protexido.get(ine, []) or []),
            "imaxes": int((imaxes.get(ine) or {}).get("n", 0) or 0),
            "represion": int((represion.get(ine) or {}).get("nadas", 0) or 0),
            "oral": int((oral.get(ine) or {}).get("n", 0) or 0),
            "europeana": int((europeana.get(ine) or {}).get("n", 0) or 0),
            "gastronomia": len(gastronomia.get(ine, []) or []),
            "encoros": len(encoros.get(ine, []) or []),
            "clima": clima.get(ine, 0),
        }
        caixa = {}
        for chave, cfg in FONTES.items():
            n = valores.get(chave, 0)
            if n:
                estado = "hai"
            elif cfg["completa"] or ine in mirados.get(chave, set()):
                estado = "baleiro"          # buscouse e non hai: iso é un dato
            else:
                estado = "sen_colleitar"    # non se mirou: iso NON é un dato
            caixa[chave] = {"n": n, "estado": estado}
            resumo[estado] += 1
        por_concello[ine] = caixa

    (WEB / "cobertura.json").write_text(json.dumps({
        "actualizado": dt.date.today().isoformat(),
        "nota": "Por concello e por fonte: canto hai e en que estado está. "
                "«baleiro» significa que se buscou e non hai nada; "
                "«sen_colleitar» significa que aínda non se mirou aquí, e "
                "non se debe ler como ausencia.",
        "fontes": {k: {i: v for i, v in cfg.items()} for k, cfg in FONTES.items()},
        "por_concello": por_concello,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"  concellos: {len(por_concello)} · fontes por concello: {len(FONTES)}")
    print(f"  con dato:        {resumo['hai']:>6,}")
    print(f"  buscado e baleiro: {resumo['baleiro']:>4,}")
    print(f"  SEN COLLEITAR:   {resumo['sen_colleitar']:>6,}   ← o que a ficha "
          f"non podía distinguir de «non hai»")

    riqueza = sorted(
        ((ine, sum(1 for v in c.values() if v["estado"] == "hai")) for ine, c in por_concello.items()),
        key=lambda x: -x[1],
    )
    idx = {e["ine"]: e["n"] for e in json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
           if e["tipo"] == "concello"}
    print(f"\n  mellor documentados: " +
          ", ".join(f"{idx.get(i, i)} ({n}/{len(FONTES)})" for i, n in riqueza[:5]))
    print(f"  peor documentados:   " +
          ", ".join(f"{idx.get(i, i)} ({n}/{len(FONTES)})" for i, n in riqueza[-5:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
