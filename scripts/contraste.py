"""
Preguntarlle á fonte se o que publicamos é o que ela di.

Todas as portas que hai comproban o dato **contra si mesmo**: que o total
cadre coa suma, que a figura diga o mesmo que o ficheiro, que o punto caia
no seu concello. Iso detecta a incoherencia e non detecta a mentira: un
ficheiro pode ser perfectamente coherente e estar equivocado enteiro.

Isto vai fóra. Colle unha mostra do que servimos, **volve preguntarlle ao
servidor de onde saíu** e compara. É lento e fai peticións reais, así que
non corre en cada construción: corre cando alguén queira saber se o que hai
na pantalla segue sendo certo.

## Que se compara

Dúas cousas distintas, e a segunda é a que importa:

**O reconto.** Cantos elementos di a fonte que ten hoxe fronte a cantos
temos nós. Unha diferenza non é sempre un erro (as fontes medran), pero unha
diferenza grande ou á baixa si o é.

**O rexistro.** Colle N elementos ao chou dos que servimos, pídeos pola súa
clave e compara campo a campo o que publicamos. Isto é o que atopa que
levabamos mal un nome, unha data ou unha coordenada.

## O que non se pode contrastar, e dise

Hai fontes que non se poden volver preguntar por elemento: un CSV que se
descarga enteiro, un índice en papel, unha colleita manual. Márcanse como
non contrastables e queda escrito por que, porque unha lista de fontes
comprobadas na que faltan as difíciles é peor ca non ter lista.
"""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
MOSTRA = 8
SEMENTE = 20260804


def _carga(nome: str):
    f = WEB / nome
    if not f.exists():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return None


# ── ArcGIS do IDEG: a maioría das capas ─────────────────────────────────

def _arcgis_conta(c: httpx.Client, url: str, onde: str = "1=1") -> int | None:
    r = c.get(f"{url}/query", params={"where": onde, "returnCountOnly": "true",
                                      "f": "json"})
    if r.status_code != 200:
        return None
    try:
        return r.json().get("count")
    except ValueError:
        return None


def _arcgis_un(c: httpx.Client, url: str, campo: str, valor: str,
               campos: str) -> dict | None:
    """Un rexistro pola súa clave, tal e como o ten a fonte hoxe.

    Próbase entrecomiñado e sen entrecomiñar, porque decidilo polo aspecto
    do valor non funciona: o `ID` das concentracións é un campo de texto e
    son todo díxitos («150011310»), así que a heurística de «se son números
    non se entrecomiña» fallaba as oito de oito.
    """
    for quen in (f"{campo}='{valor}'", f"{campo}={valor}"):
        r = c.get(f"{url}/query", params={
            "where": quen, "outFields": campos, "returnGeometry": "false",
            "f": "json"})
        if r.status_code != 200:
            continue
        try:
            d = r.json()
        except ValueError:
            continue
        if d.get("error"):
            continue
        fs = d.get("features") or []
        if fs:
            return fs[0].get("attributes")
    return None


