"""
Identificadores estables do Galicia Place Registry.

Regra: o nome NUNCA é clave primaria. Un lugar ten:

  · un URI lexible e estable   → gal:concello:ine:15078
  · un UUID interno inmutable  → derivado deterministicamente do URI (UUIDv5)

O UUID é determinista a propósito: reingerir a mesma fonte dúas veces produce
o mesmo identificador, sen consultar a base de datos e sen aleatoriedade.
Un cambio de nome (p.ex. castelanización revertida) non muda o identificador;
un cambio de código oficial si, e iso é un feito que hai que rexistrar como
sucesión, non agochar.
"""

from __future__ import annotations

import re
import unicodedata
import uuid

# Espazo de nomes propio de Arquivo Nós, derivado do DNS namespace.
# Constante para sempre: mudalo invalidaría todos os identificadores emitidos.
NAMESPACE_ARQUIVO_NOS = uuid.uuid5(uuid.NAMESPACE_DNS, "galicia.os")  # valor fixo: os UUID xa emitidos dependen del

TIPOS_LUGAR = {
    "comunidade",
    "provincia",
    "comarca",
    "concello",
    "parroquia",
    "entidade",
    "nucleo",
    "barrio",
    "rio",
    "praia",
    "monte",
    "ria",
    "illa",
    "edificio",
    "castro",
    "monumento",
    "punto",
}

_NON_VALIDO = re.compile(r"[^a-z0-9-]+")


def slug(texto: str) -> str:
    """Slug ASCII estable. Só para partes non oficiais do URI."""
    norm = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return _NON_VALIDO.sub("-", norm.lower()).strip("-")


def uri_lugar(tipo: str, autoridade: str, codigo: str) -> str:
    """
    Constrúe o URI estable dun lugar.

    >>> uri_lugar("concello", "ine", "15078")
    'gal:concello:ine:15078'
    """
    if tipo not in TIPOS_LUGAR:
        raise ValueError(
            f"Tipo de lugar descoñecido: {tipo!r}. "
            f"Engádeo a TIPOS_LUGAR se é lexítimo."
        )
    codigo = str(codigo).strip()
    if not codigo:
        raise ValueError("Un lugar non pode ter código baleiro.")
    return f"gal:{tipo}:{slug(autoridade)}:{slug(codigo)}"


def uuid_desde_uri(uri: str) -> uuid.UUID:
    """UUIDv5 determinista. O mesmo URI produce sempre o mesmo UUID."""
    return uuid.uuid5(NAMESPACE_ARQUIVO_NOS, uri)


def id_lugar(tipo: str, autoridade: str, codigo: str) -> tuple[str, uuid.UUID]:
    """Devolve (uri, uuid) para un lugar."""
    uri = uri_lugar(tipo, autoridade, codigo)
    return uri, uuid_desde_uri(uri)


class CodigoIncoherente(ValueError):
    """O código dunha entidade non encaixa co da súa entidade nai."""


def codigo_parroquia(cod_concello: str | int, cod_parroquia: str | int) -> str:
    """
    Código estable de parroquia: 7 díxitos = <concello INE 5><parroquia 2>.

    O IDEG xa entrega CODPARRO co código completo (p.ex. 1500101 = parroquia 01
    de Abegondo, 15001) e faino como float. Aquí normalízase a 7 díxitos e
    APROVÉITASE para validar que concorda co concello declarado: se un día o
    servizo devolve unha parroquia colgada doutro concello, queremos sabelo
    na ingesta e non tres capas máis arriba.

    >>> codigo_parroquia(15001, 1500101.0)
    '1500101'
    """
    c = int(float(cod_concello))
    p = int(float(cod_parroquia))
    codigo = f"{p:07d}"
    if codigo[:5] != f"{c:05d}":
        raise CodigoIncoherente(
            f"A parroquia {codigo} non pertence ao concello {c:05d} declarado."
        )
    return codigo
