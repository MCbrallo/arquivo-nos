"""
Unha frase por lugar: a cousa máis rara e certa que se pode dicir del.

Trescentos trece concellos ábrense hoxe exactamente igual. Portomarín, que
foi trasladado pedra a pedra cando o encoro de Belesar cubriu a vila vella,
ábrese coa mesma cabeceira ca calquera outro. Iso non é neutralidade: é
desaproveitar o dato.

## A rareza cóntase, non se decide

O plan de xullo propoñía unha lista de regras ordenadas a man por
prioridade. Aquí non se fai así, e a razón é a mesma de sempre neste
proxecto: **unha orde escrita a man envellece coa fonte e ninguén se
decata.**

O que se fai é medir. Cada regra míraas as 313 fichas e conta **en cantos
concellos se cumpre**. Se se cumpre en trescentos, non distingue nada e vai
ao final. Se se cumpre en dezasete, ese é o dato que fai único a ese lugar
e vai primeiro. A orde recalcúlase en cada construción, así que o día que
entre unha fonte nova a orde recolócase soa.

E cando dous concellos empatan na mesma regra, decide o que sexa máis
extremo dentro dela: máis aldeas baixo a auga, máis antigo o documento,
máis alta a porcentaxe de monte comunal.

## Ningunha frase se inventa

Cada destaque leva `regra`, o valor que o disparou e a fonte, e a frase
compóñese cos mesmos formadores ca o resto da páxina. Se un dato falta, non
hai destaque: non se rebaixa a regra ata que dea algo.

Escribe `apps/web/public/datos/destaques.json`.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# O ano dentro do título dunha lámina: «Ria de Ferrol no atlas de Pedro
# Teixeira (1634).jpg». Non hai campo de data nesa fonte.
#
# Vai aquí arriba e non dentro da regra por unha razón que custou vinte
# minutos: escribíase alí con `\b` ao redor e o carácter chegou ao ficheiro
# convertido nun RETROCESO real (0x08). A expresión buscaba
# `\x08(1[5-9]\d\d)\x08`, que non casa nunca, e a regra daba cero casos
# parecendo que non había datos. Había vinte e cinco.
ANO_EN_TITULO = re.compile(r"\b(1[5-9]\d\d)\b")

# O nomenclátor garda os artigos ao final para poder ordenar alfabeticamente:
# «Apeadeiro de Orosa, O», «Costa, A». Nunha frase iso non se pode soltar tal
# cal, e non é un capricho de estilo: «Unha chámase Aciveiral, O» lese como se
# o nome levase unha coma.
ARTIGO_AO_FINAL = re.compile(r"^(.*), (O|A|Os|As)$")


def dereito(nome: str) -> str:
    """«Costa, A» pasa a «A Costa». O que non leva artigo queda igual."""
    m = ARTIGO_AO_FINAL.match((nome or "").strip())
    return f"{m.group(2)} {m.group(1)}" if m else (nome or "").strip()


def poucos(quen: str, tope: int = 2) -> str:
    """Os informantes veñen unidos por «e» e poden ser oito.

    «contado por Graña, Ramona e López Graña, Consuelo e López Graña,
    Victoria e López, Nila e Rivas, Domitila e...» non é unha frase: é unha
    lista de asistencia. Dise quen abre e cantos máis foron.
    """
    partes = [p.strip() for p in (quen or "").split(" e ") if p.strip()]
    if len(partes) <= tope:
        return " e ".join(partes)
    resto = len(partes) - tope
    return (" e ".join(partes[:tope])
            + (f" e outra persoa" if resto == 1 else f" e outras {resto} persoas"))

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()


# Todo o que se le. Escríbese aquí e non nas chamadas por unha razón que
# custou unha hora: a primeira versión chamaba `ler("gastronomia")` sen a
# extensión, o ficheiro non existía con ese nome, e `ler` devolvía o valor
# por defecto **en silencio**. As regras corrían sobre dicionarios baleiros
# e o resultado era cero destaques sen unha soa queixa.
#
# Un dato que falta ten que berrar. Se algún destes ficheiros non está, é
# que a cadea correu mal, e seguir daría unha resposta mansa e falsa.
FONTES = {
    "indice": "indice.json",
    "encoros": "encoros-aldeas.json",
    "gastro": "gastronomia.json",
    "oral": "oral.json",
    "montes": "montes-resumo.json",
    "concentra": "concentracion-resumo.json",
    "baleiras": "aldeas-baleiras.json",
    "estado": "estado-patrimonio.json",
    "gazeta": "gazeta.json",
    "persoas": "persoas-resumo.json",
    "mapas": "mapas-concello.json",
}


def ler(nome: str, obrigatorio: bool = True):
    r = WEB / nome
    if not r.exists():
        if obrigatorio:
            raise SystemExit(f"  x falta {nome}: a cadea non correu enteira")
        return None
    return json.loads(r.read_text(encoding="utf-8"))


def pc(d, defecto=None):
    return (d or {}).get("por_concello") or (defecto if defecto is not None else {})


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    indice = ler(FONTES["indice"])
    concellos = {e["ine"]: e["n"] for e in indice if e.get("tipo") == "concello"}
    if not concellos:
        print("  x non hai indice.json")
        return 1

    encoros = pc(ler(FONTES["encoros"]))
    gastro = pc(ler(FONTES["gastro"]))
    oral = pc(ler(FONTES["oral"]))
    montes = pc(ler(FONTES["montes"]))
    concentra = pc(ler(FONTES["concentra"]))
    baleiras = pc(ler(FONTES["baleiras"]))
    estado = pc(ler(FONTES["estado"]))
    gazeta = pc(ler(FONTES["gazeta"]))
    persoas = pc(ler(FONTES["persoas"]))
    mapas = pc(ler(FONTES["mapas"]))

    # Os ficheiros por concello, unha soa lectura. Aquí viven as datas que
    # os resumos non traen: o ano de nacemento e o da Gazeta.
    detalle: dict[str, dict] = {}
    for ine in concellos:
        r = WEB / f"detalle/{ine}.json"
        if r.exists():
            try:
                detalle[ine] = json.loads(r.read_text(encoding="utf-8"))
            except ValueError:
                pass

    # Superficie de cada concello, para poder dicir «a metade deste concello
    # é monte de todos». Sen ela esa regra non se pode afirmar e non existe.
    superficies: dict[str, float] = {}
    cc = ler("concellos.geojson")
    if cc:
        try:
            from shapely.geometry import shape
            for f in cc["features"]:
                ine = f["properties"].get("ine")
                if not ine:
                    continue
                # Área en graos cadrados, convertida a hectáreas cunha
                # aproximación cilíndrica. Non se busca precisión catastral:
                # búscase saber se pasa da metade ou non.
                import math
                xeo = shape(f["geometry"])
                lat = xeo.centroid.y
                superficies[ine] = (xeo.area * (111_320 ** 2)
                                    * math.cos(math.radians(lat)) / 10_000)
        except ImportError:
            pass

    # ── As regras ─────────────────────────────────────────────────────────
    #
    # Cada unha devolve, para un concello, ou ben None ou ben unha tupla
    # (frase, forza), onde `forza` só desempata dentro da mesma regra.

    def r_asolagadas(ine):
        """As aldeas son do ENCORO, non do concello.

        A primeira versión dicía «14 aldeas deste concello dormen baixo o
        encoro Belesar» en seis concellos distintos. **Era falso nos seis.**
        Esas catorce están repartidas entre todos os que o encoro toca, e a
        mesma lista aparece na ficha de cada un porque describe o encoro.

        Dise o que se sabe: cantas cubriu o encoro, e que este concello é un
        dos que toca. Perde algo de forza e gana ser certo.
        """
        z = encoros.get(ine) or []
        con = [e for e in z if e.get("aldeas")]
        if not con:
            return None
        e = max(con, key=lambda x: len(x["aldeas"]))
        n = len(e["aldeas"])
        return ((f"O encoro {e['n']}, que chega ata aquí, cubriu "
                 f"{'unha aldea' if n == 1 else f'{n} aldeas'}"
                 + (f" en {e['ano']}." if e.get("ano") else ".")
                 + f" Unha chamábase {e['aldeas'][0]}."), n)

    def r_monte_comunal(ine):
        m = montes.get(ine)
        s = superficies.get(ine)
        if not m or not s or not m.get("ha"):
            return None
        p = m["ha"] / s
        if p < 0.30:
            return None
        return (f"Case {'a metade' if p >= 0.45 else 'un terzo'} deste "
                f"concello é monte veciñal en man común: "
                f"{m['ha']:,.0f} hectáreas que non son de ninguén en "
                f"particular.".replace(",", "."), p)

    def r_parcelas(ine):
        z = concentra.get(ine)
        if not z:
            return None
        antes = sum((x.get("parcs") or 0) for x in (z.get("zonas") or []))
        despois = sum((x.get("fincas") or 0) for x in (z.get("zonas") or []))
        if antes < 5000 or despois <= 0 or antes <= despois:
            return None
        return (f"A concentración parcelaria converteu aquí "
                f"{antes:,} parcelas en {despois:,} fincas."
                .replace(",", "."), antes / max(1, despois))

    def r_oral_antiga(ine):
        o = oral.get(ine)
        pezas = (o or {}).get("pezas") or []
        con_data = [p for p in pezas if str(p.get("data") or "")[:4].isdigit()]
        if not con_data:
            return None
        p = min(con_data, key=lambda x: str(x["data"])[:4])
        ano = str(p["data"])[:4]
        quen = p.get("inf")
        return (f"Aquí gravouse «{p['t']}» en {ano}"
                + (f", contado por {poucos(quen)}." if quen else "."),
                -int(ano))

    def r_aldeas_baleiras(ine):
        b = baleiras.get(ine)
        if not b or not b.get("n") or not b.get("nomes"):
            return None
        n, de = b["n"], b.get("de") or 0
        if de and n / de < 0.10:
            return None
        return ((f"{'Unha das' if n == 1 else f'{n} das'} {de} aldeas deste "
                 f"concello xa non {'ten' if n == 1 else 'teñen'} a ninguén. "
                 f"{'Chámase' if n == 1 else 'Unha chámase'} "
                 f"{dereito(b['nomes'][0])}."), n / max(1, de))

    def r_en_risco(ine):
        e = estado.get(ine)
        if not e or e.get("risco", 0) < 8:
            return None
        return (f"{e['risco']} cousas deste concello están en mal ou moi mal "
                f"estado, segundo quen foi vela.", e["risco"])

    def r_persoa_antiga(ine):
        """O ano de nacemento non está no resumo: está no detalle.

        `persoas-resumo.json` dá só un número por concello. As datas veñen
        no ficheiro por concello, no subtítulo, como «1777 a 1832».
        """
        itens = (detalle.get(ine, {}).get("per") or {}).get("itens") or []
        anos = []
        for x in itens:
            s = str(x.get("s") or "")
            if len(s) >= 4 and s[:4].isdigit():
                anos.append((int(s[:4]), x.get("t")))
        if not anos:
            return None
        ano, quen = min(anos)
        if ano > 1500:
            return None
        return (f"{quen or 'Alguén'} naceu aquí no ano {ano}.", -ano)

    def r_gazeta_vella(ine):
        """A data vén como «10/04/1839» no subtítulo do detalle.

        E respéctase `sen_reconto`: nos vinte e dous concellos onde o nome
        é tamén palabra corrente, a busca non conta o que di contar e non se
        pode presumir de antigüidade.
        """
        g = detalle.get(ine, {}).get("gaz") or {}
        if g.get("sen_reconto"):
            return None
        anos = []
        for x in (g.get("itens") or []):
            s = str(x.get("s") or "")
            if len(s) >= 10 and s[-4:].isdigit():
                anos.append(int(s[-4:]))
        if not anos or min(anos) >= 1800:
            return None
        return (f"Este concello xa aparece na Gazeta de Madrid en "
                f"{min(anos)}.", -min(anos))

    def r_denominacion(ine):
        """`n` é o nome da denominación e `p` é o produto.

        A primeira versión lía `p` coma se fose unha subzona e escribía «San
        Simón da Costa, subzona queixo». Non hai subzona ningunha: é o
        queixo San Simón da Costa. Un campo mal lido non dá un erro, dá unha
        frase que parece certa.
        """
        gs = [x for x in (gastro.get(ine) or []) if x.get("n")]
        if not gs:
            return None
        x = gs[0]
        que = f"{x['p']} {x['n']}" if x.get("p") else x["n"]
        selo = x.get("t")
        return (f"O que aquí se produce ten nome propio: {que}"
                + (f", con selo {selo}." if selo else "."), len(gs))

    def r_mapa_vello(ine):
        """O ano non é un campo: vai dentro do título da lámina.

        «Apeadoiro de Aranga na Carta Xeométrica de Galiza de 1917.png». Non
        hai campo de data, así que se busca un ano de catro cifras no rango
        que ten sentido para unha lámina, e nada máis: se non aparece, non
        hai destaque. Non se adiviña do nome do ficheiro.
        """
        anos = []
        for m in (mapas.get(ine) or []):
            for a in ANO_EN_TITULO.findall(str(m.get("t") or "")):
                anos.append(int(a))
        if not anos or min(anos) > 1900:
            return None
        return (f"Este territorio xa estaba debuxado nunha lámina de "
                f"{min(anos)}.", -min(anos))

    REGRAS = [
        ("asolagadas", r_asolagadas),
        ("monte_comunal", r_monte_comunal),
        ("parcelas", r_parcelas),
        ("oral_antiga", r_oral_antiga),
        ("persoa_antiga", r_persoa_antiga),
        ("mapa_vello", r_mapa_vello),
        ("gazeta_vella", r_gazeta_vella),
        ("denominacion", r_denominacion),
        ("aldeas_baleiras", r_aldeas_baleiras),
        ("en_risco", r_en_risco),
    ]

    # ── Primeiro pase: canto de rara é cada regra ──────────────────────────
    saidas: dict[str, dict[str, tuple]] = {}
    cantos: dict[str, int] = {}
    # Unha regra que peta NON pode parecerse a unha que non se cumpre.
    #
    # A primeira versión tragaba a excepción e poñía `None`, así que unha
    # regra rota daba «cúmprese en 0 concellos», exactamente igual ca unha
    # regra que non atopa nada. Estiven a mirar por que `mapa_vello` non
    # daba resultados cando o que pasaba era que estaba a lanzar.
    rotas: dict[str, str] = {}
    for nome, fn in REGRAS:
        n = 0
        for ine in concellos:
            try:
                v = fn(ine)
            except Exception as e:
                rotas.setdefault(nome, f"{e.__class__.__name__}: {e}")
                continue
            if v:
                saidas.setdefault(ine, {})[nome] = v
                n += 1
        cantos[nome] = n

    # A orde sae da conta, non dunha lista escrita a man. Menos concellos
    # cumpren unha regra, máis distingue a quen a cumpre.
    orde = sorted((n for n, _ in REGRAS if cantos[n]), key=lambda n: cantos[n])

    destaques: dict[str, dict] = {}
    for ine in concellos:
        meu = saidas.get(ine)
        if not meu:
            continue
        for regra in orde:
            if regra in meu:
                frase, forza = meu[regra]
                destaques[ine] = {"regra": regra, "frase": frase,
                                  "forza": round(float(forza), 4)}
                break

    # ── O lugar do día: determinista, o mesmo para todo o mundo ───────────
    #
    # Non se sortea no navegador: sortearíase distinto para cada quen e non
    # se podería falar del. Ordénase por rareza e déixase a lista; a
    # interface colle o de hoxe coa data, e todos ven o mesmo.
    candidatos = sorted(
        destaques,
        key=lambda i: (orde.index(destaques[i]["regra"]), -destaques[i]["forza"]))

    saida = {
        "actualizado": "2026-08-04",
        "nota": "Unha frase por lugar: a cousa máis rara que se pode dicir "
                "del con dato. A orde das regras non está escrita a man: "
                "calcúlase contando en cantos concellos se cumpre cada unha, "
                "así que canto menos común é un feito, máis manda.",
        "regras": [{"regra": n, "concellos": cantos[n],
                    "posto": orde.index(n) + 1 if n in orde else None}
                   for n, _ in REGRAS],
        "orde": orde,
        "con_destaque": len(destaques),
        "sen_destaque": len(concellos) - len(destaques),
        "roleta": candidatos,
        "por_concello": destaques,
    }
    (WEB / "destaques.json").write_text(
        json.dumps(saida, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"  {len(destaques)} concellos cun destaque · "
          f"{len(concellos) - len(destaques)} sen el")
    print("\n  as regras, ordenadas pola conta e non pola man:")
    for i, n in enumerate(orde):
        print(f"      {i + 1}. {n:<18} cúmprese en {cantos[n]:>3} concellos")
    sen_posto = [n for n, _ in REGRAS if n not in orde and n not in rotas]
    if sen_posto:
        print(f"      (sen ningún caso: {', '.join(sen_posto)})")
    if rotas:
        print(f"\n  x {len(rotas)} regras lanzaron e non se poden crer:")
        for n, e in rotas.items():
            print(f"      {n}: {e}")
        return 1
    print("\n  mostra:")
    for ine in candidatos[:6]:
        print(f"      {concellos[ine]:<26} {destaques[ine]['frase'][:76]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
