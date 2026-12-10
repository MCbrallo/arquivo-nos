"""
A serie censal, e o único ano dela que non se contou.

## O achado

O censo de 1842 **non contou persoas: contou veciños**, que daquela quería
dicir fogares. A columna de poboación que publica o INE para ese ano non é
un reconto: é o resultado de multiplicar os fogares por un coeficiente.

Non hai que crerllo a ninguén, porque o dato ensínao só. Medido nas nosas
propias series o 7 de agosto de 2026:

  · en Lugo e Ourense, poboación de 1842 = fogares × 5, **exacto**, nos 95
    concellos onde as dúas columnas están
  · na Coruña, × 4,756, que é un coeficiente provincial

## Por que importa

O atlas afirma, para cada concello, **canto perdeu desde o seu máximo**, e
píntao no mapa da despoboación. En dez concellos o ano máis alto de toda a
serie era 1842, así que a súa cor e a súa frase colgaban dunha
multiplicación do século XIX.

Non é un decimal de máis: é unha afirmación sostida por un coeficiente que
non se mediu aquí.

## O que se fai, e o que non

**O punto queda na curva.** Non se borra dato. É a única cifra que hai antes
de 1857 e serve para ver a forma, que é para o que está unha curva.

**O punto non decide nada.** Non entra no cálculo do máximo, nin no de canto
se perdeu, nin no reconto de «en que ano tocaron teito máis concellos».

**E dise.** Onde se debuxa vai marcado como estimación, e onde se explica
dise por que. Un dato marcado é dato; un dato calado que sostén unha
afirmación é outra cousa.

Esta é a decisión sobre a primeira das tres propostas que había.

## Por que isto é un módulo

Porque `CENSOS` estaba escrito tres veces, en `atlas-datos.py`, en
`figuras-concello.py` e na porta `figuras-auditoria.py`. Tres copias da
mesma regra desvíanse á primeira, e a terceira era xustamente a porta que
comproba as outras dúas: se a regra do máximo vivise só nas dúas primeiras,
a porta seguiría dando por bo o máximo vello.
"""

from __future__ import annotations

# Os anos nos que houbo censo. Todo o demais que apareza na fonte
# (rectificacións, padróns intercensais) queda fóra: unha serie que mestura
# recontos con estimacións non se pode ler.
CENSOS = {1842, 1857, 1860, 1877, 1887, 1897, 1900, 1910, 1920, 1930, 1940,
          1950, 1960, 1970, 1981, 1991, 2001, 2011, 2021}

# Os que non se contaron. Debúxanse, pero non afirman.
ESTIMADOS = {1842}

# O primeiro ano no que se contou xente de verdade. Dise nas explicacións,
# e sae de aquí para non escribilo a man en cada sitio.
PRIMEIRO_CONTADO = min(CENSOS - ESTIMADOS)


def serie_censal(s: dict) -> list[list[int]]:
    """Os censos dun concello: de dereito, e caendo á de feito onde falte.

    É a serie canónica que declara `censos.json`. Devólvese enteira, co ano
    estimado incluído: quen debuxa quere velo, quen afirma non.
    """
    pares = []
    for a, x, y in zip(s.get("anos", []), s.get("dereito", []),
                       s.get("feito", [])):
        v = x if x is not None else y
        if v is not None and a in CENSOS:
            pares.append([a, v])
    return sorted(pares)


def contados(serie):
    """A parte da serie que se contou. É a que pode sostener unha frase."""
    return [p for p in serie if p[0] not in ESTIMADOS]


def pico(serie):
    """O máximo, sen contar os anos estimados.

    Se un concello só tivese anos estimados (non pasa, pero pasaría se algún
    día se engade outro ano á lista), devólvese o máximo do que haxa: mellor
    unha cifra marcada ca ningunha.
    """
    limpa = contados(serie) or serie
    return max(limpa, key=lambda p: p[1]) if limpa else None
