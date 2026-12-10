"""
Cada fito da historia, co seu sitio no mapa.

Premer un fito ten que levar o mapa a onde pasou, e para iso cada mención
de lugar precisa coordenadas. Este guión dállas coa regra de sempre: só
casamentos EXACTOS co nome oficial do concello (tal cal, ou co artigo
movido), nunca por subcadea, que «Alfoz» dentro de «Foz» xa custou retirar
unha fonte enteira.

As mencións que non son un concello («Galicia», «Provincia de Lugo»)
quedan sen coordenada A PROPÓSITO: un fito de país enteiro non ten punto,
e inventarllo sería mentir. O que si levan é a marca de precisión: a
coordenada é o centroide do CONCELLO, non o sitio exacto do dolmen, e a
tarxeta dío.

Corre DESPOIS de `historia.py` (que publica) e de `historia-imaxes.py`
(que verifica as imaxes): escribe enriba de `historia.json`, coma eles.
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()


def chan(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().strip())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# A táboa de alias, escrita a man despois de comprobar cada un: son as
# formas que a xente usa e o nome oficial non recolle. Non é adiviñar.
ALIAS = {
    "alfoz": "alfoz do castrodouro",
    # O índice servido escribe «Cangas de Morrazo», coa forma castelá do
    # nexo: cásase co que hai, non co que debería haber.
    "cangas": "cangas de morrazo",
    "o courel": "folgoso do courel",
    "courel": "folgoso do courel",
}


def variantes(nome: str) -> list[str]:
    """O nome tal cal, co artigo movido, e o alias comprobado se o ten."""
    n = chan(nome)
    saida = [n]
    for art in ("a ", "o ", "as ", "os "):
        if n.startswith(art):
            saida.append(n[len(art):])
    if n in ALIAS:
        saida.append(ALIAS[n])
    return saida


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    historia = json.loads((WEB / "historia.json").read_text(encoding="utf-8"))
    cent = json.loads((WEB / "atlas" / "centroides.json").read_text(encoding="utf-8"))
    st = json.loads((WEB / "atlas" / "concellos.json").read_text(encoding="utf-8"))

    por_nome: dict[str, str] = {}
    for ine, s in st.items():
        for v in variantes(s["n"]):
            por_nome[v] = ine

    con_sitio, sen_sitio, mencions = 0, [], 0
    for f in historia["lista"]:
        algunha = False
        for lg in f.get("lugares") or []:
            mencions += 1
            ine = None
            for v in variantes(lg["nome"]):
                if v in por_nome:
                    ine = por_nome[v]
                    break
            if ine and ine in cent:
                lg["ine"] = ine
                lg["lon"], lg["lat"] = cent[ine]
                lg["precision_lugar"] = "concello"
                algunha = True
            else:
                sen_sitio.append(lg["nome"])
        if algunha:
            con_sitio += 1

    (WEB / "historia.json").write_text(
        json.dumps(historia, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")
    print(f"  {con_sitio} de {len(historia['lista'])} fitos con sitio no mapa")
    unicos = sorted(set(sen_sitio))
    print(f"  {len(unicos)} mencións sen casar (a maioría, a propósito):")
    for n in unicos[:14]:
        print(f"    · {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
