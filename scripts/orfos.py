"""
Comproba que todo o que se serve ten quen o xere (ADR-0039).

Un derivado sen orde que o reproduza envellece en silencio. Pasou con
`memoria-densidade.json`: creárase a man, e cando o fondo dixital pasou de 20
concellos a 207 o mapa seguiu pintando os 20. Ninguén rompeu nada; só non
había quen o volvese calcular.

Esta orde percorre `apps/web/public/datos/` e busca quen escribe cada
ficheiro, entre os conectores de `packages/ingest/` e os guións de
`scripts/`. Tamén mira o revés: derivados que xa non le ninguén na interface,
que son peso morto e, se están baleiros, unha función finxida (§30).

    python scripts/orfos.py        # sae con 1 se hai órfos

Non substitúe ler o código: un ficheiro pode estar "cuberto" por un nome
construído con f-strings. Cando iso pase, o comentario do conector ten que
dicilo.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()


def codigo_de(*patróns: str) -> str:
    partes = []
    for patrón in patróns:
        for f in sorted(RAIZ.glob(patrón)):
            partes.append(f.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(partes)


def escribe(nome: str, codigo: str) -> bool:
    """¿Aparece este nome nun conector ou guión, literal ou por f-string?"""
    base = re.escape(nome)
    if re.search(rf'"{base}"', codigo):
        return True
    # f"{clave}.geojson" cobre festas.geojson e museos.geojson
    sufixo = Path(nome).suffix
    return bool(re.search(rf'f"\{{\w+\}}{re.escape(sufixo)}"', codigo))


def lese(nome: str, codigo: str) -> bool:
    """¿Pídeo a interface?

    Aquí NON se pode esixir comiñas arredor: a interface escribe
    `fetch("/datos/concellos.geojson")` e os fragmentos por concello van como
    `fetch(`/datos/toponimia/${ine}.geojson`)`. Buscar `"nome"` daba trinta
    falsos positivos, que é o mesmo que non ter comprobación.
    """
    if re.search(re.escape(nome), codigo):
        return True
    # directorio fragmentado: /datos/toponimia/${...}
    return bool(re.search(rf'/datos/{re.escape(nome)}/', codigo))


def roto(f: Path) -> bool:
    """Un ficheiro baleiro non é o mesmo que un ficheiro roto.

    A primeira versión medía bytes, e acusou a `imaxes/36060.json`, que ten
    corenta e dous e di `{"cat": "Vilagarcía de Arousa", "pezas": []}`. Iso
    non é un fallo: é a afirmación de que se buscou e non hai nada, que é
    unha das cousas que este proxecto se comprometeu a dicir.

    O que si é un fallo é un ficheiro que non se pode ler, ou que se pode
    ler e non ten dentro nin a forma que promete.
    """
    if f.suffix not in (".json", ".geojson"):
        return f.stat().st_size == 0
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return True
    if isinstance(d, dict) and d.get("type") == "FeatureCollection":
        return "features" not in d
    return d is None or d == {}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    xeradores = codigo_de("packages/ingest/arquivo_nos_ingest/*.py", "scripts/*.py")
    interface = codigo_de("apps/web/app/*.tsx", "apps/web/components/*.tsx",
                          "apps/web/lib/*.ts")

    orfos, sen_lector, baleiros = [], [], []
    total = 0
    dentro = 0
    for p in sorted(WEB.iterdir()):
        total += 1
        if not escribe(p.name, xeradores):
            orfos.append(p.name)
        if p.is_dir() and not lese(p.name, interface):
            sen_lector.append(p.name + "/")
        if p.is_file():
            if p.stat().st_size < 60:
                baleiros.append(f"{p.name} ({p.stat().st_size} bytes)")
            if not lese(p.name, interface):
                sen_lector.append(p.name)
        elif p.is_dir():
            # E o de dentro. Esta porta miraba só o primeiro nivel: dun
            # directorio collía o NOME e nunca o contido, así que auditaba
            # cincuenta e dous ficheiros de tres mil oitocentos. Un derivado
            # por concello podía quedar baleiro ou desaparecer sen que
            # ninguén se decatase.
            #
            # Do contido non se comproba quen o xera (xérao quen xera o
            # directorio, e iso xa se mirou) senón que teña algo dentro,
            # que é o que se degrada en silencio.
            for f in sorted(p.rglob("*")):
                if not f.is_file():
                    continue
                dentro += 1
                if not roto(f):
                    continue
                baleiros.append(f"{p.name}/{f.name} ({f.stat().st_size} bytes)")

    print(f"  derivados servidos: {total} no primeiro nivel "
          f"e {dentro:,} dentro dos directorios")
    for etiqueta, listaxe, grave in (
        ("SEN ORDE QUE OS XERE", orfos, True),
        ("practicamente baleiros", baleiros, True),
        ("que a interface non le", sen_lector, False),
    ):
        if listaxe:
            print(f"  {etiqueta} ({len(listaxe)}):")
            for x in listaxe:
                print(f"     {'✗' if grave else '·'} {x}")
        else:
            print(f"  {etiqueta}: ningún")

    # ── e que non se lle escape unha credencial ──────────────────────────
    #
    # A clave de Europeana acabou en 17.661 ligazóns do dato servido e nunha
    # maqueta versionada, porque vén pegada ao final do URL que Europeana
    # devolve (`utm_campaign=<a-túa-clave>`). Ninguén a escribiu: copiouse
    # sen mirar dentro dun valor que viña de fóra, que é como se filtran as
    # claves de verdade.
    #
    # Non se busca «unha clave», que non se sabe como é. Búscase o que a
    # trouxo: parámetros de seguimento nun URL gardado. Non teñen ningunha
    # utilidade no dato e son o vehículo coñecido.
    con_utm: list[str] = []
    for f in sorted(WEB.rglob("*")):
        if not f.is_file() or f.suffix not in (".json", ".geojson"):
            continue
        try:
            if "utm_" in f.read_text(encoding="utf-8"):
                con_utm.append(str(f.relative_to(WEB)))
        except (OSError, UnicodeDecodeError):
            continue
    if con_utm:
        print(f"  CON PARÁMETROS DE SEGUIMENTO ({len(con_utm)}):")
        for x in con_utm[:6]:
            print(f"     ✗ {x}")
        print("     (limpa con `python scripts/limpar-claves.py`; algúns "
              "levan a credencial dentro)")
    else:
        print("  con parámetros de seguimento: ningún")

    fallos = len(orfos) + len(baleiros) + len(con_utm)
    print(f"\n  {'todo o servido ten orde e contido' if not fallos else f'{fallos} problema(s)'}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
