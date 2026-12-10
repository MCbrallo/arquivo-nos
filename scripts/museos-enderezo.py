"""
O enderezo de cada museo, do rexistro oficial.

## Por que existe

`museos.geojson` traía nome, concello e coordenada, e o campo do enderezo
estaba a `null` nos 87. A ficha da capa prometía «coa súa dirección e o seu
concello», así que prometía un dato que non tiña: a auditoría de contido do
7 de agosto de 2026 marcouno como erro e retirouse a promesa.

Esta é a outra maneira de arranxalo, que é mellor: conseguir o dato.

## A fonte

O catálogo de datos abertos da Xunta publica «Museos e coleccións visitables
do Sistema Galego de Museos» en CSV, e trae enderezo, código postal,
localidade, teléfono e web. Son **87 rexistros**, exactamente os mesmos 87
que servimos, e o casamento por nome normalizado dá 87 de 87 sen unha soa
diferenza nos dous sentidos.

Iso confirma de paso o que a auditoría deixara en dúbida: a nosa lista **si**
é a oficial. Que non figuren o MARCO, o Verbum ou o Museo do Mar de Vigo non
é un oco noso: a integración no Sistema Galego de Museos é voluntaria para os
centros privados e municipais, e eses non están.

O CSV vén en cp1252, que é o que serve o portal.

    python scripts/museos-enderezo.py
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()
SAIDA = WEB / "museos.geojson"
BRONZE = RAIZ / "data" / "bronze" / "museos-sgm"
CSV_URL = ("https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/"
           "0247/museos-coleccions-visitables-sistema-galego/001/"
           "descarga-directa-ficheiro.csv")
UA = ("arquivo-nos (atlas de memoria territorial; "
      "https://arquivonos.com)")


def chan(s: str) -> str:
    """Comparar nomes sen que un acento ou un guión decidan por nós."""
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    cru = urllib.request.urlopen(
        urllib.request.Request(CSV_URL, headers={"User-Agent": UA}),
        timeout=90).read()
    BRONZE.mkdir(parents=True, exist_ok=True)
    (BRONZE / "museos.csv").write_bytes(cru)

    filas = list(csv.DictReader(io.StringIO(cru.decode("cp1252")), delimiter=";"))
    oficial = {chan(f["DENOMINACIÓN"]): f for f in filas}
    print(f"  rexistro oficial: {len(filas)} museos e coleccións visitables")

    d = json.loads(SAIDA.read_text(encoding="utf-8"))
    postos = 0
    sen_casar: list[str] = []
    for ft in d["features"]:
        pr = ft["properties"]
        f = oficial.get(chan(pr.get("n")))
        if not f:
            sen_casar.append(pr.get("n") or "(sen nome)")
            continue
        # O enderezo enteiro, coma no rexistro: rúa, código postal e
        # localidade. Sen a localidade, «O Pazo, s/n» non leva a ningures.
        anacos = [f.get("ENDEREZO", "").strip(),
                  " ".join(x for x in (f.get("CÓDIGO POSTAL", "").strip(),
                                       f.get("LOCALIDADE", "").strip()) if x)]
        pr["d"] = ", ".join(x for x in anacos if x) or None
        if f.get("WEB", "").strip():
            pr["web"] = f["WEB"].strip()
        if pr["d"]:
            postos += 1

    if sen_casar:
        # Un nome que non casa non se adiviña: dise e déixase sen enderezo.
        print(f"  ⚠ {len(sen_casar)} sen casar co rexistro: {sen_casar[:5]}")
    d["fonte"] = ("Rexistro do Sistema Galego de Museos, Xunta de Galicia "
                  "(datos abertos)")
    d["url_fonte"] = CSV_URL
    SAIDA.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(f"  ✓ {postos} de {len(d['features'])} museos con enderezo do rexistro")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
