"""
Do bronce de patrimoniogalego á tarxeta do concello.

Son 13.844 fichas feitas a man por xente que foi ata alí, sacou a foto e
escribiu que era. Iso non o ten ningún catálogo oficial: o catálogo di que
existe un hórreo e a súa tipoloxía; isto di **como está**, se hai maleza
enriba, se se pode chegar e de quen é. É a única fonte do proxecto que
responde «e agora que tal está?».

## Tres regras que non se negocian, e por que

**O concello sae da coordenada, non do nome.** A ficha trae un `concello`
escrito, e hai 353 nomes distintos para 313 concellos. Un nome pode ser o da
parroquia, o dun concello doutra provincia ou o mesmo nome escrito doutro
xeito. Onde hai coordenada, mándase o punto contra a xeometría e decide ela
(ADR-0067). Onde non a hai, non se adiviña: queda fóra e cóntase.

**E onde os dous campos se contradín de verdade, non se publica.** Os dous
veñen da mesma man: alguén puxo o punto no mapa e escolleu o concello. As
dúas cousas se poden equivocar. En 242 fichas non coinciden, pero 218 están a
menos de 500 metros da raia, que é precisión de linde e non un erro. As que
discrepan por máis dun quilómetro son outra cousa: a igrexa de Santa María de
Ferreiros di ser de Paradela (e éo) e o punto mándaa a 32 km, a A Peroxa. Non
hai maneira de saber cal dos dous campos falla sen ir mirar unha por unha, así
que **retíranse**, e dise cantas.

**A arqueoloxía non leva coordenada.** A fonte publícaas, nós non. Non é
duplicar unha decisión allea: é que aquí hai 1.193 petróglifos e 864 castros
e as normas do proxecto prohiben publicar o que facilite o espolio. Úsase a mesma
lista de palabras que o catálogo oficial (`tipoloxia_publicable`), que vive
nun só sitio a mantón. O elemento cóntase e descríbese; o punto gárdase para
saber a que concello pertence e despois bótase.

**O que non se puido comprobar dise.** As fichas sen coordenada e as que caen
fóra de todo concello van no reconto de descartadas, coa súa razón.

Escribe `apps/web/public/datos/patrimoniogalego.json`.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

from arquivo_nos_ingest.patrimonio import tipoloxia_publicable  # noqa: E402
from rutas import Datos  # noqa: E402

WEB = Datos()
BRONCE = RAIZ / "data" / "bronze" / "patrimoniogalego" / "corrente" / "fichas.jsonl"

# Cantas fichas se listan por concello. O reconto é o de todas; a lista é
# unha mostra, e dise no propio ficheiro (a cuarta maneira de mentir).
TOPE = 12

# Campos que se serven de cada ficha. `lat`/`lon` non están: úsanse para
# decidir o concello e despois bótanse, tamén na arquitectura visible, porque
# esta fonte non é a capa de puntos —a capa de puntos é a do catálogo oficial.
#
# `obra`, `maleza`, `acceso` e `conservacion` veñen como «Si», «Non», «Bo».
# Gárdanse tal cal e frásense na interface: aquí non se interpreta nada que
# non se poida comprobar (a quinta maneira de mentir).
CAMPOS = ("id", "n", "tipo", "parroquia", "lugar", "cronoloxia",
          "conservacion", "maleza", "acceso", "obra", "propiedade", "uso", "url")

# A descrición é o mellor que ten esta fonte, e é longa. Sérvese un anaco e
# lígase á ficha enteira, que é de quen a escribiu.
TOPE_DESC = 340

BALEIROS = {"-", "—", "?", "sen determinar", "dato descoñecido",
            "dato descoñecido.", "descoñecido", "descoñecida", "n/a",
            # «Outros» é un uso que non di ningún uso, e «SiNon» é o que sae
            # cando a ficha ten as dúas caixas marcadas: nin unha nin outra
            # cousa se poden afirmar, así que quedan baleiras.
            "outros", "outras", "sinon", "nonsi"}

# Que conta como estar en risco. Son os dous chanzos peores dos cinco que
# usa a fonte. «Regular» non entra, porque regular é o estado de moitísimo
# patrimonio menor de Galicia, e metelo na mesma cifra convertería un aviso
# nunha queixa.
EN_RISCO = ("Malo", "Moi malo")

# A partir de que distancia deixa de ser precisión de linde e pasa a ser unha
# contradición. A mediana das 242 discrepancias é de 61 m e o p90 de 482 m.
CONFLITO_M = 1_000
GRAO_M = 111_000


def _limpo(v) -> str | None:
    if not isinstance(v, str):
        return None
    t = v.strip()
    if not t or t.lower() in BALEIROS:
        return None
    return t


def _anaco(t: str | None) -> str | None:
    """Corta pola última frase enteira que caiba, non a media palabra."""
    if not t or len(t) <= TOPE_DESC:
        return t
    corte = t[:TOPE_DESC]
    punto = max(corte.rfind(". "), corte.rfind("; "))
    return (corte[:punto + 1] if punto > TOPE_DESC * 0.5
            else corte.rsplit(" ", 1)[0] + "…")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not BRONCE.exists():
        print(f"  ✗ non hai bronce en {BRONCE}")
        return 1

    import re
    import unicodedata

    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    cc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    ines = [f["properties"]["ine"] for f in cc["features"]]
    por_ine = dict(zip(ines, xeos))
    arbore = STRtree(xeos)

    # Para poder cotexar o nome escrito co que di a xeometría. Non serve para
    # asignar: serve para detectar que os dous non din o mesmo.
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    def _sa(t: str | None) -> str:
        return "".join(c for c in unicodedata.normalize("NFKD", t or "")
                       if not unicodedata.combining(c)).lower().strip()

    por_nome: dict[str, str] = {}
    for i, n in nomes.items():
        for v in (n, n.split("(")[0], re.sub(r"^(A|O|As|Os)\s+", "", n)):
            por_nome[_sa(v)] = i

    por_concello: dict[str, list] = {}
    estado_por_ine: dict[str, Counter] = {}
    risco: list[dict] = []
    risco_sen_situar: Counter = Counter()
    contas: Counter = Counter()
    tipos_por_ine: dict[str, Counter] = {}
    fóra = Counter()
    sen_coord = arqueoloxicas = 0
    lidas = 0

    with BRONCE.open(encoding="utf-8") as fh:
        for liña in fh:
            liña = liña.strip()
            if not liña:
                continue
            d = json.loads(liña)
            lidas += 1
            lat, lon = d.get("lat"), d.get("lon")
            if lat is None or lon is None:
                sen_coord += 1
                fóra["sen coordenada"] += 1
                continue
            p = Point(float(lon), float(lat))
            ine = next((ines[i] for i in arbore.query(p) if xeos[i].contains(p)), None)
            if ine is None:
                fóra["fóra de todo concello"] += 1
                continue

            # Os dous campos que veñen da mesma man: se se contradín por máis
            # dun quilómetro, non se sabe cal é o bo e non se publica.
            escrito = por_nome.get(_sa(d.get("concello")))
            if escrito is not None and escrito != ine:
                if por_ine[escrito].distance(p) * GRAO_M > CONFLITO_M:
                    fóra["o punto e o nome contradinse"] += 1
                    continue

            tipo = _limpo(d.get("tipo"))
            if not tipoloxia_publicable(tipo):
                arqueoloxicas += 1

            contas[ine] += 1
            tipos_por_ine.setdefault(ine, Counter())[tipo or "sen tipo"] += 1
            ficha = {k: _limpo(d.get(k)) for k in CAMPOS}
            ficha["id"] = d.get("id")
            ficha["desc"] = _anaco(_limpo(d.get("descricion")))
            ficha["fotos"] = len(d.get("fotos") or [])
            por_concello.setdefault(ine, []).append(
                {k: v for k, v in ficha.items() if v not in (None, 0, "")})

            # -- E o estado, que se conta sobre TODAS e non sobre a mostra --
            #
            # A tarxeta amosa doce fichas por concello. Para saber que se
            # cae iso non vale: hai que contar as 13.717, porque a mostra
            # está ordenada polas que teñen descrición e ese non é o mesmo
            # criterio ca estar en pé.
            cons = _limpo(d.get("conservacion"))
            estado_por_ine.setdefault(ine, Counter())[cons or "sen dato"] += 1
            if cons in EN_RISCO:
                if tipoloxia_publicable(tipo):
                    risco.append({
                        "id": d.get("id"), "ine": ine,
                        "n": _limpo(d.get("n")), "tipo": tipo,
                        "lugar": _limpo(d.get("lugar")),
                        "parroquia": _limpo(d.get("parroquia")),
                        "cons": cons,
                        "maleza": _limpo(d.get("maleza")),
                        "acceso": _limpo(d.get("acceso")),
                        "url": _limpo(d.get("url")),
                        "fotos": len(d.get("fotos") or []),
                        "desc": _anaco(_limpo(d.get("descricion"))),
                        # A coordenada SI vai, e só aquí: isto é arquitectura
                        # en pé e visible, que é o que ADR-0014 permite
                        # situar. O que non pasa `tipoloxia_publicable` conta
                        # na cifra e non ten punto.
                        "lat": round(float(lat), 5),
                        "lon": round(float(lon), 5),
                    })
                else:
                    risco_sen_situar[ine] += 1

    # Primeiro o que ten algo que contar: descrición escrita, despois estado.
    # Só despois se corta, para que o tope non tire xusto do mellor.
    for ine, v in por_concello.items():
        v.sort(key=lambda x: (
            0 if x.get("desc") else 1,
            0 if (x.get("conservacion") or x.get("maleza")) else 1,
            -(x.get("fotos") or 0),
            (x.get("n") or "").lower()))
        por_concello[ine] = v[:TOPE]

    saída = {
        "actualizado": "2026-08-04",
        "fonte": "Patrimonio Galego, catálogo cidadán do patrimonio",
        "atribucion": "Patrimonio Galego (patrimoniogalego.net) · CC BY-SA",
        "url_fonte": "https://patrimoniogalego.net/",
        "clase_evidencia": "catalogo_colaborativo",
        "nota": f"Fichas feitas por persoas que visitaron o elemento. "
                f"Amósanse ata {TOPE} por concello, ordenadas polas que din "
                f"algo do seu estado; o reconto é o de todas. O concello sae "
                f"da coordenada, non do nome escrito na ficha.",
        "nota_arqueoloxia": "Os xacementos cóntanse e descríbense pero non se "
                            "publica onde están, como en todo o proxecto.",
        # Aquí houbo unha liña que dicía que a asociación dera unha
        # autorización expresa. Non consta ningunha. Retirada o 10 de agosto
        # de 2026: os datos seguen, coa súa cita e coa ligazón á ficha
        # orixinal, pero o sitio non afirma ter un permiso que non ten.
        "fichas_lidas": lidas,
        "fichas_servidas": sum(contas.values()),
        "descartadas": dict(fóra),
        "arqueoloxicas_sen_situar": arqueoloxicas,
        "por_concello": {
            ine: {"n": contas[ine],
                  "tipos": [{"t": t, "n": n}
                            for t, n in tipos_por_ine[ine].most_common(6)],
                  "itens": por_concello[ine]}
            for ine in sorted(contas)
        },
    }
    (WEB / "patrimoniogalego.json").write_text(
        json.dumps(saída, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    # ── O estado do país ─────────────────────────────────────────────────
    #
    # Un ficheiro á parte, e non un campo máis da tarxeta, porque responde
    # outra pregunta. A tarxeta di que hai neste concello. Isto di **que se
    # está a caer agora mesmo**, e iso é unha lista que se le de arriba a
    # abaixo e non un dato dentro dunha ficha.
    ordes = ["Moi bo", "Bo", "Regular", "Malo", "Moi malo", "sen dato"]
    total_estado: Counter = Counter()
    for c in estado_por_ine.values():
        total_estado.update(c)
    risco.sort(key=lambda x: (x["cons"] != "Moi malo", (x["n"] or "").lower()))

    estado = {
        "actualizado": "2026-08-04",
        "fonte": "Patrimonio Galego, catálogo cidadán do patrimonio",
        "atribucion": "Patrimonio Galego (patrimoniogalego.net) · CC BY-SA",
        "url_fonte": "https://patrimoniogalego.net/",
        "clase_evidencia": "catalogo_colaborativo",
        "nota": "O estado cóntase sobre as "
                f"{sum(contas.values()):,} fichas servidas, non sobre a "
                "mostra de doce que amosa a tarxeta. Quen o anotou foi unha "
                "persoa que estivo alí, así que é o que viu ese día e non "
                "unha inspección técnica.",
        "nota_risco": "En risco son os dous chanzos peores dos cinco que usa "
                      "a fonte. «Regular» non entra: é o estado de moitísimo "
                      "patrimonio menor, e metelo aquí convertería un aviso "
                      "nunha queixa.",
        "nota_arqueoloxia": "Os xacementos en risco cóntanse pero non se "
                            "sitúan. A fonte publica onde están; nós non, "
                            "porque publicar onde hai un castro sen escavar "
                            "en mal estado é sinalarllo a quen o vai furar.",
        # Aquí houbo unha liña que dicía que a asociación dera unha
        # autorización expresa. Non consta ningunha. Retirada o 10 de agosto
        # de 2026: os datos seguen, coa súa cita e coa ligazón á ficha
        # orixinal, pero o sitio non afirma ter un permiso que non ten.
        "orde": ordes,
        "total": {k: total_estado.get(k, 0) for k in ordes},
        "en_risco": len(risco) + sum(risco_sen_situar.values()),
        "en_risco_situados": len(risco),
        "en_risco_sen_situar": sum(risco_sen_situar.values()),
        "por_concello": {
            ine: {**{k: c.get(k, 0) for k in ordes if c.get(k)},
                  "risco": (c.get("Malo", 0) + c.get("Moi malo", 0)),
                  "n": sum(c.values())}
            for ine, c in sorted(estado_por_ine.items())},
        "pezas": risco,
    }
    (WEB / "estado-patrimonio.json").write_text(
        json.dumps(estado, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"  {lidas:,} fichas lidas · {sum(contas.values()):,} servidas en "
          f"{len(contas)} concellos")
    print(f"  estado: " + " · ".join(
        f"{k} {total_estado.get(k, 0):,}" for k in ordes if total_estado.get(k)))
    print(f"  en risco: {estado['en_risco']:,}  "
          f"({len(risco):,} sitúanse, {sum(risco_sen_situar.values()):,} son "
          f"xacementos e só se contan)")
    print(f"  {arqueoloxicas:,} arqueolóxicas: cóntanse, non se sitúan")
    if fóra:
        print("  descartadas: " + ", ".join(f"{v:,} {k}" for k, v in fóra.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
