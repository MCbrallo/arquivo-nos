"""
Comproba que as denominacións que damos por «toda Galicia» o son de verdade.

## Por que existe

`gastronomia.py` mete en `toda_galicia` todo o que non trae concellos no
CSV. Iso é cómodo e é perigoso: unha denominación á que se lle esquecese
a lista de concellos pasaría a dicir «toda Galicia» sen que ninguén o
decidise, e o mapa afirmaría algo falso sen queixarse.

E non é hipotético. A Pataca de Galicia tivo ata 2018 catro subzonas con
concellos nomeados (Bergantiños, Terra Chá-A Mariña, Lemos e A Limia), e a
Castaña de Galicia estivo delimitada por comarcas ata decembro de 2024. As
dúas son hoxe de toda Galicia, pero foron delimitadas: se este atlas
existise en 2017 e alguén copiase a clasificación de hoxe, estaría a
mentir.

## Como o comproba

Non se fía do CSV: vai ao prego que o propio CSV cita, báixao e busca a
frase que define o ámbito. Se non atopa unha frase que diga que abarca
Galicia enteira, marca a denominación para revisar. Non decide el: avisa.

    python scripts/dop-ambito.py
"""

from __future__ import annotations

import csv
import html as _html
import io
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CSV = RAIZ / "data" / "manual" / "dop-ixp-concellos.csv"
UA = ("arquivo-nos (atlas de memoria territorial; "
      "https://arquivonos.com)")

# As frases coas que un prego di «isto é Galicia enteira». Escríbense as
# que se atoparon de verdade nos pregos, non as que un imaxina: cada un
# redáctao á súa maneira e ningunha lista curta as colle todas. A primeira
# versión desta lista deixaba fóra dúas por unha letra: a Ternera Gallega
# di «se extiende AL territorio de Galicia» e o Pan Galego «abarca la
# totalidad DE LA Comunidad Autónoma», e ningunha das dúas casaba.
ENTEIRA = re.compile(
    r"(abarca|comprende|se extiende al?|extendese a|abrangue)\s+"
    r"(la totalidad del territorio|la totalidad de la Comunidad|"
    r"todo el territorio|toda la Comunidad|territorio de Galicia|"
    r"la Comunidad Aut[óo]noma|el territorio de Galicia|"
    r"todos los municipios de la Comunidad|toda la Comunidad Aut[óo]noma|"
    r"todas las comarcas|a totalidade do territorio)"
    r"|[áa]mbito geogr[áa]fico de la Comunidad Aut[óo]noma de Galicia",
    re.I)

# A do mar non se mide con isto: a súa zona son rías e polígonos de
# bateas, e dise no seu propio campo.
FÓRA = ("Mexillón",)


def texto(url: str) -> str:
    b = urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": UA}),
        timeout=60).read()
    if b[:4] == b"%PDF":
        tmp = RAIZ / "data" / "bronze" / "_prego.pdf"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(b)
        saida = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", str(tmp), "-"],
            capture_output=True, text=True, encoding="utf-8").stdout
        tmp.unlink(missing_ok=True)
        return saida
    return _html.unescape(re.sub(r"<[^>]+>", " ", b.decode("utf-8", "ignore")))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    filas = list(csv.DictReader(io.open(CSV, encoding="utf-8"), delimiter=";"))
    sen_concellos = [f for f in filas if not f["concellos"].strip()
                     and not any(x in f["denominacion"] for x in FÓRA)]
    print(f"  {len(sen_concellos)} denominacións declaradas de toda Galicia\n")

    dubidosas: list[str] = []
    for f in sen_concellos:
        nome = f["denominacion"].split(" / ")[0]
        try:
            t = " ".join(texto(f["fonte_url"]).split())
        except Exception as e:  # noqa: BLE001
            print(f"  ? {nome[:40]:42s} non se puido ler o prego "
                  f"({type(e).__name__})")
            dubidosas.append(nome)
            continue
        m = ENTEIRA.search(t)
        if m:
            print(f"  ✓ {nome[:40]:42s} {t[m.start():m.start()+72]}…")
        else:
            print(f"  ✗ {nome[:40]:42s} o prego non di que sexa Galicia enteira")
            dubidosas.append(nome)

    if dubidosas:
        print(f"\n  x {len(dubidosas)} por revisar: {', '.join(dubidosas)}")
        print("    Ou o prego cambiou, ou faltan os concellos no CSV. Unha "
              "denominación\n    delimitada dita como «toda Galicia» é o mapa "
              "afirmando o que non sabe.")
        return 1
    print("\n  ok todas as que dicimos de toda Galicia dinno tamén no seu prego")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
