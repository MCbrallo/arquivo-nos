"""
O detalle de cada cifra da tarxeta do concello.

A tarxeta dicía «Persoas con biografía: 4» e aí remataba. Catro persoas que
existiron, cos seus nomes recollidos e comprobados, e non había maneira de
saber quen eran. Unha cifra que non se pode abrir é unha cifra que hai que
crer, e este proxecto non pide que se lle crea nada.

Isto xunta, para cada concello, o que hai detrás de cada fila:

    persoas · Gazeta · DOG · gravacións orais · retratos · imaxes · patrimonio

Todo estaba xa colleitado, pero non servible. As persoas, a Gazeta e as
imaxes xa viñan por concello. As gravacións e os retratos estaban nun
ficheiro común. E o DOG estaba nun de **29 MB**, que non se lle pode mandar
a un navegador para amosar doce liñas.

## A represión vai aparte, e sen nomes

A fila da represión ábrese como as demais, pero non dá nomes. Dá cantas
persoas naceron aquí, cantas vivían aquí e de que tipo foron os feitos
(prisión, proceso, detención). Esa é unha decisión tomada e non se revisa
aquí: publicar a lista de vítimas dun concello pequeno é sinalar familias
que aínda viven. O que se serve é o reconto e a súa fonte, para quen queira
ir ao arquivo.

## Tope

Sesenta elementos por fila. O reconto que se amosa é sempre o real, non o
que se serve, e a interface di cantos quedan sen amosar. Servir mil
disposicións do DOG nunha tarxeta lateral non é dar máis información: é dar
a mesma e que non se poida ler.
"""

from __future__ import annotations

import json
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
SAIDA = WEB / "detalle"
ETIQUETA_OCULTA: dict[str, tuple[str, str]] = {}
TOPE = 60


def ler(nome: str, defecto=None):
    ruta = WEB / nome
    if not ruta.exists():
        return defecto
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except ValueError:
        return defecto


