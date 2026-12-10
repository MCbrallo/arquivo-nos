"""
Porta de calidade: comproba que cada dato está no lugar que di estar.

Escríbese despois de meter un código INE de memoria —32021, que é Castrelo do
Val e non San Cristovo de Cea— nun alias. Non o colleu ningunha proba: as que
había comprobaban que o alias TIVESE motivo, non que apuntase ao concello
correcto. Unha gravación tería acabado no concello equivocado e ninguén se
tería decatado nunca, porque un dato mal asignado non se ve: parece un dato.

Comproba catro cousas, todas contra o índice territorial:

1. **Todo código INE existe.** Nos alias e en cada ficheiro `por_concello`.
2. **Ningún concello está baleiro en todo.** Un que non apareza en ningunha
   fonte adoita ser un nome que non casa, non un sitio sen historia.
3. **Ningún reconto é absurdo.** Se un concello ten cen veces a mediana da
   súa fonte, ou é a cidade máis grande ou é un homónimo, e hai que sabelo.
4. **O vocabulario servido é o canónico.** `n` `d` `t` `ine` `pa`, non
   `nome` nin `descricion`: xa houbo un renomeado que deixou un script
   contando cero en silencio.

Sae con código 1 se algo falla, coma as outras cinco portas.
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

VOCABULARIO = {"n", "d", "t", "ine", "pa"}
# O que se persegue NON é que unha capa teña campos propios —as lonxas teñen
# quilos e euros, as árbores teñen altura— senón que alguén volva chamar
# «nome» ao nome. Un campo duplicado co nome vello é o que rompe os
# compoñentes xenéricos, e xa pasou: `memoria-densidade.py` levaba días
# contando cero porque seguía lendo `e["nome"]`.
DUPLICADOS = {
    "nome": "n", "name": "n", "descricion": "d", "descripcion": "d",
    "tipo": "t", "concello": "ine", "concello_nome": "ine",
    "parroquia": "pa",
}
# `ines` NON está aí: un camiño cruza varios concellos e a lista é o correcto.
PLURAIS_LEXITIMOS = {"ines"}

# Os ficheiros onde a identidade dun elemento non é o nome nin o concello,
# senón unha clave. Cada un ten que xustificar por que, e a comprobación
# non desaparece: faise contra a clave que se declara aquí.
#
#   · `caminos-europa.geojson`: un trazo por camiño de Santiago. Non está
#     nun concello e o nome lexible vive na app, con cor e todo, en
#     `CAMIÑOS_EUROPA`. A identidade é a clase.
POR_CLAVE = {"caminos-europa.geojson": "c"}


def cargar_indice() -> tuple[dict, dict]:
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    concellos = {e["ine"]: e["n"] for e in idx if e["tipo"] == "concello"}
    return concellos, idx


def ficheiros_por_concello() -> dict[str, dict]:
    saida = {}
    for f in sorted(WEB.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("por_concello"), dict):
            saida[f.name] = d["por_concello"]
    return saida


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from arquivo_nos_ingest.ambiguidade import ler_reconto

    fallos: list[str] = []
    avisos: list[str] = []
    concellos, idx = cargar_indice()
    print(f"  índice: {len(concellos)} concellos · {len(idx):,} lugares")

    # 1. Os alias apuntan a onde din
    from arquivo_nos_ingest.alias import ALIAS_CONCELLO, MOTIVO

    for alias, ine in ALIAS_CONCELLO.items():
        if ine not in concellos:
            fallos.append(f"alias «{alias}» → INE {ine}, que NON existe")
            continue
        # O alias debe parecerse ao concello ao que apunta, ou ser unha fusión
        # declarada. «san cristovo cea» → «San Cristovo de Cea» pasa; apuntar
        # a «Castrelo do Val» non.
        oficial = concellos[ine].lower()
        raiz_alias = alias.split()[0]
        fusion = "fusion" in MOTIVO.get(alias, "").lower()
        if raiz_alias not in oficial and not fusion:
            fallos.append(
                f"alias «{alias}» → «{concellos[ine]}» ({ine}): non se parecen "
                f"e o motivo non di que sexa unha fusión"
            )
    print(f"  alias: {len(ALIAS_CONCELLO)} comprobados contra o índice")

    # 2. Todo código INE servido existe
    ficheiros = ficheiros_por_concello()
    for nome, mapa in ficheiros.items():
        estraños = [k for k in mapa if k not in concellos]
        if estraños:
            fallos.append(f"{nome}: {len(estraños)} códigos INE inexistentes "
                          f"({estraños[:4]})")
    print(f"  ficheiros por concello: {len(ficheiros)}")

    # 3. Concellos que non aparecen en ningunha fonte
    aparece: Counter = Counter()
    # `nome` estaba sen ligar neste bucle: colábase o do bucle anterior, que
    # é o último ficheiro que se percorrera. Así que os recontos de TODAS as
    # capas se lían coa regra de `vinedo.json`, e o control de «concellos
    # mudos» levaba tempo comprobando outra cousa da que dicía.
    for nome_f, mapa in ficheiros.items():
        for ine, v in mapa.items():
            if ler_reconto(nome_f, v):
                aparece[ine] += 1
    mudos = [concellos[i] for i in concellos if not aparece[i]]
    if mudos:
        fallos.append(f"{len(mudos)} concellos sen dato en NINGUNHA fonte: "
                      f"{mudos[:6]}")

    # 4. Recontos absurdos: cen veces a mediana da súa propia fonte.
    #    As capas que gardan un número pelado levan as marcas nun mapa aparte.
    mapa_ambiguos: dict[str, dict] = {}
    for f in WEB.glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("ambiguos"), dict):
            mapa_ambiguos[f.name] = d["ambiguos"]

    # As cidades grandes teñen máis de todo, e iso non é un erro: Vigo con
    # 27.203 mencións é Vigo. A porta usa a mesma poboación que o marcador
    # para non berrar polo que se explica só.
    from arquivo_nos_ingest.ambiguidade import poboacion

    pob = poboacion(WEB)
    grandes = {i for i, _ in sorted(pob.items(), key=lambda x: -x[1])[:15]}

    for nome, mapa in ficheiros.items():
        cifras = [ler_reconto(nome, v) for v in mapa.values()]
        cifras = [x for x in cifras if x > 0]
        if len(cifras) < 30:
            continue
        med = statistics.median(cifras)
        if med <= 0:
            continue
        for ine, v in mapa.items():
            n = ler_reconto(nome, v)
            if n > med * 100:
                # Un reconto alto non é un erro se a ficha xa explica por que
                # vai alto. O que non se acepta é que estea alto e calado.
                marca = ""
                if isinstance(v, dict) and v.get("ambiguo"):
                    marca = "  [xa marcado como ambiguo]"
                elif ine in (mapa_ambiguos.get(nome) or {}):
                    marca = "  [xa marcado como ambiguo]"
                elif ine in grandes:
                    marca = "  [é das quince máis poboadas]"
                aviso = (f"{nome}: {concellos.get(ine, ine)} ten {n:,}, "
                         f"{n / med:.0f}× a mediana ({med:.0f}){marca}")
                (avisos if marca else fallos).append(aviso)

    # 5. O vocabulario servido
    #
    # Mirábanse os corenta primeiros geojson do primeiro nivel: 1.571
    # feicións de 654.880. O duplicado que esta regra xurou parar volvera
    # aparecer en 3.785 ficheiros por concello sen que ninguén o vise.
    #
    # Agora percórrense tamén os directorios, cun ficheiro de cada seis, que
    # é dabondo para pillar un renomeado (afecta a todos á vez) sen ler
    # medio xiga en cada construción.
    dentro = [f for i, f in enumerate(sorted(WEB.rglob("*.geojson")))
              if f.parent != WEB and i % 6 == 0]
    for f in sorted(WEB.glob("*.geojson"))[:40] + dentro:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        claves: set[str] = set()
        for ft in d.get("features", [])[:200]:
            claves |= set(ft.get("properties", {}))
        malas = {k: DUPLICADOS[k] for k in claves & set(DUPLICADOS)}
        if malas:
            fallos.append(
                f"{f.name}: campos que duplican o vocabulario canónico "
                + ", ".join(f"«{k}» debería ser «{v}»" for k, v in sorted(malas.items()))
            )
        # Un lume non ten nome, e esixirllo sería inventar un. O que si ten
        # que ter todo elemento é unha maneira de saber ONDE está ou COMO se
        # chama: sen ningunha das dúas non se pode contar nin amosar.
        #
        # ## A excepción, e por que é unha e non un burato
        #
        # `caminos-europa.geojson` non ten quince elementos: ten quince
        # CAMIÑOS, un trazo por camiño. Un camiño de Santiago non está nun
        # concello (o francés atravesa oitenta) e o seu nome lexible non
        # pode vivir no dato, porque vive en `CAMIÑOS_EUROPA`, na app, xunto
        # coa súa cor: escribilo tamén aquí sería telo en dous sitios, que é
        # exactamente o que esa táboa existe para evitar.
        #
        # Así que non se salta a comprobación, cámbiase: nese ficheiro a
        # identidade é a clave `c`, e compróbase que a teñan todos e que
        # non se repita. Un ficheiro exento non comproba nada; este segue
        # comprobando o mesmo cunha chave distinta.
        if f.name in POR_CLAVE:
            chave = POR_CLAVE[f.name]
            fs = d.get("features", [])
            claves_vistas = [str((ft.get("properties") or {}).get(chave) or "")
                             for ft in fs]
            sen = sum(1 for c in claves_vistas if not c)
            if sen:
                fallos.append(f"{f.name}: {sen} elementos sen «{chave}», que "
                              f"é o que os nomea neste ficheiro")
            repes = len(claves_vistas) - len(set(claves_vistas))
            if repes:
                fallos.append(f"{f.name}: {repes} elementos repiten «{chave}»: "
                              f"se é a identidade, non pode haber dous")
            continue
        sen_identidade = sum(
            1 for ft in d.get("features", [])[:200]
            if not ft["properties"].get("n")
            and not ft["properties"].get("ine")
            and not ft["properties"].get("ines")
        )
        if sen_identidade:
            fallos.append(f"{f.name}: {sen_identidade} elementos sen «n» nin "
                          f"«ine»: non se poden situar nin nomear")

    # ── 5. Un resumo e a súa capa teñen que contar o mesmo ───────────────
    #
    # `lume-effis-resumo.json` chegou a declarar 3.158 áreas mentres o seu
    # propio `por_concello` sumaba 1.094 e a capa que se debuxa tiña 1.136.
    # Tres cifras para a mesma cousa, e a que se lle amosaba á persoa era a
    # máis alta. Non era un erro de cálculo: era un ficheiro vello que
    # ninguén volveu xerar despois de arranxar o conector.
    PARELLAS = [
        ("lume-effis-resumo.json", "lume-effis.geojson"),
        ("lume-resumo.json", "lume.geojson"),
    ]
    for nome_r, nome_c in PARELLAS:
        rr, rc = WEB / nome_r, WEB / nome_c
        if not (rr.exists() and rc.exists()):
            continue
        r = json.loads(rr.read_text(encoding="utf-8"))
        capa = json.loads(rc.read_text(encoding="utf-8"))
        nf = len(capa.get("features", []))
        total = (r.get("total") or {}).get("n")
        suma = sum(v.get("n", 0) for v in (r.get("por_concello") or {}).values())
        if total is not None and total != nf:
            fallos.append(f"{nome_r}: di {total:,} pero {nome_c} debuxa {nf:,}")
        if suma and total is not None and suma != total:
            fallos.append(f"{nome_r}: o total di {total:,} e o seu propio "
                          f"reparto por concello suma {suma:,}")

    # ── 6. Unha nota que promete marcas ten que ter marcas ───────────────
    #
    # `adelgazar.partir_gazeta()` reconstruía o resumo de cero e levábase por
    # diante o que `marcar-ambiguos.py` acababa de estampar. A nota vivía un
    # nivel máis arriba e sobrevivía, así que o ficheiro dicía «algúns
    # recontos van marcados» ao pé de cero marcas. Unha advertencia que non
    # advirte de nada é peor ca non ter advertencia.
    for f in sorted(WEB.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not isinstance(d, dict) or not d.get("nota_ambiguidade"):
            continue
        pc = d.get("por_concello") or {}
        marcas = sum(1 for v in pc.values()
                     if isinstance(v, dict) and v.get("ambiguo"))
        marcas += len(d.get("ambiguos") or {})
        if not marcas:
            fallos.append(f"{f.name}: leva a nota de ambigüidade e non ten "
                          f"nin unha marca; ou se marca ou se quita a nota")

    for a in avisos:
        print(f"  · {a}")
    if fallos:
        print(f"\n  ✗ {len(fallos)} problemas de asignación:")
        for x in fallos:
            print(f"      {x}")
        return 1
    print(f"\n  ✓ asignacións correctas ({len(avisos)} avisos xustificados)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
