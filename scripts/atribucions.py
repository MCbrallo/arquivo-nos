"""
Quen di cada cousa, dito onde se ve a cousa.

O proxecto prometeu desde o primeiro día que nada se amosa sen fonte. A
promesa cumpríase na interface vella, que tiña un catálogo de capas con
`fonte` en cada entrada. Ao reescribir o atlas, o catálogo desapareceu e a
promesa quedou sen quen a cumprise: trinta e catro fontes con atribución
obrigatoria e ningunha delas na pantalla.

Isto arránxao nun sitio só. `AMOSA` di, para cada cousa que se ve, de que
fontes sae. `data/fontes.yaml` di quen son esas fontes e que esixen. E o
resto compróbase:

- toda fonte citada existe no rexistro,
- toda fonte citada ten a licenza verificada,
- toda capa do mapa (`CAPAS`, en `lib/atlas.ts`) está en `AMOSA`,
- todo ficheiro servido en `datos/atlas/` está en `AMOSA`,
- e a cadea que se amosa é a que a fonte pide, non unha parecida.

O resultado é `datos/atlas/fontes.json`, que a interface le para poñer a
atribución na lenda de cada capa e a folla enteira detrás de «Fontes».

Sae con código 1 se algo falla, así que non pode degradarse en silencio: se
mañá se engade unha capa e ninguén di de onde vén, a cadea non remata.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
ATLAS = WEB / "atlas"
FONTES = RAIZ / "data" / "fontes.yaml"
LIB = RAIZ / "apps" / "web" / "lib" / "atlas.ts"

# ── O que se ve, e de quen é ─────────────────────────────────────────────
#
# A clave é a peza da interface. `fontes` son os identificadores do rexistro.
# `onde` di en que parte da pantalla aparece, que é o que fai que isto se
# poida auditar mirando a páxina en vez de mirando o código.
AMOSA: dict[str, dict] = {
    # Fondo do mapa: as tres únicas cousas que non pasan pola colleita.
    "lindes": {"onde": "mapa", "que": "Os 313 concellos e as súas parroquias",
               "fontes": ["ideg-limites-administrativos"]},
    "ortofoto": {"onde": "mapa", "que": "A ortofoto do botón «Satélite»",
                 "fontes": ["ign-pnoa-teselas", "nasa-gibs"]},
    "relevo": {"onde": "mapa", "que": "O sombreado do relevo",
               "fontes": ["aws-terrain-tiles"]},
    "fontan": {"onde": "A Nosa Historia", "que": "O catalexo sobre o mapa de 1845",
               "fontes": ["ideg-fontan-1845"]},
    "voo56": {"onde": "mapa", "que": "O voo americano de 1956, no control do tempo",
              "fontes": ["ign-pnoa-historico"]},

    # As capas de puntos, unha por unha. As chaves son as de `CAPAS`.
    "patrimonio": {"onde": "Cultura", "que": "Patrimonio catalogado",
                   "fontes": ["ideg-patrimonio-cultural"]},
    "ocultas": {"onde": "Cultura", "que": "Galicia agochada",
                "fontes": ["ideg-patrimonio-cultural"]},
    "bic": {"onde": "Cultura", "que": "Bens de Interese Cultural",
            "fontes": ["ideg-patrimonio-cultural"]},
    "senlleiras": {"onde": "A Nosa Terra", "que": "Árbores senlleiras",
                   "fontes": ["ideg-biodiversidade"]},
    "caminos": {"onde": "Cultura", "que": "Os camiños de Santiago",
                "fontes": ["cnig-camsan", "ideg-patrimonio-cultural"]},
    "museos": {"onde": "Cultura", "que": "Museos",
               "fontes": ["abertos-xunta"]},
    "oral": {"onde": "Cultura", "que": "Gravacións orais",
             "fontes": ["apoi-museo-do-pobo"]},
    "lonxas": {"onde": "Gastronomía", "que": "Lonxas",
               "fontes": ["pescadegalicia"]},
    "eolico": {"onde": "A Nosa Terra", "que": "Aeroxeradores que xiran",
               "fontes": ["ideg-extra"]},
    "eolico_tram": {"onde": "A Nosa Terra", "que": "Eólicos en tramitación",
                    "fontes": ["ideg-extra"]},
    "sendas": {"onde": "A Nosa Terra", "que": "As sendas oficiais",
               "fontes": ["ideg-extra"]},
    "vinedo": {"onde": "Gastronomía", "que": "O viñedo, en hectáreas",
               "fontes": ["ideg-extra"]},
    "gastronomia": {"onde": "Gastronomía", "que": "Denominacións de orixe",
                    "fontes": ["dop-ixp-manual"]},
    "lendas": {"onde": "Lendas", "que": "Os lugares con nome de lenda",
               "fontes": ["microtoponimia-galicia"]},
    "micro": {"onde": "A Nosa Terra", "que": "A microtoponimia",
              "fontes": ["microtoponimia-galicia"]},
    "persoas": {"onde": "A Nosa Xente", "que": "As persoas con biografía",
                "fontes": ["wikidata"]},
    # A capa dos lugares destacados. Non existía como peza, e a lenda de Os
    # Destacados declaraba `peza: "wikidata"`, que é un ID de FONTE e non de
    # peza: o caixón de evidencia abríase baleiro. Cazouno `lendas.py` o
    # primeiro día que correu.
    "destacados": {"onde": "Os Destacados",
                   "que": "Os lugares con declaración ou con atención",
                   "fontes": ["wikidata"]},
    "despoboacion": {"onde": "A Nosa Terra", "que": "A perda de poboación",
                     "fontes": ["ige-api-datos", "ine-censos-1842"]},
    "mapas": {"onde": "A Nosa Historia", "que": "A mapoteca histórica",
              "fontes": ["ign-mtn-primeira-edicion", "ign-minutas",
                         "wikimedia-commons-mapas"]},
    "fala": {"onde": "Cultura", "que": "O compendio do ALGa",
             "fontes": ["alga-ilg"]},
    "alpi": {"onde": "Cultura", "que": "O mapa dialectal do ALPI",
             "fontes": ["alpi-csic"]},

    # As filas da tarxeta do concello.
    "poboacion": {"onde": "tarxeta", "que": "A curva de poboación",
                  "fontes": ["ige-api-datos", "ine-censos-1842"]},
    # Os que marcharon. Mesma fonte ca a poboación, outras táboas: o saldo
    # migratorio exterior (9808) e o reparto por país de residencia (9825).
    "emigracion": {"onde": "tarxeta", "que": "Os que marcharon",
                   "fontes": ["ige-api-datos"]},
    # E o que mandaron de volta. Permiso expreso do Consello, con cita
    # obrigatoria: esta entrada é o que fai que a cita non se poida perder.
    "escolas": {"onde": "tarxeta", "que": "As escolas que pagou a emigración",
                "fontes": ["ccg-escolas-emigracion"]},
    "lume": {"onde": "tarxeta", "que": "O que arde",
             "fontes": ["sirfog-incendios", "effis-wms"]},
    "clima": {"onde": "tarxeta", "que": "Como quentou",
              "fontes": ["noaa-ghcn"]},
    "natureza": {"onde": "tarxeta", "que": "O que aquí se ve voar",
                 "fontes": ["gbif"]},
    "gazeta": {"onde": "tarxeta", "que": "A Gazeta de Madrid",
               "fontes": ["boe-gazeta"]},
    "dog": {"onde": "tarxeta", "que": "O Diario Oficial de Galicia",
            "fontes": ["dog"]},
    "represion": {"onde": "tarxeta", "que": "A represión, sen nomes",
                  "fontes": ["crmh-arquivo-represion", "nomes-e-voces"]},
    # Os retratos chegan por Europeana, que colle de Hispana, que colle de
    # Galiciana e da Prensa Histórica. As fontes son as dúas primeiras,
    # porque son as que se colleitan e as que poñen a licenza (CC0 nos
    # metadatos). Galiciana e a Prensa Histórica son quen garda o orixinal,
    # e dise no texto de cada peza, que é onde importa saber onde está.
    "retratos": {"onde": "tarxeta", "que": "Retratos de época",
                 "fontes": ["europeana", "hispana-oai"]},
    "europeana": {"onde": "tarxeta", "que": "Fondos europeos",
                  "fontes": ["europeana"]},
    "imaxes": {"onde": "tarxeta", "que": "As fotografías",
               "fontes": ["wikimedia-commons-imaxes"]},
    "encoros": {"onde": "tarxeta", "que": "As aldeas asolagadas",
                "fontes": ["encoros-aldeas-manual"]},
    "parroquias": {"onde": "tarxeta", "que": "A ficha parroquial",
                   "fontes": ["ideg-limites-administrativos",
                              "microtoponimia-galicia"]},
    "montes": {"onde": "tarxeta", "que": "O monte que é de todos",
               "fontes": ["ideg-patrimonio-cultural"]},
    "concentracion": {"onde": "tarxeta",
                      "que": "Cando as leiras deixaron de ser mil",
                      "fontes": ["ideg-patrimonio-cultural"]},
    # As bateas. A xeometría dos concellos non é decorado: é o que decide a
    # que concello está fronte cada cuadrícula, porque ningunha está dentro
    # de ningún. Cítanse as dúas.
    "bateas": {"onde": "tarxeta e capa do mapa",
               "que": "O mar repartido",
               "fontes": ["bateas-pescadegalicia",
                          "ideg-limites-administrativos"]},
    "patrimoniogalego": {"onde": "tarxeta",
                        "que": "O que catalogou a veciñanza",
                        # A xeometría non é decorado aquí: é o que decide a
                        # que concello vai cada ficha, así que cítase.
                        "fontes": ["patrimoniogalego",
                                   "ideg-limites-administrativos"]},
    "historia": {"onde": "barra do tempo e tarxeta",
                 "que": "A historia de Galicia",
                 # O corpus vén de fontes institucionais citadas unha a unha
                 # dentro do propio dato: aquí cítanse as que dan o marco.
                 "fontes": ["ideg-limites-administrativos", "wikimedia-commons-imaxes"]},
    "retrato": {"onde": "cabeceira da tarxeta",
                "que": "O retrato histórico",
                "fontes": ["europeana"]},
    "destaque": {"onde": "cabeceira da tarxeta",
                 "que": "A frase que abre cada lugar",
                 # Compón dez regras de dez fontes distintas: cítanse as que
                 # de verdade poden aparecer nunha frase.
                 "fontes": ["encoros-aldeas-manual", "ideg-patrimonio-cultural",
                            "patrimoniogalego", "apoi-museo-do-pobo",
                            "boe-gazeta", "wikidata",
                            "wikimedia-commons-mapas", "ine-api"]},
    "estado_patrimonio": {"onde": "tarxeta e capa do mapa",
                          "que": "O que se está a caer",
                          "fontes": ["patrimoniogalego",
                                     "ideg-limites-administrativos"]},
    "o_que_xa_non_esta": {"onde": "superficie propia",
                          "que": "O que xa non está",
                          "fontes": ["ine-api", "encoros-aldeas-manual",
                                     "ideg-patrimonio-cultural"]},
    "aldeas_baleiras": {"onde": "tarxeta",
                        "que": "As aldeas que quedaron baleiras",
                        "fontes": ["ideg-limites-administrativos", "ine-api"]},
    "busca": {"onde": "buscador", "que": "O índice de lugares",
              "fontes": ["ideg-limites-administrativos",
                         "microtoponimia-galicia"]},
}

# Ficheiros de `datos/atlas/` que non son unha peza en si: son o esqueleto
# doutra que si está. Non se citan á parte porque citarían o mesmo dúas veces.
DERIVADOS = {
    "mascara.json": "lindes", "concellos.json": "lindes",
    "centroides.json": "lindes", "etiquetas.json": "lindes",
    "capas.json": "patrimonio", "censos.json": "poboacion",
    "emigracion.json": "emigracion",
    "escolas.json": "escolas",
    "montes.geojson": "montes",
    "concentracion.geojson": "concentracion",
    "bateas.geojson": "bateas", "bateas.json": "bateas",
    "demografia.json": "despoboacion", "estilo.json": "lindes",
    "busca.json": "busca", "sendas.json": "sendas",
    "vinedo.json": "vinedo", "persoas.json": "persoas",
    "lendas.json": "lendas", "micro.json": "micro",
    "mapas.json": "mapas", "fala.json": "fala", "alpi.json": "alpi",
    "fontes.json": None,
    # As cifras dos contadores: son o reconto do que xa está citado noutra
    # peza, non unha peza nova. Citalas sería citar dúas veces o mesmo.
    "conta.json": None,
}


def erro(msgs: list[str], m: str) -> None:
    msgs.append(m)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rex = yaml.safe_load(FONTES.read_text(encoding="utf-8"))
    por_id = {f["id"]: f for f in rex["fontes"]}
    fallos: list[str] = []
    excepcions: list[str] = []

    # 1. Toda fonte citada existe, está verificada e di como se lle cita.
    for chave, peza in AMOSA.items():
        for fid in peza["fontes"]:
            f = por_id.get(fid)
            if f is None:
                erro(fallos, f"«{chave}» cita {fid!r}, que non está no rexistro")
                continue
            lic = f.get("licenza") or {}
            # Regra: nada na pantalla cunha licenza sen verificar. A única
            # saída é unha excepción escrita a man na propia fonte, con
            # razón e data, e aínda así non pasa calada: imprímese sempre.
            # Púxose o 10 de agosto de 2026, cando se descubriu que tres
            # fontes se daban por autorizadas sen selo. A alternativa era
            # marcalas como verificadas, que é o que se estaba a facer, e
            # esa é a mentira que se quere impedir.
            if not lic.get("verificada"):
                exc = lic.get("excepcion") or {}
                if exc.get("razon") and exc.get("desde"):
                    excepcions.append(
                        f"«{chave}» cita {fid} sen licenza verificada, "
                        f"por excepción desde {exc['desde']}: {exc['razon']}")
                else:
                    erro(fallos,
                         f"«{chave}» cita {fid}, coa licenza sen verificar")
            # Un oco por encher chegou á pantalla: o EFFIS esixe «Copernicus
            # Service information [Year]» e no rexistro quedara literalmente
            # «[ano]». O conector si o enche, pero a atribución que se amosa
            # sae do rexistro, non do conector.
            atr = lic.get("atribucion_obrigatoria") or ""
            if re.search(r"\[(ano|year|data|date|N)\]", atr, re.I):
                erro(fallos, f"a atribución de {fid} leva un oco sen encher: "
                             f"{atr.strip()!r}")

    # 2. Toda capa do mapa está citada.
    fonte_ts = LIB.read_text(encoding="utf-8")
    # Ancórase no «= {» e non no primeiro «{». A táboa leva agora un tipo
    # escrito (`Record<string, { cor: string; que: string; … }>`) e o
    # primeiro «{» é o do TIPO: a busca collía «cor» e «que» como se fosen
    # capas do mapa e pedía fonte para elas.
    bloque = re.search(r"export const CAPAS[\s\S]*?=\s*\{(.*?)\n\};",
                       fonte_ts, re.S)
    if bloque:
        for chave in re.findall(r"^  (\w+):", bloque.group(1), re.M):
            if chave not in AMOSA:
                erro(fallos, f"a capa {chave!r} do mapa non ten fonte en AMOSA")

    # 3. Todo ficheiro servido está citado, directamente ou como derivado.
    for f in sorted(ATLAS.glob("*.json")):
        if f.name in DERIVADOS or f.stem in AMOSA:
            continue
        erro(fallos, f"atlas/{f.name} sérvese e non está en AMOSA")

    if fallos:
        print("porta de atribucións: hai cousas na pantalla sen fonte\n")
        for m in fallos:
            print(f"  ✗ {m}")
        return 1

    # 4. A folla de fontes, tal e como a le a interface.
    usadas = sorted({fid for p in AMOSA.values() for fid in p["fontes"]})
    saida = {
        "nota": ("Todo o que se ve aquí vén dun sitio, e o sitio dise. Estas "
                 "son as fontes que están detrás do que amosa o atlas, coa "
                 "licenza de cada unha e a ligazón aos seus termos."),
        "fontes": [],
        "pezas": {},
    }
    for fid in usadas:
        f = por_id[fid]
        lic = f.get("licenza") or {}
        atr = (lic.get("atribucion_obrigatoria") or "").strip()
        saida["fontes"].append({
            "id": fid,
            "nome": f["nome"],
            "autoridade": f.get("autoridade") or "",
            # «Ir á fonte» leva a onde unha persoa pode LER, non ao
            # endpoint da máquina: premer o enlace de Wikidata descargaba
            # a resposta crúa do SPARQL coma un ficheiro raro. Se a fonte
            # declara un `web`, manda el.
            "url": f.get("web") or f.get("endpoint") or "",
            "licenza": lic.get("id") or "sen identificar",
            "termos": lic.get("url_termos") or "",
            # Cando a fonte non pide unha cadea concreta, cítase pola
            # autoridade, que é o que se pode afirmar sen inventar.
            "atribucion": atr or f.get("autoridade") or f["nome"],
            "esixida": bool(atr),
            # O IGE esixe unha frase literal en todo produto que use a súa
            # API: «este produto emprega a API do IGE pero non está
            # certificado nin aprobado por el». Estaba no manifesto do
            # bronce e non chegaba nunca á pantalla.
            "aviso": (lic.get("aviso_obrigatorio") or "").strip(),
        })
    for chave, peza in AMOSA.items():
        saida["pezas"][chave] = {
            "que": peza["que"], "onde": peza["onde"], "fontes": peza["fontes"],
        }

    ruta = ATLAS / "fontes.json"
    ruta.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    con = sum(1 for f in saida["fontes"] if f["esixida"])
    print(f"  {len(saida['pezas'])} pezas da pantalla, {len(usadas)} fontes")
    print(f"  {con} esixen unha cadea de atribución concreta, e amósase "
          f"na lenda da capa e na folla de fontes")
    print(f"  ✓ nada se amosa sen fonte  ({ruta.stat().st_size / 1024:.0f} kB)")
    if excepcions:
        print(f"\n  ⚠ {len(excepcions)} pezas amósanse cunha licenza SEN "
              f"verificar, por excepción escrita:")
        for e in excepcions:
            print(f"      {e}")
        print("    Non é un fallo, pero tampouco é normal. Mentres isto "
              "apareza, hai permisos pendentes de pedir ou de responder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