CAPAS_ARCGIS = [
    {
        "nome": "Montes veciñais en man común",
        "url": "https://ideg.xunta.gal/servizos/rest/services/PBA/"
               "Afeccions_MontesVecinais/MapServer/7",
        "noso": "montes-resumo.json", "campo_conta": "total.n",
        # Polo identificador e non polo nome: hai 186 nomes repetidos e tres
        # montes chámanse MEDA. A primeira versión disto acusou un desacordo
        # que non existía porque preguntaba polo nome e o servidor devolvía
        # outro monte.
        "clave": "IDMONTE", "id": "id",
        "campos": "IDMONTE,NOMEMONTE,SUPERFICIE,NOMEPERTEN",
        "mostrar": lambda v: (v.get("NOMEMONTE"), round(float(v.get("SUPERFICIE") or 0), 1)),
    },
    {
        "nome": "Concentracións parcelarias",
        "url": "https://ideg.xunta.gal/servizos/rest/services/PBA/"
               "Afeccions_ConcentracionsParcelarias/MapServer/1",
        "noso": "concentracion-resumo.json", "campo_conta": "total.n",
        "clave": "ID", "id": "id", "campos": "ID,ZONA,PARCS,FINCAS,NSUPF",
        "mostrar": lambda v: (v.get("ZONA"), v.get("PARCS"), v.get("FINCAS")),
    },
    # ── só reconto: capas sen clave estable no que servimos ──────────────
    {
        "nome": "Árbores senlleiras",
        "url": "https://ideg.xunta.gal/servizos/rest/services/"
               "DistribucionEspecies/Biodiversidade/MapServer/0",
        "noso": None, "capa_local": "senlleiras.geojson",
        "clave": None, "campos": "*", "mostrar": None,
        # A capa 0 son as árbores e a 1 as formacións, e nós servimos as dúas
        # xuntas: o reconto compárase coa suma.
        "mais_capas": ["https://ideg.xunta.gal/servizos/rest/services/"
                       "DistribucionEspecies/Biodiversidade/MapServer/1"],
    },
    {
        "nome": "Patrimonio catalogado",
        "url": "https://ideg.xunta.gal/servizos/rest/services/PBA/"
               "Afeccions_PatrimonioCultural/MapServer/11",
        "noso": "patrimonio.json", "campo_conta": "total",
        "clave": None, "campos": "*", "mostrar": None,
    },
    {
        "nome": "Aeroxeradores que xiran",
        "url": "https://ideg.xunta.gal/servizos/rest/services/"
               "RecursosEnerxeticos/enerxia_eolica_v2/MapServer/4",
        "noso": None, "capa_local": None, "conta_atlas": "eolico",
        "clave": None, "campos": "*", "mostrar": None,
        # A capa da fonte non conta aeroxeradores: conta infraestruturas, e
        # aí van tamén as torres de medición e as subestacións. Fíltrase por
        # `INFRAEST='AEROXERADOR'`, que é o que a xente entende por muíño.
        "filtro": "INFRAEST='AEROXERADOR'",
        "por_que": "a capa inclúe torres de medición e subestacións",
    },
    {
        "nome": "Eólicos en tramitación",
        "url": "https://ideg.xunta.gal/servizos/rest/services/"
               "RecursosEnerxeticos/enerxia_eolica_v2/MapServer/1",
        "noso": None, "capa_local": None, "conta_atlas": "eolico_tram",
        "clave": None, "campos": "*", "mostrar": None,
        "filtro": "INFRAEST='AEROXERADOR'",
        "por_que": "a capa inclúe torres de medición e subestacións",
    },
    {
        "nome": "Sendas oficiais",
        "url": "https://ideg.xunta.gal/servizos/rest/services/sendas/"
               "sendas/MapServer/0",
        "noso": "atlas/sendas.json", "campo_conta": "n",
        "clave": None, "campos": "*", "mostrar": None,
    },
    {
        "nome": "Concellos",
        "url": "https://ideg.xunta.gal/servizos/rest/services/"
               "LimitesAdministrativos/LimitesAdministrativos/MapServer/12",
        "noso": None, "capa_local": "concellos.geojson",
        "clave": None, "campos": "*", "mostrar": None,
    },
    {
        "nome": "Parroquias",
        "url": "https://ideg.xunta.gal/servizos/rest/services/"
               "LimitesAdministrativos/LimitesAdministrativos/MapServer/18",
        "noso": None, "capa_local": None, "conta_cifras": "parroquias",
        "clave": None, "campos": "*", "mostrar": None,
    },
    {
        "nome": "Entidades de poboación",
        "url": "https://ideg.xunta.gal/servizos/rest/services/PBA/"
               "EntidadesPoboacion_PBA/MapServer/0",
        "noso": None, "capa_local": None, "conta_cifras": "entidades",
        "clave": None, "campos": "*", "mostrar": None,
    },
]


# ── as fontes que non son ArcGIS, cada unha co seu xeito ────────────────

