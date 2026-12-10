"""
As claves: nunca no repositorio, e nunca escritas a man dúas veces.

Toda credencial se le do contorno. Iso está ben e non cambia. O que faltaba
era o outro lado: se non está no contorno, había que acordarse de exportala
cada vez, e a alternativa que a xente acaba usando é pegala nun script.

Aquí engádese un só sitio máis onde mirar, `.env` na raíz do proxecto, que
está en `.gitignore` desde antes de existir este ficheiro. Nada máis: nin se
sube, nin se imprime, nin se garda en ningún manifesto.

`fontes.yaml` di que fontes precisan clave; isto só sabe onde buscala.
"""

from __future__ import annotations

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
FICHEIRO = RAIZ / ".env"


def _do_ficheiro() -> dict[str, str]:
    if not FICHEIRO.exists():
        return {}
    saida: dict[str, str] = {}
    for liña in FICHEIRO.read_text(encoding="utf-8").splitlines():
        liña = liña.strip()
        if not liña or liña.startswith("#") or "=" not in liña:
            continue
        k, v = liña.split("=", 1)
        saida[k.strip()] = v.strip().strip('"').strip("'")
    return saida


def clave(nome: str, para: str) -> str:
    """A credencial `nome`, ou un erro que di como conseguila.

    `para` é para que serve, porque un «falta EUROPEANA_KEY» a secas non lle
    di a ninguén que ten que ir darse de alta en pro.europeana.eu.
    """
    valor = os.environ.get(nome) or _do_ficheiro().get(nome)
    if not valor:
        raise RuntimeError(
            f"falta a credencial {nome}, que fai falla para {para}.\n"
            f"Ponse nunha variable de contorno ou nunha liña "
            f"«{nome}=...» do ficheiro .env da raíz, que non se versiona.\n"
            f"A clave NON vai nunca no repositorio."
        )
    return valor


def hai(nome: str) -> bool:
    """Se a credencial está dispoñible, sen esixila."""
    return bool(os.environ.get(nome) or _do_ficheiro().get(nome))
