"""
As figuras de cada concello.

A tarxeta tiña dúas gráficas e trinta cifras. Unha cifra soa non conta nada:
«118 bens catalogados» non di se son moitos, nin de que son, nin desde
cando. E había datos colleitados que non se debuxaban en ningures, entre
eles series climáticas desde 1931 e catro mil incendios con ano e superficie.

Isto calcula, para cada concello, o que se pode debuxar:

  1. a poboación longa, dos censos de 1842 a 2021
  2. a poboación recente, do padrón, ano a ano ata 2025
  3. o concello fronte a Galicia, ambos en índice 100 = 1900
  4. de que é o patrimonio que ten
  5. en que século naceu a súa xente
  6. cantas veces sae no DOG cada ano, e cando saíu por primeira vez
  7. canto ardeu cada ano
  8. como quentou o clima na estación máis próxima
  9. que animais e plantas se observan aquí

O que non se pode debuxar honestamente non se debuxa. A tipoloxía do
patrimonio só está no 10 % das fichas; a Gazeta serve cinco documentos de
trinta e non dá reparto ningún. Nos dous casos dise o que si se sabe.

Nada disto se inventa: todo sae de ficheiros que xa estaban colleitados e
comprobados. O que aquí se fai é contar e ordenar.

## O ano que se amosa

A serie censal remata en 2021 porque os censos son cada dez anos. O padrón
é anual e chega a **2025**, e é o que ten que dar a cifra de portada: dicir
que un concello ten a poboación de 2021 cando se sabe a de 2025 é dar un
dato vello tendo o novo.
"""

from __future__ import annotations

import json
import re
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
SAIDA = WEB / "figuras"

# A regra dos censos vive nun só sitio: ver `scripts/censo.py`.
from censo import (CENSOS, ESTIMADOS, PRIMEIRO_CONTADO, serie_censal,  # noqa: E402,F401
                   pico as pico_censal)


def ler(nome: str, defecto=None):
    ruta = WEB / nome
    if not ruta.exists():
        return defecto
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError:
        return defecto




CODIGO = re.compile(r"(\d{5})\s*\(([^)]*)\)")


def _nomes(quen: str, concellos: dict[str, str]) -> str:
    """Os concellos que nomea unha alteración, co nome de hoxe se o teñen."""
    saíu = []
    for codigo, historico in CODIGO.findall(quen):
        # Os concellos extintos (os códigos 5xx) só teñen o nome que lles
        # daba o INE, e ás veces leva un cualificador pegado cun guión:
        # «Oza -Partido de La Coruña». Na frase queda o nome; a forma
        # enteira segue en `censos.json`, que é de onde sae isto.
        vello = historico.strip().split(" -")[0].strip()
        saíu.append(concellos.get(codigo) or vello)
    if not saíu:
        return quen
    if len(saíu) == 1:
        return saíu[0]
    return f"{', '.join(saíu[:-1])} e {saíu[-1]}"