def por_concello(d, defecto=None):
    if not isinstance(d, dict):
        return defecto or {}
    return d.get("por_concello", d)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)

    concellos = {e["ine"] for e in ler("indice.json", []) if e.get("tipo") == "concello"}
    dog = por_concello(ler("dog.json", {}))
    oral = por_concello(ler("oral.json", {}))
    retratos = por_concello(ler("europeana-imaxes.json", {}))
    represion = por_concello(ler("represion.json", {}))
    # O reconto real de persoas por concello. `persoas/<ine>.json` está
    # topado en sesenta fichas, así que contar ese ficheiro daba sesenta
    # sempre: Santiago dicía «Amósanse 60 de 60» tendo 1.005, e calaba as
    # outras 945. O total ten que vir de quen o sabe.
    persoas_total = por_concello(ler("persoas-resumo.json", {}))
    europeana = por_concello(ler("europeana.json", {}))
    mapas = por_concello(ler("mapas-concello.json", {}))
    natureza = por_concello(ler("natureza.json", {}))

    # As capas de puntos veñen nun geojson por Galicia enteira, non por
    # concello. Repártense unha soa vez aquí en vez de abrir cinco ficheiros
    # trescentas trece veces.
    capas: dict[str, dict[str, list]] = {}
    CAPAS = {
        "ocultas": ("ocultas.geojson", lambda x: x.get("t") or "",),
        "bic": ("bic.geojson", lambda x: " · ".join(
            y for y in [x.get("t"), x.get("lu"), x.get("d")] if y)),
        "senlleiras": ("senlleiras.geojson", lambda x: " · ".join(
            y for y in [x.get("cientifico"),
                        f"{x['altura_m']} m de alto" if x.get("altura_m") else None,
                        x.get("lugar")] if y)),
        "museos": ("museos.geojson", lambda x: (x.get("d") or "")[:150]),
        "lonxas": ("lonxas.geojson", lambda x: " · ".join(
            y for y in [x.get("zona"),
                        f"{int(x['kg']):,} kg en {x['ano']}".replace(",", ".")
                        if x.get("kg") and x.get("ano") else None] if y)),
    }
    for chave, (ficheiro, subtitulo) in CAPAS.items():
        gj = ler(ficheiro, None)
        if not gj:
            continue
        for f in gj.get("features", []):
            pr = f.get("properties", {})
            ine = pr.get("ine")
            if not ine:
                continue
            capas.setdefault(ine, {}).setdefault(chave, []).append({
                "t": pr.get("n") or "(sen nome)",
                "s": subtitulo(pr), "url": None,
            })

    # As etiquetas dos tipos da Galicia agochada. Lense de
    # `ocultas-meta.json`, que é quen as declara, para non ter aquí unha
    # segunda copia que se desvíe.
    global ETIQUETA_OCULTA
    # Plural e singular. As dúas fan falla: unha lista pode dicir «3
    # pombais, 2 curros e unha ferrería», e a categoría en plural pegada a
    # un só elemento sae mal en 104 concellos.
    ETIQUETA_OCULTA = {
        c["k"]: (c.get("etiqueta") or c["k"], c.get("singular") or c["k"])
        for c in (ler("ocultas-meta.json", {}) or {}).get("coleccions", [])
    }

    escritos = 0
    pesos = []
    # O arquivo da CRMH, ao lado de Nomes e Voces. Son dúas colleitas
    # distintas da mesma traxedia e non se suman: a segunda parte da base da
    # primeira.
    crmh = por_concello(ler("represion-crmh-resumo.json", {})) or {}

    # Léense unha vez, non trescentas trece.
    ambiguos = {
        chave: {k: v.get("ambiguo") for k, v in
                (por_concello(ler(f, {})) or {}).items()
                if isinstance(v, dict) and v.get("ambiguo")}
        for chave, f in (("gaz", "gazeta.json"), ("dog", "dog.json"),
                         ("eur", "europeana.json"))
    }

    for ine in sorted(concellos):
        ficha: dict = {}
        marcas: dict[str, str] = {}

        # ── persoas ──────────────────────────────────────────────────────
        ps = ler(f"persoas/{ine}.json", []) or []
        if ps:
            n_real = persoas_total.get(ine)
            if isinstance(n_real, dict):
                n_real = n_real.get("n")
            ficha["per"] = {
                "n": int(n_real or len(ps)),
                # Ordénanse por nacemento: unha lista de veciños ilustres
                # lese como unha liña do tempo, non como un índice alfabético.
                "itens": [{
                    "t": p.get("gl") or p.get("n"),
                    "s": " · ".join(x for x in [
                        p.get("ocu"),
                        f"{p['nac']}" + (f" a {p['mor']}" if p.get("mor") else "")
                        if p.get("nac") else None,
                    ] if x),
                    "url": f"https://www.wikidata.org/wiki/{p['q']}" if p.get("q") else None,
                } for p in sorted(ps, key=lambda x: (x.get("nac") or 9999))[:TOPE]],
            }

        # ── a marca de ambigüidade, dentro do bloque que afecta ──────────
        #
        # `marcar-ambiguos.py` marca gazeta, europeana, dog e a densidade
        # documental cando o nome do concello casa con palabras comúns
        # («Ordes» dentro de «órdenes»). A tarxeta amosaba un só aviso ao pé
        # e falaba sempre da Gazeta, así que unha cifra inflada en Europeana
        # quedaba sen avisar. O aviso vai onde está o número.
        for chave, mapa in ambiguos.items():
            if ine in mapa:
                marcas[chave] = mapa[ine]

        # ── Gazeta de Madrid ─────────────────────────────────────────────
        gz = ler(f"gazeta/{ine}.json", {}) or {}
        pezas = gz.get("mais_antigas") or []
        # Vinte e dous concellos chámanse como unha palabra corrente en
        # castelán, e a súa cifra de busca non conta mencións do concello:
        # conta documentos que levan esa palabra. `auditar-relevancia.py`
        # retíraa e deixa dito por que. Aquí non se inventa un número no seu
        # lugar: dise que non se pode dar (ADR-0117).
        if gz.get("reconto_retirado"):
            ficha["gaz"] = {
                "n": len(pezas),
                "itens": [{"t": x.get("t", "")[:220], "s": x.get("d", ""),
                           "url": x.get("pdf")} for x in pezas[:TOPE]],
                "sen_reconto": gz.get("por_que"),
            }
        elif pezas:
            ficha["gaz"] = {
                "n": gz.get("n_hist") or len(pezas),
                "itens": [{"t": x.get("t", "")[:220], "s": x.get("d", ""),
                           "url": x.get("pdf")} for x in pezas[:TOPE]],
            }

        # ── DOG ──────────────────────────────────────────────────────────
        dd = dog.get(ine) or {}
        docs = dd.get("docs") or []
        if docs:
            ficha["dog"] = {
                "n": dd.get("n") or len(docs),
                "itens": [{
                    "t": x.get("t", "")[:220],
                    # A data vén como AAAAMMDD e así non se le.
                    "s": f"{x['data'][6:8]}/{x['data'][4:6]}/{x['data'][:4]}"
                         if len(x.get("data", "")) == 8 else x.get("data", ""),
                    "url": x.get("url"),
                } for x in docs[:TOPE]],
            }

        # ── gravacións orais ─────────────────────────────────────────────
        orl = oral.get(ine) or {}
        if orl.get("pezas"):
            ficha["orl"] = {
                "n": orl.get("n") or len(orl["pezas"]),
                "itens": [{
                    "t": x.get("t", ""),
                    "s": " · ".join(y for y in [x.get("inf"), x.get("lugar"),
                                                x.get("data"), x.get("dur")] if y),
                    "url": None,
                } for x in orl["pezas"][:TOPE]],
            }

        # ── retratos de época ────────────────────────────────────────────
        ret = retratos.get(ine) or {}
        if ret.get("pezas"):
            ficha["ret"] = {
                "n": ret.get("n") or len(ret["pezas"]),
                "itens": [{"t": x.get("t", ""), "s": x.get("a") or "",
                           "url": x.get("url"), "img": x.get("img")}
                          for x in ret["pezas"][:TOPE]],
            }

        # ── imaxes actuais ───────────────────────────────────────────────
        im = ler(f"imaxes/{ine}.json", None)
        pezas_im = im.get("pezas") if isinstance(im, dict) else im
        if pezas_im:
            ficha["img"] = {
                "n": (im.get("n") if isinstance(im, dict) else None) or len(pezas_im),
                # `pax` é a páxina en Commons e `min` a miniatura. Púxenlle
                # antes `url`/`img` de memoria e non existían: quedaban
                # imaxes sen ligazón e sen miniatura, coa fila enteira muda.
                "itens": [{
                    "t": (x.get("t") or "").removesuffix(".jpg").removesuffix(".JPG"),
                    "s": " · ".join(y for y in [x.get("autor"), x.get("lic"),
                                                (x.get("data") or "")[:4]] if y),
                    "url": x.get("pax"), "img": x.get("min"),
                } for x in pezas_im[:TOPE]],
            }

        # ── patrimonio ───────────────────────────────────────────────────
        pat = ler(f"patrimonio/{ine}.geojson", None)
        if pat and pat.get("features"):
            fs = pat["features"]
            ficha["pat"] = {
                "n": len(fs),
                # A tipoloxía vén baleira en moitas fichas, así que cando
                # falta dise onde está, que é o que un quere saber igual.
                "itens": [{
                    "t": (f["properties"].get("n") or "(sen nome)"),
                    "s": f["properties"].get("t") or " · ".join(
                        y for y in [f["properties"].get("lu"),
                                    f["properties"].get("pa")] if y),
                    "url": None,
                } for f in fs[:TOPE]],
            }

        # ── as capas de puntos deste concello ────────────────────────────
        for chave, itens in (capas.get(ine) or {}).items():
            ficha[chave] = {"n": len(itens),
                            "itens": sorted(itens, key=lambda x: x["t"])[:TOPE]}

        # A Galicia agochada, dita polo que hai e non pola media do país.
        #
        # A frase da tarxeta dicía «15 pombais, petos de ánimas, foxos de
        # lobo e demais cousas». En Ferrol eses quince son trece baterías
        # de costa e dous faros: nin un pombal. A frase collía os tres
        # tipos máis comúns de Galicia enteira e presentábaos coma se
        # fosen os deste concello.
        #
        # Agora vai o reconto real por tipo, coas etiquetas de
        # `ocultas-meta.json`, para que a frase poida dicir o que hai.
        if ficha.get("ocultas"):
            conta: dict[str, int] = {}
            for x in (capas.get(ine) or {}).get("ocultas", []):
                k = x.get("s") or ""
                if k:
                    conta[k] = conta.get(k, 0) + 1
            if conta:
                ficha["ocultas"]["tipos"] = [
                    [ETIQUETA_OCULTA.get(k, (k, k))[0 if n > 1 else 1], n]
                    for k, n in sorted(conta.items(), key=lambda kv: -kv[1])]

        # ── o que gardan os arquivos ─────────────────────────────────────
        eu = europeana.get(ine) or {}
        if eu.get("pezas"):
            ficha["eur"] = {
                "n": eu.get("n") or len(eu["pezas"]),
                "itens": [{"t": (x.get("t") or "")[:180],
                           "s": " · ".join(y for y in [x.get("a"), x.get("quen")] if y),
                           "url": x.get("url"), "img": x.get("img")}
                          for x in eu["pezas"][:TOPE]],
            }

        mp = mapas.get(ine)
        if mp:
            ficha["map"] = {
                "n": len(mp),
                "itens": [{"t": (x.get("t") or "").removesuffix(".jpg"),
                           "s": x.get("d") or x.get("c") or "",
                           "url": x.get("pax") or x.get("url"), "img": x.get("min")}
                          for x in mp[:TOPE]],
            }

        nt = natureza.get(ine)
        if nt and nt.get("top"):
            # `n` ten que ser da mesma unidade que a lista, senón a nota do
            # pé di «Amósanse 8 de 115.720» comparando oito especies con
            # cento quince mil observacións. As observacións xa se din na
            # frase do bloque, que é onde teñen sentido.
            ficha["nat"] = {
                "n": len(nt["top"]),
                "observacions": nt.get("obs") or 0,
                "itens": [{"t": x.get("n") or x.get("sci") or "",
                           "s": f"{x.get('obs', 0):,} observacións".replace(",", ".")
                                + (f" · {x['sci']}" if x.get("sci") and x.get("sci") != x.get("n") else ""),
                           "url": None} for x in nt["top"][:TOPE]],
            }

        # ── represión: todo o que se sabe, e ningún nome ─────────────────
        #
        # ## O que había aquí, e por que non abondaba
        #
        # Amosábase o reconto de Nomes e Voces e tres tipos de suceso. E hai
        # moito máis colleitado e sen ensinar:
        #
        #   · os once tipos de suceso, non tres. E entre eles está a
        #     distinción que importa e que a auditoría atopou confundida:
        #     un **proceso** é un consello de guerra con sentenza, e un
        #     **paseo** é unha morte sen xuízo ningún. Non son o mesmo feito
        #     e amontoábanse baixo a mesma palabra
        #   · **19.041 fichas do Arquivo da Represión da CRMH**, cos seus
        #     recontos por concello de nacemento e de morte, e cos roles.
        #     Estaban colleitadas e non se vían por ningures
        #
        # ## As dúas regras que non se tocan
        #
        # **Ningún nome.** Nin aquí nin en ningunha outra parte deste sitio.
        # Nun concello pequeno unha lista de vítimas sinala familias que
        # aínda viven.
        #
        # **E as dúas fontes non se suman.** O arquivo da CRMH parte da base
        # de Nomes e Voces, así que sumalas contaría dúas veces á mesma
        # xente. Dise cada unha co seu nome e a súa cifra, e dise por que
        # non se suman.
        rp = represion.get(ine) or {}
        cr = crmh.get(ine) or {}
        if rp.get("nadas") or rp.get("veciñas") or cr.get("nadas"):
            sucesos = sorted((rp.get("sucesos") or []),
                             key=lambda s: -(s.get("n") or 0))
            # Con sentenza e sen ela. É a única agrupación que se fai, e
            # faise porque é a pregunta que a xente ten: cantos pasaron por
            # un tribunal, aínda que fose aquel tribunal, e cantos non.
            con_xuizo = sum(s.get("n", 0) for s in sucesos
                            if s.get("t") in ("Proceso", "Execución"))
            sen_xuizo = sum(s.get("n", 0) for s in sucesos
                            if s.get("t") in ("Paseo", "Desaparición",
                                              "Morte (outras tipoloxías)"))
            resumo = []
            if rp.get("nadas"):
                resumo.append("unha persoa nada aquí" if rp["nadas"] == 1
                              else f"{rp['nadas']} persoas nadas aquí")
            if rp.get("veciñas"):
                resumo.append("unha veciña deste concello"
                              if rp["veciñas"] == 1
                              else f"{rp['veciñas']} veciñas deste concello")
            ficha["rep"] = {
                "n": rp.get("nadas") or cr.get("nadas") or 0,
                "sen_nomes": True,
                "resumo": resumo,
                # Os once tipos, non tres.
                "itens": [{
                    "t": s.get("t", ""),
                    "s": "un caso" if s.get("n") == 1 else f"{s.get('n', 0)} casos",
                    "url": None,
                } for s in sucesos[:TOPE]],
                "con_xuizo": con_xuizo,
                "sen_xuizo": sen_xuizo,
                "nota": "Non se publican os nomes. Nun concello pequeno unha "
                        "lista de vítimas sinala familias que aínda viven. O "
                        "reconto e a súa fonte están aquí para quen queira ir "
                        "ao arquivo.",
            }
            if cr.get("nadas") or cr.get("mortas"):
                ficha["rep"]["crmh"] = {
                    "nadas": cr.get("nadas") or 0,
                    "mortas": cr.get("mortas") or 0,
                    "roles": [[k, v] for k, v in
                              sorted((cr.get("roles") or {}).items(),
                                     key=lambda kv: -kv[1])],
                }

        for chave, motivo in marcas.items():
            if chave in ficha:
                ficha[chave]["ambiguo"] = motivo

        if not ficha:
            continue
        ruta = SAIDA / f"{ine}.json"
        ruta.write_text(json.dumps(ficha, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        escritos += 1
        pesos.append(ruta.stat().st_size)

    pesos.sort()
    if pesos:
        print(f"  detalle: {escritos} concellos · mediana {pesos[len(pesos) // 2] // 1024} kB "
              f"· maior {pesos[-1] // 1024} kB · total {sum(pesos) // 1024 // 1024} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