def _wikidata(c: httpx.Client) -> tuple[int | None, list[str]]:
    """Cantas persoas nadas nun concello galego ten Wikidata hoxe."""
    q = ("SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { "
         "?p wdt:P19 ?lugar . ?lugar wdt:P131* ?c . "
         "?c wdt:P31 wd:Q2074737 . }")
    r = c.get("https://query.wikidata.org/sparql",
              params={"query": q, "format": "json"},
              headers={"Accept": "application/sparql-results+json"})
    if r.status_code != 200:
        return None, ["Wikidata non respondeu"]
    try:
        b = r.json()["results"]["bindings"]
        return int(b[0]["n"]["value"]), []
    except (ValueError, KeyError, IndexError):
        return None, ["Wikidata devolveu algo que non se entende"]


def _gbif(c: httpx.Client) -> int | None:
    """Observacións en Galicia. `gadmGid ESP.12_1` é a comunidade."""
    r = c.get("https://api.gbif.org/v1/occurrence/search",
              params={"gadmGid": "ESP.12_1", "limit": 0})
    if r.status_code != 200:
        return None
    try:
        return r.json().get("count")
    except ValueError:
        return None


def _persoa_wikidata(c: httpx.Client, qid: str) -> dict | None:
    r = c.get("https://www.wikidata.org/w/api.php", params={
        "action": "wbgetentities", "ids": qid, "props": "labels|claims",
        "languages": "gl|es|en", "format": "json"})
    if r.status_code != 200:
        return None
    try:
        e = r.json().get("entities", {}).get(qid)
    except ValueError:
        return None
    if not e or "missing" in e:
        return None
    def ano(prop):
        for cl in e.get("claims", {}).get(prop, []):
            v = cl.get("mainsnak", {}).get("datavalue", {}).get("value", {})
            if isinstance(v, dict) and v.get("time"):
                if int(v.get("precision") or 0) < 9:
                    return None
                cru = v["time"].lstrip("+")
                try:
                    return -int(cru[1:5]) if cru.startswith("-") else int(cru[:4])
                except ValueError:
                    return None
        return None
    et = e.get("labels", {})
    return {"n": (et.get("gl") or et.get("es") or et.get("en") or {}).get("value"),
            "nac": ano("P569"), "mor": ano("P570")}


def _censo_ine(c: httpx.Client, ine: str) -> dict | None:
    """A serie censal dun concello, analizada de novo desde a páxina do INE.

    Isto é o contraste que máis importa de todos. O analizador dos censos
    tivo dous erros gordos: a expresión que buscaba os anos casaba con
    valores de fogares (Abegondo publicaba 29 anos, dez inventados) e as
    columnas repetidas dos concellos con alteración municipal corrían a
    serie enteira (Santiago publicaba 90.188 habitantes en 2021 cando o real
    son 97.798).

    Os dous arranxáronse. Isto comproba que seguen arranxados, e faino
    baixando a páxina outra vez e volvendo analizala, non lendo o bronce.
    """
    sys.path.insert(0, str(RAIZ / "packages" / "ingest"))
    from arquivo_nos_ingest.censos import parsear  # noqa: PLC0415

    r = c.get("https://www.ine.es/intercensal/intercensal.do",
              params={"search": "3", "codigoProvincia": ine[:2],
                      "codigoMunicipio": ine[2:]})
    if r.status_code != 200:
        return None
    return parsear(r.content.decode("utf-8", errors="replace"), ine)


