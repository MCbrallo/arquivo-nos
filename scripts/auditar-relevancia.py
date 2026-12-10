"""
O que leva o nome do concello sen falar del.

Tres das fontes non buscan por coordenada: buscan por **nome**. E hai
concellos galegos que se chaman como unha palabra corrente en castelán.

    Ordes      →  «Ordenes»,  que é tamén «órdenes»
    A Guarda   →  «Guardia»,  que é tamén a garda
    A Veiga    →  «Vega»,     que é tamén a veiga de calquera sitio
    O Bolo     →  «Bollo»
    Xove       →  «Jové»

Ordes publicaba **27.805 mencións na Gazeta de Madrid**, e o que se serve
debaixo dese número son noticias de Bruxelas de 1677 sobre as tropas do
duque de Villahermosa. A Guarda publicaba 10.923, e son os rexementos da
Guardia Francesa en París.

Isto xa estaba **marcado**: `marcar-ambiguos.py` poñía un aviso ao lado da
cifra. Un aviso non abonda cando o que hai debaixo non é dubidoso senón
directamente doutro sitio: **o que non fala do concello non se amosa na
ficha do concello**.

## Como se decide, fonte a fonte

Non hai unha regra para todas, porque cada fonte deixa un rastro distinto:

**A Gazeta de Madrid.** Título en castelán, sen máis contexto. Un documento
queda se o nome aparece cun marcador territorial diante (concello, xulgado,
partido, distrito, vila, parroquia, estación, porto, rexistro da
propiedade…) ou se o título nomea Galicia ou unha das súas provincias.
Todo o demais vai fóra.

**Europeana, tanto as pezas como os retratos.** Cada peza garda quen a
custodia. Se quen a garda é unha institución galega ou española, a peza fala
deste sitio; se é a Biblioteca Nacional de Austria, «Lugo» é Lugo di
Romagna. Isto non é unha heurística: é un dato que xa viña na resposta.

**O DOG non se toca.** É o boletín oficial de Galicia: unha mención do nome
está en Galicia por construción. O seu problema é outro, e xa está medido e
dito na propia tarxeta (`dog_organismo`): en Ferrol o 76 % das mencións son
o nome dentro dun organismo e non do lugar.

**As fontes con coordenada tampouco.** Patrimonio, BIC, árbores, museos,
lonxas, gravacións e natureza non se buscaron por nome: viñeron situadas.

## Cales son ambiguos, medido e non suposto

A primeira versión disto decidía pola mostra: se ningún dos tres ou cinco
documentos que gardamos falaba de Galicia, o nome era ambiguo. Estaba mal, e
víase: retiraba a cifra de **Tui**, de **Baiona** e de **Fisterra**, que non
teñen nada de ambiguo. O que pasaba é que os documentos que gardamos son os
**máis antigos**, e os máis antigos da Gazeta son crónica de corte de
Bruxelas e París, que nunca nomea un concello galego.

Así que se mide, en `ambiguidade-medida.py`, preguntándolle ao BOE: cantos
documentos conteñen o termo solto e cantos o conteñen precedido de «de». Un
topónimo garda entre o 60 e o 85 %; unha palabra corrente perde máis do 90.
**23 dos 122 termos son palabra corrente**, e Tui non está entre eles.

## E a cifra

Filtrar as pezas que temos non arranxa o reconto, porque o reconto sae da
busca enteira e nós só gardamos unha mostra. E afinar a consulta tampouco
chega: buscar «de Ordenes» baixa de 27.807 a 447, pero **o buscador do BOE
ignora os acentos**, así que eses 447 seguen sendo case todos «Ayudante de
órdenes de S.M.».

Non se pode contar. Así que non se conta: nos concellos cuxo nome é palabra
corrente **retírase a cifra** e dise por que, coa consulta gardada para quen
queira mirala. Unha cifra que non se pode defender non se publica cun aviso
ao lado: non se publica.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()

# ── o que ata un texto a este país ──────────────────────────────────────
MARCADOR = (
    r"(?:ayuntamiento|ayto|concello|municipio|villa|lugar|parroquia|feligres[íi]a|"
    r"juzgado|partido|distrito|t[ée]rmino|estaci[óo]n|puerto|carretera|ferrocarril|"
    r"registro de la propiedad|registrador de la propiedad|escuela|escuelas|"
    r"ayuntamiento constitucional|alcald[íi]a|p[áa]rroco|c[áa]rcel|cabildo|"
    r"jurisdicci[óo]n|coto|arciprestazgo|di[óo]cesis|obispado|ría|r[íi]o|monte)"
)
GALICIA = re.compile(
    r"\b(galicia|gallego|gallega|gallegos|gallegas|"
    r"coru[ñn]a|lugo|orense|ourense|pontevedra)\b", re.I)

# Quen custodia unha peza e é de aquí ou de España.
CASA_NOSA = re.compile(
    r"(galiciana|galicia|xunta|espa[ñn]|hispana|biblioteca nacional de espa|"
    r"ministerio de cultura|patrimonio|csic|universidade|universidad|"
    r"museo do pobo|deputaci[óo]n|diputaci[óo]n|concello|ayuntamiento|"
    r"arquivo|archivo|real academia)", re.I)


def sen_acentos(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t or "")
                   if unicodedata.category(c) != "Mn").lower()


def ata_ao_lugar(titulo: str, nomes: list[str]) -> bool:
    """Se este título fala do concello, e non doutra cousa co mesmo nome."""
    t = sen_acentos(titulo)
    if GALICIA.search(t):
        return True
    for n in nomes:
        nn = sen_acentos(n)
        if not nn:
            continue
        # o nome cun marcador territorial diante, a pouca distancia
        if re.search(MARCADOR + r"[^.;]{0,40}\b" + re.escape(nn) + r"\b", t):
            return True
        # ou o nome seguido dunha provincia entre parénteses
        if re.search(re.escape(nn) + r"\s*[(,]\s*(coru|lugo|orense|ouren|ponteve)", t):
            return True
    return False


def cargar_ambiguos() -> set[str]:
    """Os termos que a medición di que son tamén palabra corrente."""
    f = RAIZ / "data" / "ambiguidade-medida.json"
    if not f.exists():
        raise SystemExit(
            "  falta data/ambiguidade-medida.json. Corre antes "
            "`python scripts/ambiguidade-medida.py`, que pregunta ao BOE "
            "cales dos nomes son tamén palabra corrente.")
    return set(json.loads(f.read_text(encoding="utf-8"))["ambiguos"])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    nomes = {e["ine"]: e["n"] for e in idx if e.get("tipo") == "concello"}
    ambiguos = cargar_ambiguos()

    informe: list[str] = []
    fóra_gz = tocadas_gz = xa_feitos = 0
    retirados: list[tuple[str, int, int, int]] = []

    # ── 1. A Gazeta ──────────────────────────────────────────────────────
    for ine, nome in sorted(nomes.items()):
        f = WEB / f"gazeta/{ine}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        hist = d.get("historicos") or []
        termos = []
        for h in hist:
            x = re.sub(r",\s*(la|el|los|las)$", "", (h.get("termo") or "").strip(),
                       flags=re.I).strip()
            if x:
                termos.append(x)
        if not termos or not all(x in ambiguos for x in termos):
            continue          # o nome distínguese: non se toca nada
        if d.get("reconto_retirado"):
            # Xa auditado noutra execución. Cóntase á parte: se se suma aos
            # que non hai que tocar, o informe di «0 documentos alleos
            # retirados» e iso lese como «nada estaba mal», cando o que
            # quere dicir é «xa estaba feito». Pasoume: dei por bo o
            # filtro da Gazeta ao ver un cero que significaba o contrario.
            xa_feitos += 1
            continue

        antes = d.get("mais_antigas") or []
        queda = [x for x in antes if ata_ao_lugar(x.get("t") or "", termos)]
        n_busca = sum(h.get("n", 0) or 0 for h in hist)
        for h in hist:
            if "n" in h:
                h["n_busca"] = h.pop("n")
        d["mais_antigas"] = queda
        d["reconto_retirado"] = True
        d["termos_ambiguos"] = termos
        d["por_que"] = (
            f"O nome deste concello é tamén unha palabra corrente en castelán. "
            f"Medímolo contra o propio buscador do BOE: dos documentos que "
            f"conteñen «{termos[0]}», só unha pequena parte o levan precedido "
            f"de «de», que é como aparece sempre un topónimo. E nin buscando a "
            f"frase se separan, porque o buscador ignora os acentos. A cifra "
            f"da busca queda gardada como o que é, un resultado de busca, e "
            f"non se publica como mencións deste concello.")
        fóra_gz += len(antes) - len(queda)
        tocadas_gz += 1
        retirados.append((nome, n_busca, len(antes) - len(queda), len(antes)))
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")

    informe.append(f"  Gazeta: {tocadas_gz} concellos co nome ambiguo · "
                   f"{fóra_gz} documentos alleos retirados"
                   + (f" · {xa_feitos} xa auditados noutra execución"
                      if xa_feitos else ""))

    # ── 2. Europeana: quen a custodia NON abonda ─────────────────────────
    #
    # Esta proba estaba mal, e o erro era de razoamento e non de código:
    # preguntaba **de que país** é a peza cando o que hai que saber é **de
    # que concello**.
    #
    # «La Coruña. Santa Cruz. Castillo de Quiroga» custódiao Galiciana, que
    # é galega, así que pasaba o filtro e aterraba na ficha de Quiroga, que
    # está en Lugo a douscentos quilómetros. «Vigo. Mercado de la Laje»
    # aterraba en Laxe. «Vigo. Calle de Carral» aterraba en Carral.
    #
    # Medido nas 544 pezas servidas: **136 nomeaban outro concello ou outra
    # provincia (25 %) e 128 non nomeaban o seu (23 %)**. Case a metade.
    #
    # E o método de orixe é o mesmo que xa tumbou un bloque enteiro por
    # isto: `europeana.py` pide `title:"{nome}"`, é dicir, busca o nome do
    # concello dentro do título. ADR-0126 retirou a investigación publicada
    # porque o 84 % das coincidencias non nomeaba nin Galicia nin o
    # concello. A lección non chegou ao bloque de ao lado.
    #
    # Agora unha peza queda se, ademais de estar aquí:
    #
    #   · o título nomea o seu concello como palabra enteira, e
    #   · non nomea ningún outro concello galego nin outra provincia
    #
    # Non é unha heurística fina. É o que faría calquera lendo o título, e
    # é comprobable liña a liña por quen queira.
    nomes_c = {e["ine"]: e["n"] for e in
               json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
               if e["tipo"] == "concello"}
    PROV = {"15": ("a coruna", "la coruna", "coruna"), "27": ("lugo",),
            "32": ("ourense", "orense"), "36": ("pontevedra",)}

    def nomea(texto: str, nome: str) -> bool:
        """Como palabra enteira: «Foz» está dentro de «Fozara»."""
        return re.search(r"(?<!\w)" + re.escape(sen_acentos(nome)) + r"(?!\w)",
                         sen_acentos(texto)) is not None

    def é_de_aquí(titulo: str, ine: str) -> bool:
        meu = nomes_c.get(ine)
        if not meu:
            return False
        if not nomea(titulo, meu):
            return False
        # Nomea outro concello que non conteña o meu nome nin ao revés?
        for outro_ine, outro in nomes_c.items():
            if outro_ine == ine or nomea(outro, meu) or nomea(meu, outro):
                continue
            if nomea(titulo, outro):
                return False
        # Nomea outra provincia sen nomear a miña?
        miñas = PROV.get(ine[:2], ())
        if not any(nomea(titulo, v) for v in miñas):
            for k, vs in PROV.items():
                if k != ine[:2] and any(nomea(titulo, v) for v in vs):
                    return False
        return True

    for nome_f, etiqueta in (("europeana-imaxes.json", "Retratos de época"),
                             ("europeana.json", "Pezas dixitais")):
        f = WEB / nome_f
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        pc = d.get("por_concello") or {}
        fóra = tocados = 0
        for ine, v in pc.items():
            if not isinstance(v, dict) or not v.get("pezas"):
                continue
            antes = v["pezas"]
            queda = [p for p in antes
                     if CASA_NOSA.search(p.get("quen") or "")
                     and é_de_aquí(p.get("t") or "", ine)]
            if len(queda) == len(antes):
                continue
            fóra += len(antes) - len(queda)
            tocados += 1
            v["pezas"] = queda
            v["retirados"] = len(antes) - len(queda)
        d["nota_relevancia"] = (
            "Unha peza queda se o seu título nomea este concello e non nomea "
            "ningún outro nin outra provincia, e se quen a custodia é unha "
            "institución de aquí. Buscábase o nome do concello dentro do "
            "título, e iso trae o castelo de Quiroga que está en Santa Cruz e "
            "o mercado da Laxe que está en Vigo. Un título non é un lugar.")
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")
        informe.append(f"  {etiqueta}: {fóra} pezas de fóra retiradas "
                       f"en {tocados} concellos")

    for liña in informe:
        print(liña)

    if retirados:
        print()
        print(f"  Recontos da Gazeta retirados ({len(retirados)}):")
        for nome, n, fóra, tot in sorted(retirados, key=lambda x: -x[1]):
            print(f"     {nome:<26} dicía {n:>8,}  "
                  f"({fóra} de {tot} documentos gardados eran doutro sitio)")
        print()
        print(f"     sumaban {sum(x[1] for x in retirados):,} mencións "
              f"que non eran deses concellos")

    print()
    print("  ✓ o que non fala do concello xa non está na súa ficha")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
