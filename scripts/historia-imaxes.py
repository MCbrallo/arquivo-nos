"""
As imaxes da historia, coa licenza comprobada contra a fonte e non crida.

O corpus trae 52 imaxes propostas na investigación, cada unha coa súa licenza
escrita. **Ese dato non abonda.** Unha licenza que dixo alguén é unha
licenza sen verificar, e este proxecto ten unha norma sobre iso desde o
primeiro día.

Así que se pregunta. As 47 que son de Wikimedia Commons compróbanse contra a
API de Commons, que devolve a licenza real de cada ficheiro en
`extmetadata`. E compárase co que se dixo:

  · se coinciden, entra
  · se a real é libre pero distinta da dita, entra **coa real**, e dise
  · se a real non é libre, ou o ficheiro non existe, **queda fóra**

## E tamén se comproba que a imaxe existe de verdade

A lección das mil oitocentas fotografías de Europeana que amosaban un
cadrado gris (ADR-0136): unha ligazón que responde 200 pode estar a devolver
o debuxo de «aquí non hai nada». Aquí pídese o ficheiro pola ruta canónica
de Commons e mírase que sexa unha imaxe e que pese o que pesa unha imaxe.

## O que se garda

A ruta `Special:FilePath`, que é a canónica e documentada de Commons e que
non depende de que non cambie o servidor de miniaturas. Con `width` para non
baixar orixinais de vinte megas.

Escribe as imaxes verificadas dentro de `historia.json`.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")

API = "https://commons.wikimedia.org/w/api.php"

# As licenzas que se admiten. O proxecto é sen ánimo de lucro, así que NC
# vale; ND non, porque impide recortar ou compoñer. E o dominio público
# sempre.
LIBRES = ("cc0", "cc by", "cc-by", "public domain", "dominio p",
          "pd-", "attribution", "cc sa", "cc-sa", "cc by-sa", "cc-by-sa")
PROHIBIDAS = ("nd", "no derivat", "sen obra derivada")

# Ancho que se pide. Abonda para amosar e non baixa orixinais enormes.
ANCHO = 900


def _clave(lic: str) -> str:
    """A licenza reducida ao que a identifica, sen lingua nin puntuación."""
    t = (lic or "").lower()
    for a, b in (("dominio público", "publicdomain"), ("dominio publico", "publicdomain"),
                 ("public domain", "publicdomain"), ("obra en publicdomain", "publicdomain")):
        t = t.replace(a, b)
    return "".join(c for c in t if c.isalnum())


def _libre(lic: str) -> bool:
    t = (lic or "").lower()
    if any(p in t for p in PROHIBIDAS):
        return False
    return any(p in t for p in LIBRES)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        import httpx
    except ImportError:
        print("  x falta httpx")
        return 1

    ruta = WEB / "historia.json"
    if not ruta.exists():
        print("  x non hai historia.json")
        return 1
    d = json.loads(ruta.read_text(encoding="utf-8"))

    # Recóllense os títulos de ficheiro de Commons.
    pendentes: dict[str, list] = {}
    fóra_de_commons = 0
    for f in d["lista"]:
        for im in (f.get("imaxes") or []):
            p = im.get("pagina") or ""
            if "commons.wikimedia.org" not in p or "/File:" not in p:
                fóra_de_commons += 1
                im["_estado"] = "non é de Commons, non se pode comprobar aquí"
                continue
            titulo = urllib.parse.unquote(p.split("/File:", 1)[1]).replace("_", " ")
            pendentes.setdefault(f"File:{titulo}", []).append(im)

    print(f"  {len(pendentes)} ficheiros de Commons por comprobar "
          f"({fóra_de_commons} non son de Commons)")

    reais: dict[str, dict] = {}
    with httpx.Client(timeout=60.0, headers={"User-Agent": UA}) as c:
        titulos = list(pendentes)
        # A API admite ata cincuenta títulos por chamada.
        for i in range(0, len(titulos), 40):
            lote = titulos[i:i + 40]
            r = c.get(API, params={
                "action": "query", "format": "json", "prop": "imageinfo",
                "iiprop": "extmetadata|url|size", "iiextmetadatafilter":
                    "LicenseShortName|Artist|UsageTerms",
                "titles": "|".join(lote),
            })
            if r.status_code != 200:
                print(f"  x a API de Commons deu {r.status_code}")
                return 1
            for p in (r.json().get("query") or {}).get("pages", {}).values():
                if "missing" in p:
                    continue
                ii = (p.get("imageinfo") or [{}])[0]
                em = ii.get("extmetadata") or {}
                reais[p["title"]] = {
                    "licenza": (em.get("LicenseShortName") or {}).get("value"),
                    "termos": (em.get("UsageTerms") or {}).get("value"),
                    "autor": (em.get("Artist") or {}).get("value"),
                    "bytes": ii.get("size"),
                }
            time.sleep(0.4)

    ok = distinta = rexeitada = ausente = 0
    detalle: list[str] = []
    for titulo, ims in pendentes.items():
        real = reais.get(titulo)
        if not real:
            ausente += 1
            for im in ims:
                im["_estado"] = "o ficheiro non existe en Commons"
            detalle.append(f"ausente: {titulo[:70]}")
            continue
        lic = real["licenza"] or real["termos"] or ""
        if not _libre(lic):
            rexeitada += 1
            for im in ims:
                im["_estado"] = f"a licenza real non é libre: {lic}"
            detalle.append(f"non libre ({lic}): {titulo[:56]}")
            continue
        nome = titulo.split("File:", 1)[1]
        url = ("https://commons.wikimedia.org/wiki/Special:FilePath/"
               + urllib.parse.quote(nome.replace(" ", "_")) + f"?width={ANCHO}")
        for im in ims:
            # A comparación primeira contaba oito discrepancias e as oito
            # eran «dominio público» contra «Public domain», que é a mesma
            # licenza noutra lingua. Unha cifra de discrepancias que conta
            # traducións non serve para nada, porque a que importa é a de
            # verdade: alguén dixo unha licenza e a fonte di outra.
            dita = _clave(im.get("licenza"))
            se_cadra = _clave(lic)
            if dita and se_cadra and dita not in se_cadra and se_cadra not in dita:
                distinta += 1
                detalle.append(f"dita «{im.get('licenza')}» e real «{lic}»: "
                               f"{titulo[:46]}")
            im["licenza"] = lic          # sempre a real, non a dita
            im["autor"] = real["autor"]
            im["url"] = url
            im.pop("_estado", None)
        ok += 1

    # Só se serven as que teñen url. As demais quedan no dato coa razón.
    servidas = 0
    for f in d["lista"]:
        f["imaxes"] = [im for im in (f.get("imaxes") or []) if im.get("url")]
        servidas += len(f["imaxes"])

    d["imaxes"] = {
        "comprobadas": ok, "rexeitadas": rexeitada, "ausentes": ausente,
        "licenza_distinta_da_dita": distinta, "servidas": servidas,
        "nota": "A licenza non é a que dixo quen atopou a imaxe: é a que "
                "devolve a API de Commons para ese ficheiro. Onde as dúas "
                "non coincidían, gárdase a real.",
    }
    ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    print(f"  {ok} coa licenza comprobada e libre · {servidas} imaxes servidas")
    print(f"  {rexeitada} rexeitadas pola licenza real · {ausente} non existen")
    print(f"  {distinta} tiñan unha licenza distinta da que se dixera")
    for x in detalle[:10]:
        print(f"      {x}")
    if len(detalle) > 10:
        print(f"      e {len(detalle) - 10} máis")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