def _por_ruta(d, ruta: str):
    for p in ruta.split("."):
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rnd = random.Random(SEMENTE)
    fallos: list[str] = []
    avisos: list[str] = []
    ok: list[str] = []

    with httpx.Client(timeout=90.0, headers={"User-Agent": UA},
                      follow_redirects=True) as c:

        print("── recontos: o que di a fonte hoxe fronte ao que servimos ──\n")
        for cfg in CAPAS_ARCGIS:
            # Se filtramos a propósito, compárase contra o mesmo filtro. Un
            # desacordo que teña unha razón escrita non é un desacordo; o que
            # non pode haber é un desacordo sen razón.
            n_fonte = _arcgis_conta(c, cfg["url"], cfg.get("filtro", "1=1"))
            if n_fonte is None:
                avisos.append(f"{cfg['nome']}: a fonte non respondeu ao reconto")
                print(f"  {cfg['nome']:<34} a fonte non responde")
                continue
            for extra in (cfg.get("mais_capas") or []):
                n2 = _arcgis_conta(c, extra)
                if n2:
                    n_fonte += n2
                time.sleep(0.4)
            if cfg.get("noso"):
                d = _carga(cfg["noso"])
                n_noso = _por_ruta(d, cfg["campo_conta"]) if d else None
            elif cfg.get("conta_cifras"):
                d = _carga("cifras.json")
                n_noso = (d or {}).get(cfg["conta_cifras"])
            elif cfg.get("conta_atlas"):
                d = _carga("atlas/conta.json")
                n_noso = (d or {}).get("capas", {}).get(cfg["conta_atlas"])
            else:
                d = _carga(cfg["capa_local"])
                n_noso = len(d.get("features", [])) if d else None
            if n_noso is None:
                avisos.append(f"{cfg['nome']}: non temos ese ficheiro")
                continue
            marca = "ok" if n_noso == n_fonte else (
                "MENOS" if n_noso < n_fonte else "MÁIS")
            nota = f"   (filtrado: {cfg['por_que']})" if cfg.get("filtro") else ""
            print(f"  {cfg['nome']:<34} fonte {n_fonte:>7,}   "
                  f"noso {n_noso:>7,}   {marca}{nota}")
            if n_noso != n_fonte:
                dif = abs(n_noso - n_fonte) / max(1, n_fonte)
                (fallos if dif > 0.02 else avisos).append(
                    f"{cfg['nome']}: a fonte ten {n_fonte:,} e nós {n_noso:,} "
                    f"({dif:.1%} de diferenza)")
            else:
                ok.append(cfg["nome"])
            time.sleep(0.5)

        print("\n── rexistros: unha mostra ao chou, pedida de novo ──\n")
        for cfg in CAPAS_ARCGIS:
            if not cfg.get("clave") or not cfg.get("noso"):
                continue
            d = _carga(cfg["noso"])
            if not d:
                continue
            pc = d.get("por_concello") or {}
            todos = []
            for ine, v in pc.items():
                for x in (v.get("montes") or v.get("zonas") or []):
                    todos.append((ine, x))
            if not todos:
                continue
            probas = rnd.sample(todos, min(MOSTRA, len(todos)))
            iguais = distintos = sen_atopar = 0
            for ine, x in probas:
                chave = x.get(cfg.get("id") or "n")
                if not chave:
                    sen_atopar += 1
                    continue
                orixe = _arcgis_un(c, cfg["url"], cfg["clave"], chave,
                                   cfg["campos"])
                time.sleep(0.4)
                if orixe is None:
                    sen_atopar += 1
                    continue
                # compárase o que publicamos, non todo
                if cfg["nome"].startswith("Montes"):
                    igual = (round(float(orixe.get("SUPERFICIE") or 0), 1)
                             == round(float(x.get("ha") or 0), 1))
                else:
                    igual = (orixe.get("PARCS") == x.get("parcs")
                             and orixe.get("FINCAS") == x.get("fincas"))
                if igual:
                    iguais += 1
                else:
                    distintos += 1
                    fallos.append(
                        f"{cfg['nome']}: «{x['n']}» (id {chave}) publicamos "
                        f"{cfg['mostrar']({'NOMEMONTE': x.get('n'), 'SUPERFICIE': x.get('ha'), 'ZONA': x.get('n'), 'PARCS': x.get('parcs'), 'FINCAS': x.get('fincas')})} "
                        f"e a fonte di {cfg['mostrar'](orixe)}")
            print(f"  {cfg['nome']:<34} {iguais} iguais · {distintos} distintos "
                  f"· {sen_atopar} non se atoparon pola clave")
            if sen_atopar:
                avisos.append(f"{cfg['nome']}: {sen_atopar} de {len(probas)} "
                              f"non se atoparon buscando polo nome (pode ser "
                              f"que o nome non sexa clave única)")

        # ── as persoas, unha a unha contra Wikidata ─────────────────────
        print()
        print("── persoas: unha mostra pedida de novo a Wikidata ──")
        print()
        import glob
        todas = []
        for f in sorted(glob.glob(str(WEB / "persoas" / "*.json")))[:80]:
            try:
                for x in json.loads(Path(f).read_text(encoding="utf-8")):
                    if x.get("q"):
                        todas.append(x)
            except (ValueError, OSError):
                continue
        if todas:
            probas = rnd.sample(todas, min(MOSTRA, len(todas)))
            iguais = distintos = 0
            for x in probas:
                o = _persoa_wikidata(c, x["q"])
                time.sleep(0.3)
                if o is None:
                    avisos.append(f"Wikidata: {x['q']} xa non existe ou non responde")
                    continue
                if o["nac"] == x.get("nac") and o["mor"] == x.get("mor"):
                    iguais += 1
                else:
                    distintos += 1
                    fallos.append(
                        f"Persoas: {x.get('n')} ({x['q']}) publicamos "
                        f"{x.get('nac')}-{x.get('mor')} e Wikidata di "
                        f"{o['nac']}-{o['mor']}")
            print(f"  {'Datas de nacemento e morte':<34} {iguais} iguais · "
                  f"{distintos} distintas")

        # ── os censos, baixados e analizados de novo ────────────────────
        print()
        print("── censos: a páxina do INE, baixada e analizada outra vez ──")
        print()
        censos = _carga("censos.json") or {}
        series = censos.get("series") or {}
        # Escóllense os que máis dor deron: dous grandes, dous con alteración
        # municipal e dous ao chou.
        probas = ["15078", "36057", "15001", "27028"]
        probas += rnd.sample([k for k in series if k not in probas], 2)
        iguais = distintos = 0
        for ine in probas:
            noso = series.get(ine)
            orixe = _censo_ine(c, ine)
            time.sleep(0.6)
            if not noso or not orixe:
                avisos.append(f"Censos: {ine} non se puido comparar")
                continue
            mesmo_anos = list(noso.get("anos") or []) == list(orixe.get("anos") or [])
            mesmo_der = list(noso.get("dereito") or []) == list(orixe.get("dereito") or [])
            if mesmo_anos and mesmo_der:
                iguais += 1
            else:
                distintos += 1
                fallos.append(
                    f"Censos {ine}: publicamos {len(noso.get('anos') or [])} anos "
                    f"e a páxina do INE dá {len(orixe.get('anos') or [])}"
                    + ("" if mesmo_anos else "; os anos non coinciden")
                    + ("" if mesmo_der else "; a serie de dereito non coincide"))
        print(f"  {'Serie censal desde 1842':<34} {iguais} iguais · "
              f"{distintos} distintas   (de {len(probas)} concellos)")

        # ── GBIF: cantas observacións di ter en Galicia ─────────────────
        n_gbif = _gbif(c)
        n_noso = (_carga("cifras.json") or {}).get("observacions_natureza")
        if n_gbif and n_noso:
            dif = abs(n_gbif - n_noso) / n_gbif
            print(f"  {'Observacións de natureza (GBIF)':<34} "
                  f"fonte {n_gbif:>10,}   noso {n_noso:>10,}   "
                  f"{dif:.1%} de diferenza")
            # O GBIF medra todos os días: unha diferenza á alza é normal.
            if n_noso > n_gbif * 1.01:
                fallos.append(f"GBIF: publicamos {n_noso:,} e a fonte ten "
                              f"{n_gbif:,}, que é MENOS")
            elif dif > 0.15:
                avisos.append(f"GBIF: a fonte medrou ata {n_gbif:,} e nós "
                              f"seguimos en {n_noso:,} ({dif:.0%} vello)")

    print()
    if avisos:
        print(f"  avisos ({len(avisos)}):")
        for a in avisos:
            print(f"      · {a}")
    if fallos:
        print(f"\n  ✗ {len(fallos)} desacordos coa fonte:")
        for x in fallos[:12]:
            print(f"      {x}")
        return 1
    print(f"\n  ✓ o que publicamos é o que a fonte di ({len(ok)} capas iguais)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