def _contar_alteracion(a: dict, concellos: dict[str, str]) -> dict:
    """A alteración dita en galego, para poder poñela tal cal na ficha."""
    quen = _nomes(a["quen"], concellos)
    ano = a["ano"]
    texto = {
        "medra": f"No censo de {ano} este concello xa incorporara a {quen}",
        "mingua": f"No censo de {ano} xa se separara {quen}",
        "nace": f"Este concello aparece no censo de {ano}, "
                f"segregado de {quen}",
        "nace_fusion": f"Este concello aparece no censo de {ano}, "
                       f"da fusión de {quen}",
        "renomea": f"No censo de {ano} aparece co nome de hoxe: antes era "
                   f"{quen}",
        "desaparece": f"Este concello desaparece no censo de {ano}, "
                      f"integrado en {quen}",
    }.get(a["tipo"], f"O termo municipal mudou no censo de {ano}")
    return {"ano": ano, "tipo": a["tipo"], "texto": texto}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)

    censos = (ler("censos.json", {}) or {}).get("series", {})
    padron = (ler("poboacion.json", {}) or {}).get("series", {})
    clima = ler("clima.json", {}) or {}
    natureza = (ler("natureza.json", {}) or {}).get("por_concello", {})
    lume = ler("lume.geojson", {}) or {}
    dog = (ler("dog.json", {}) or {}).get("por_concello", {})
    eolico = ler("eolico.json", {}) or {}
    vinedo = (ler("vinedo.json", {}) or {}).get("por_concello", {})
    idx = ler("indice.json", []) or []
    concellos = {e["ine"]: e["n"] for e in idx if e.get("tipo") == "concello"}

    # ── Galicia enteira, para poder comparar ──────────────────────────────
    galicia: dict[int, int] = defaultdict(int)
    for ine, s in censos.items():
        for a, v in serie_censal(s):
            galicia[a] += v
    base_gal = galicia.get(1900) or 1
    gal_idx = [[a, round(galicia[a] / base_gal * 100, 1)] for a in sorted(galicia)]

    # ── ata onde chega cada fonte ─────────────────────────────────────────
    # Non se escribe a man: pregúntaselle ao ficheiro. Se mañá o SIRFOG
    # publica a campaña de 2023, o eixe estírase só.
    anos_lume = sorted({f["properties"]["a"] for f in lume.get("features", [])
                        if f.get("properties", {}).get("a")})
    cobre_lume = [anos_lume[0], anos_lume[-1]] if anos_lume else None
    dog_meta = ler("dog.json", {}) or {}
    try:
        cobre_dog = [int(str(dog_meta["dende"])[:4]), int(str(dog_meta["ata"])[:4])]
    except (KeyError, TypeError, ValueError):
        cobre_dog = None

    # ── incendios por concello e ano ──────────────────────────────────────
    lumes: dict[str, dict[int, list]] = defaultdict(lambda: defaultdict(lambda: [0, 0.0]))
    for f in lume.get("features", []):
        pr = f.get("properties", {})
        ine, a, ha = pr.get("ine"), pr.get("a"), pr.get("ha") or 0
        if not ine or not a:
            continue
        lumes[ine][a][0] += 1
        lumes[ine][a][1] += float(ha)

    # ── aeroxeradores por concello, contra os límites ─────────────────────
    # Cóntanse polo punto, non polo nome: os parques chámanse como a serra,
    # non como o concello, e un parque pode caer en tres concellos á vez.
    from shapely.geometry import shape, Point
    from shapely.strtree import STRtree

    cc = ler("concellos.geojson", {}) or {}
    xeos = [shape(f["geometry"]) for f in cc.get("features", [])]
    ines = [f["properties"]["ine"] for f in cc.get("features", [])]
    arbore = STRtree(xeos) if xeos else None
    eol_conta: dict[str, list] = defaultdict(lambda: [0, 0])
    if arbore:
        for x in eolico.get("aeroxeradores", []):
            p = Point(x[0], x[1])
            for i in arbore.query(p):
                if xeos[i].contains(p):
                    eol_conta[ines[i]][0 if x[3] == "xira" else 1] += 1
                    break

    escritos = 0
    pesos = []
    for ine, nome in sorted(concellos.items()):
        fig: dict = {}

        # ── 1-3. poboación ────────────────────────────────────────────────
        cen = serie_censal(censos.get(ine, {}))
        pad = [[a, v] for a, v in (padron.get(ine) or []) if v is not None]
        if cen or pad:
            pob: dict = {}
            if cen:
                pob["censos"] = cen
                # ── As alteracións de termo ──────────────────────────────
                #
                # Vigo multiplicou por vinte e seis desde 1857, e en 1904
                # anexionou Bouzas e en 1941 Lavadores. A curva sube igual
                # nos dous casos e non é o mesmo feito. O dato non se
                # corrixe: dise, e márcase o ano.
                #
                # O texto compóñese aquí e non na interface porque fai
                # falla o índice para poñer o nome de hoxe onde o INE dá o
                # de daquela: «36061 (Villanueva de Arosa)» é Vilanova de
                # Arousa. Cando o código é dun concello extinto (os 5xx)
                # queda o nome histórico, que é o único que hai.
                alt = [_contar_alteracion(a, concellos)
                       for a in (censos.get(ine) or {}).get("alteracions", [])]
                if alt:
                    pob["alteracions"] = alt
                pico = pico_censal(cen)
                pob["pico"] = pico
                # Que anos desta serie non se contaron. Vai no dato e non
                # nunha constante da interface: quen debuxa a curva ten que
                # poder marcalos sen saber de memoria cal foi.
                est = [a for a, _ in cen if a in ESTIMADOS]
                if est:
                    pob["estimados"] = est
                base = next((v for a, v in cen if a == 1900), None)
                if base:
                    pob["idx"] = [[a, round(v / base * 100, 1)] for a, v in cen]
                    pob["idx_galicia"] = gal_idx
            if pad:
                pob["padron"] = pad
                pob["hoxe"] = pad[-1]
                # A dirección dos últimos cinco anos: é o que a xente
                # pregunta de verdade, «e agora, sube ou baixa».
                if len(pad) >= 6:
                    a0, v0 = pad[-6]
                    a1, v1 = pad[-1]
                    pob["tendencia"] = {
                        "desde": a0, "ata": a1,
                        "cambio": v1 - v0,
                        "pc": round((v1 - v0) / v0 * 100, 1) if v0 else 0,
                    }
            if cen and pad:
                p_max = pob.get("pico", [0, 0])
                if p_max[1]:
                    pob["perda_desde_pico"] = round(1 - pad[-1][1] / p_max[1], 3)
            # Oza-Cesuras e Cerdedo-Cotobade non teñen serie propia no INE
            # porque naceron dunha fusión: a súa é a suma dos dous concellos
            # que se xuntaron, e remata onde remataron eles. Iso dise, ou a
            # curva parece que se corta sen razón.
            fonte_ine = (censos.get(ine) or {})
            if fonte_ine.get("composta_de"):
                pob["composta_de"] = fonte_ine["composta_de"]
            fig["poboacion"] = pob

        # ── 4. de que é o patrimonio ──────────────────────────────────────
        pat = ler(f"patrimonio/{ine}.geojson", None)
        if pat and pat.get("features"):
            # Só o 10 % das fichas do catálogo levan tipoloxía. Debuxar un
            # gráfico onde nove de cada dez porcións din «sen clasificar»
            # non informa de nada: infórmase do que si está clasificado e
            # dise sobre cantos, ou non se debuxa.
            tipos = Counter(
                (f["properties"].get("t") or "").strip()
                for f in pat["features"] if (f["properties"].get("t") or "").strip())
            # Dous números que non son o mesmo e que hai que dar os dous.
            # O catálogo ten 169 bens neste concello, pero o ficheiro
            # xeográfico ten 122: a diferenza son os xacementos
            # arqueolóxicos, que se gardan **sen coordenada** para non
            # facilitar o espolio. Se se dá só un, a tarxeta contradise
            # soa: o encabezado dicía 169 e a frase 122.
            fig["patrimonio_situado"] = len(pat["features"])
            if sum(tipos.values()) >= 8:
                fig["patrimonio_tipos"] = {
                    "de": sum(tipos.values()),
                    "sobre": len(pat["features"]),
                    "itens": [[k, v] for k, v in tipos.most_common(8)],
                }
            # A parroquia si está en case todas, e responde a mesma
            # pregunta por outro lado: onde se concentra o que hai.
            paz = Counter(
                (f["properties"].get("pa") or "").strip()
                for f in pat["features"] if (f["properties"].get("pa") or "").strip())
            if len(paz) >= 3:
                fig["patrimonio_parroquias"] = [[k, v] for k, v in paz.most_common(8)]

        # ── 5. en que século naceu a súa xente ────────────────────────────
        ps = ler(f"persoas/{ine}.json", []) or []
        if ps:
            sec = Counter((p["nac"] - 1) // 100 + 1 for p in ps if p.get("nac"))
            if sec:
                fig["persoas_seculos"] = [[s, sec[s]] for s in sorted(sec)]
            ofi = Counter((p.get("ocu") or "sen oficio") for p in ps)
            fig["persoas_oficios"] = [[k, v] for k, v in ofi.most_common(8)]

        # ── 6. cando apareceu no boletín ──────────────────────────────────
        #
        # A primeira versión disto contaba as datas dos documentos servidos
        # e debuxaba unha barra por década. Pero só se serven seis do DOG e
        # cinco da Gazeta: sería un histograma dos seis últimos chamándolle
        # historia. O DOG conta agora os anos na propia colleita, e da
        # Gazeta non hai reparto, así que dela dise o único que se sabe de
        # certo: cando foi a primeira vez.
        dd = dog.get(ine) or {}
        if dd.get("anos"):
            fig["dog_anos"] = [[int(a), n] for a, n in sorted(dd["anos"].items())]
            if cobre_dog:
                fig["dog_cobre"] = cobre_dog
        # Cantas desas mencións son o nome dentro dun organismo e non do
        # lugar. En Ferrol son o 76 %, no Barco de Valdeorras o 85 %.
        if dd.get("n_organismo"):
            fig["dog_organismo"] = dd["n_organismo"]
        gz = ler(f"gazeta/{ine}.json", {}) or {}
        anos_gz = [int(x["d"][-4:]) for x in (gz.get("mais_antigas") or [])
                   if (x.get("d") or "")[-4:].isdigit()]
        if anos_gz:
            fig["gazeta_primeira"] = {"ano": min(anos_gz),
                                      "n": (gz.get("historicos") or [{}])[0].get("n")
                                           or len(anos_gz)}

        # ── 7. canto ardeu ────────────────────────────────────────────────
        #
        # Vai co rango que cobre a fonte, non só cos anos nos que ardeu. Sen
        # el, un concello que só ardeu en 2021 debuxaba unha barra soa
        # ocupando o gráfico enteiro e non había maneira de distinguir «arde
        # un ano de tres» de «só temos dato dun ano». O oco tamén é dato.
        if ine in lumes:
            fig["lume"] = [[a, v[0], round(v[1], 1)]
                           for a, v in sorted(lumes[ine].items())]
            if cobre_lume:
                fig["lume_cobre"] = cobre_lume

        # ── 8. como quentou ───────────────────────────────────────────────
        ce = (clima.get("por_concello") or {}).get(ine)
        if ce:
            est = next((e for e in clima.get("estacions", []) if e["id"] == ce["est"]), None)
            if est and est.get("serie"):
                fig["clima"] = {
                    "estacion": est["n"], "km": ce.get("km"),
                    # Só temperatura media e chuvia: as máximas e mínimas
                    # dun ano son ruído, e o que se quere ver é a deriva.
                    "serie": [[s["a"], s.get("t"), s.get("p")]
                              for s in est["serie"] if s.get("t") is not None],
                }

        # ── 9. que se observa aquí ────────────────────────────────────────
        nt = natureza.get(ine)
        if nt and nt.get("top"):
            # Non se agrupa por clase: `top` son as especies máis
            # observadas, e as máis observadas son sempre paxaros, así que
            # o gráfico de clases diría «aves 100 %» en todo o país e sería
            # unha propiedade da lista, non do territorio.
            fig["natureza"] = {
                "obs": nt.get("obs"),
                "top": [[x["n"], x.get("obs") or 0] for x in nt["top"][:8]],
            }

        # ── cifras soltas que acompañan ───────────────────────────────────
        extra = {}
        if ine in eol_conta:
            extra["eolicos"] = eol_conta[ine]
        if ine in vinedo:
            extra["vinedo_ha"] = vinedo[ine]["ha"]
        if extra:
            fig["extra"] = extra

        if not fig:
            continue
        ruta = SAIDA / f"{ine}.json"
        ruta.write_text(json.dumps(fig, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        escritos += 1
        pesos.append(ruta.stat().st_size)

    pesos.sort()
    print(f"  figuras: {escritos} concellos · mediana {pesos[len(pesos) // 2] // 1024} kB "
          f"· maior {pesos[-1] // 1024} kB · total {sum(pesos) // 1024} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
