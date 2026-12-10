"""
Propón imaxes para os fitos que non teñen, e propóns sen inventar.

O corpus trae 36 fitos con imaxe e 86 sen ela. Este guión busca cada un
dos que faltan na Galipedia, colle a imaxe principal do artigo que mellor
casa e pregúntalle a Commons pola licenza REAL antes de propor nada. O que
escribe vai a `data/historia/fitos.json`, que é o canal de sempre: despois
`historia.py` publica e `historia-imaxes.py` volve verificar cada unha,
que dúas comprobacións custan pouco e unha soa é un descoido.

## O que NON se acepta, e por que

- Un artigo que non comparte ningunha palabra significativa co fito: unha
  busca que devolve calquera cousa é peor ca ningunha.
- Ficheiros que son mapa, escudo, bandeira, logo ou SVG: son diagramas,
  non fotografías do que pasou.
- Licenzas que non son libres ou que prohiben obra derivada, coa mesma
  táboa ca `historia-imaxes.py`.

Cada proposta di de que artigo saíu, para poder auditala despois.
"""

from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FITOS = RAIZ / "data" / "historia" / "fitos.json"

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
GALIPEDIA = "https://gl.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"

LIBRES = ("cc0", "cc by", "cc-by", "public domain", "dominio p",
          "pd-", "attribution", "cc sa", "cc-sa", "cc by-sa", "cc-by-sa")
PROHIBIDAS = ("nd", "no derivat", "sen obra derivada")

# O que non é unha fotografía do que pasou.
RUIN = re.compile(r"\.svg$|mapa|map[_ .-]|locator|escudo|coat[_ ]of|flag|"
                  r"bandeira|logo|seal|blas[oó]n|diagram", re.I)


def _pedir(url: str, params: dict) -> dict:
    q = urllib.parse.urlencode(params)
    pedido = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.loads(r.read())


def _chan(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _palabras(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-zñ]+", _chan(s)) if len(w) > 4}


def _licenza_libre(lic: str) -> bool:
    c = lic.lower()
    if any(p in c for p in PROHIBIDAS):
        return False
    return any(p in c for p in LIBRES)


def buscar_imaxe(fito: dict) -> dict | None:
    titulo = fito["titulo"]
    consulta = titulo.split(":", 1)[-1].strip() if ":" in titulo else titulo
    try:
        b = _pedir(GALIPEDIA, {"action": "query", "list": "search",
                               "srsearch": consulta, "srlimit": 3,
                               "format": "json"})
    except Exception:
        return None
    achados = b.get("query", {}).get("search", [])
    if not achados:
        return None
    artigo = achados[0]["title"]

    # A garda de sentido: o artigo ten que compartir polo menos unha
    # palabra significativa co fito. «Calquera cousa» non entra.
    contexto = _palabras(titulo) | _palabras(fito.get("que_pasou") or "")
    if not (_palabras(artigo) & contexto):
        return None

    try:
        p = _pedir(GALIPEDIA, {"action": "query", "prop": "pageimages",
                               "piprop": "name", "titles": artigo,
                               "format": "json"})
    except Exception:
        return None
    paxinas = p.get("query", {}).get("pages", {})
    nome = next((v.get("pageimage") for v in paxinas.values()
                 if v.get("pageimage")), None)
    if not nome or RUIN.search(nome):
        return None

    # A licenza REAL, de Commons, non a que apeteza supor.
    try:
        c = _pedir(COMMONS, {"action": "query", "titles": f"File:{nome}",
                             "prop": "imageinfo", "iiprop": "extmetadata",
                             "format": "json"})
    except Exception:
        return None
    info = next(iter(c.get("query", {}).get("pages", {}).values()), {})
    meta = (info.get("imageinfo") or [{}])[0].get("extmetadata") or {}
    lic = (meta.get("LicenseShortName") or {}).get("value") or ""
    if not _licenza_libre(lic):
        return None
    autor = re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value") or "").strip()

    return {
        "descricion": f"Imaxe do artigo «{artigo}» da Galipedia.",
        "pagina": "https://commons.wikimedia.org/wiki/File:"
                  + urllib.parse.quote(nome.replace(" ", "_")),
        "licenza": lic,
        "custodia": "Wikimedia Commons" + (f", autor {autor}" if autor else ""),
        "autor": autor,
        "proposta": f"automática, do artigo «{artigo}» da Galipedia",
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.loads(FITOS.read_text(encoding="utf-8"))
    postas, miradas = 0, 0
    for periodo in d["periodos"]:
        for f in periodo["fitos"]:
            if f.get("imaxes"):
                continue
            miradas += 1
            im = buscar_imaxe(f)
            time.sleep(0.4)
            if not im:
                print(f"  · {f['ano']:>5} {f['titulo'][:58]} → sen imaxe defendible")
                continue
            f["imaxes"] = [im]
            postas += 1
            print(f"  ✓ {f['ano']:>5} {f['titulo'][:48]} → {im['pagina'].rsplit('/', 1)[-1][:50]} · {im['licenza']}")
    FITOS.write_text(json.dumps(d, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    print(f"\n  {postas} propostas novas de {miradas} fitos sen imaxe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
