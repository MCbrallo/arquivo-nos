"""Interface de liña de comandos de Arquivo Nós."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .fontes import Estado, RexistroFontes, ditame_descarga
from .place_registry import ingerir
from .verificar import gardar_informe, verificar_todas

RAIZ = Path(__file__).resolve().parents[3]


def _cmd_fontes_listar(args) -> int:
    rex = RexistroFontes.cargar()
    for estado in Estado:
        grupo = rex.por_estado(estado)
        if not grupo:
            continue
        print(f"\n{estado.value.upper()}  ({len(grupo)})")
        for f in sorted(grupo, key=lambda x: (x.prioridade, x.id)):
            lic = f.licenza.id + ("" if f.licenza.verificada else " [sen verificar]")
            print(f"  P{f.prioridade}  {f.id:<36} {lic}")
            for aviso in f.avisos:
                print(f"        aviso: {aviso.splitlines()[0][:90]}")
    print(f"\nTotal: {len(rex)} fontes rexistradas.")
    return 0


def _cmd_fontes_verificar(args) -> int:
    rex = RexistroFontes.cargar()
    print(f"Sondando {len(rex)} fontes...\n")
    resultados = verificar_todas(rex)
    resultados.sort(key=lambda r: (r.ok is not False, r.fonte_id))

    for r in resultados:
        detalle = f" {r.detalle}" if r.detalle else ""
        tam = f"{r.bytes:>9,}b" if r.bytes is not None else " " * 10
        ms = f"{r.ms:>6}ms" if r.ms is not None else " " * 8
        print(f"  {r.simbolo:<5} {r.fonte_id:<36} {tam} {ms}{detalle}")

    destino = gardar_informe(resultados, RAIZ / "data" / "estado-fontes.json")
    ok = sum(1 for r in resultados if r.ok)
    fallos = sum(1 for r in resultados if r.ok is False)
    print(f"\n{ok} correctas · {fallos} con fallo · informe en {destino}")
    return 1 if fallos else 0


def _cmd_fontes_ditame(args) -> int:
    rex = RexistroFontes.cargar()
    try:
        licenzas = [rex[i].licenza for i in args.fontes]
    except KeyError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    d = ditame_descarga(licenzas)
    print(("ADMISIBLE" if d.compatible else "NON ADMISIBLE") + f" — {d.motivo}")
    if d.licenza_resultante:
        print(f"  licenza resultante: {d.licenza_resultante}")
    for a in d.atribucions:
        print(f"  atribución obrigatoria: {a}")
    return 0 if d.compatible else 1


def _cmd_lugares_ingerir(args) -> int:
    m = ingerir(RAIZ)
    print(f"Fonte: {m['fonte']}  ({m['licenza']['id']})")
    for clave, n in m["niveis"].items():
        marca = "ok" if n["entidades"] == n["esperado"] else "REVISAR"
        print(
            f"  {marca:<8} {clave:<12} {n['entidades']:>6} entidades "
            f"(esperado {n['esperado']})  sha256 {n['sha256'][:12]}"
        )
    for d in m["discrepancias"]:
        print(f"  ! {d}")
    print(f"\nAtribución obrigatoria: {m['licenza']['atribucion']}")
    return 1 if m["discrepancias"] else 0


def _cmd_lugares_silver(args) -> int:
    from .silver import construir

    for r in construir(RAIZ):
        print(f"  {r.entidades:>6} entidades  {r.kb:>6} KB  {r.ficheiro}")
        if r.reducion:
            print(f"{'':>16}{r.reducion}")
    return 0


def _cmd_cultura_patrimonio(args) -> int:
    from .patrimonio import ingerir as ingerir_patrimonio

    m = ingerir_patrimonio(RAIZ)
    print(f"Fonte: {m['fonte']}  ({m['licenza']['id']})")
    print(f"  {m['total_elementos']:,} elementos catalogados")
    print(f"  {m['concellos_con_patrimonio']} concellos con patrimonio")
    print(f"  {m['tipoloxias_distintas']} tipoloxías distintas")
    print(f"  alcance: {m['alcance']}")
    sens = m["tipoloxias_sensibles_detectadas"]
    if sens:
        print(f"  ⚠ {len(sens)} tipoloxías arqueolóxicas sensibles detectadas;")
        print(f"    non se ingiren coordenadas ata revisalas (§25).")
    print(f"\nAtribución obrigatoria: {m['licenza']['atribucion']}")
    return 0


def _cmd_cultura_puntos(args) -> int:
    from .patrimonio import ingerir_puntos

    m = ingerir_puntos(RAIZ)
    print(f"  descargados : {m['total_descargados']:,}")
    print(f"  publicables : {m['publicables_con_coordenada']:,} (con coordenada precisa)")
    print(f"  reservados  : {m['reservados_sen_coordenada']:,} (arqueoloxía: só reconto)")
    print(f"  ficheiros   : {m['concellos_con_ficheiro']} concellos")
    print(f"  criterio    : {m['criterio']}")
    return 0


def _cmd_cultura_toponimia(args) -> int:
    from .toponimia import ingerir_toponimia

    m = ingerir_toponimia(RAIZ)
    print(f"  filas no CSV      : {m['filas']:,}")
    print(f"  toponimos cargados: {m['toponimos_cargados']:,} en {m['concellos']} concellos")
    if m["sen_casar"]:
        print(f"  sen casar         : {m['sen_casar']:,} → {list(m['sen_casar_detalle'])[:5]}")
    return 0


def _cmd_xente_poboacion(args) -> int:
    from .ige import ingerir_poboacion

    m = ingerir_poboacion(RAIZ)
    print(f"  táboa   : {m['taboa']} — {m['titulo']}")
    print(f"  concellos con serie: {m['concellos']}")
    if m["faltan"]:
        print(f"  ⚠ FALTAN: {', '.join(m['faltan'])}")
    print(f"  peticións ao IGE: {len(m['peticions'])}")
    print(f"\n  {m['aviso_obrigatorio']}")
    return 1 if m["faltan"] else 0


def _cmd_memoria_mapoteca(args) -> int:
    from .mapas import ingerir_mapoteca

    m = ingerir_mapoteca(RAIZ)
    print(f"  coleccións: {m['coleccions']}")
    print(f"  mapas     : {m['mapas']}")
    return 0


def _cmd_memoria_mapas_concello(args) -> int:
    from .mapas import cruzar_concellos

    m = cruzar_concellos(RAIZ)
    print(f"  concellos con mapas: {m['concellos']} · asignacións: {m['asignacions']}")
    return 0


def _cmd_memoria_promover(args) -> int:
    from .memoria import promover_memoria

    m = promover_memoria(RAIZ)
    print(f"  páxinas OAI: {m['paxinas']}")
    print(f"  rexistros  : {m['rexistros']:,} ({m['con_concello']:,} con mención de concello)")
    print(f"  concellos  : {m['concellos']}")
    return 0


def _cmd_memoria_gazeta(args) -> int:
    from .gazeta import ingerir_gazeta

    m = ingerir_gazeta(RAIZ)
    print(f"  concellos: {m['concellos_consultados']}")
    print(f"  disposicións co termo no título: {m['total_disposicions']:,}")
    if m["fallos"]:
        print(f"  fallos: {m['fallos']}")
    return 0


def _cmd_memoria_cosechar(args) -> int:
    from .hispana import cosechar

    m = cosechar(RAIZ, set_spec=args.set, max_paxinas=args.paxinas)
    print(f"  set        : {m['set']}")
    print(f"  rexistros  : {m['rexistros']:,} en {m['paxinas']} páxinas")
    if m["total_declarado_polo_servidor"]:
        print(f"  no servidor: {m['total_declarado_polo_servidor']:,}")
    print(f"  completa   : {'si' if m['completa'] else 'non (token gardado para continuar)'}")
    return 0


def _cmd_ideg_extra(args) -> int:
    from .ideg_extra import ingerir_ideg_extra

    m = ingerir_ideg_extra(RAIZ)
    print(f"  eólicos  : {m['aeroxeradores']:,} aeroxeradores")
    print(f"  sendas   : {m['sendas']:,} etapas")
    print(f"  viñedo   : {m['vinedo_parcelas']:,} parcelas en "
          f"{m['vinedo_concellos']} concellos "
          f"({m['vinedo_parcelas_sen_concello']:,} sen concello)")
    return 0


def _cmd_alpi(args) -> int:
    from .alpi import ingerir_alpi

    m = ingerir_alpi(RAIZ)
    print(f"  ALPI     : {m['respostas_galegas']:,} respostas galegas en "
          f"{m['puntos_galegos']} puntos, {m['preguntas']} preguntas")
    print(f"  servido  : {m['conceptos_servidos']} conceptos, "
          f"{m['puntos_situados']} puntos situados "
          f"({m['puntos_probables']} probables), {m['servido_kb']} kB")
    return 0


def _cmd_alga(args) -> int:
    from .alga import ingerir_alga

    m = ingerir_alga(RAIZ)
    print(f"  ALGa     : {m['conceptos']:,} conceptos, {m['formas']:,} formas")
    print("  aviso    : é o índice dos volumes, non a enquisa: non hai mapa dialectal")
    return 0


def _cmd_patrimoniogalego(args) -> int:
    from .patrimoniogalego import ingerir_patrimoniogalego

    m = ingerir_patrimoniogalego(RAIZ, agarda=args.agarda, tope=args.tope)
    print(f"  fichas   : {m['fichas']:,} de {m['no_indice']:,} ({m['erros']} erros)")
    return 0


def _cmd_lume_ingerir(args) -> int:
    from .lume import ingerir_lume

    m = ingerir_lume(RAIZ)
    print(f"  lumes    : {m['lumes']:,} ({', '.join(map(str, m['anos']))})")
    print(f"  superficie: {m['ha_totais']:,.0f} ha")
    print(f"  concellos afectados: {m['concellos_afectados']}")
    print(f"  silver   : {m['silver_kb']:,} KB")
    return 0


def _cmd_xente_censos(args) -> int:
    from .censos import ingerir_censos

    m = ingerir_censos(RAIZ)
    print(f"  concellos con censos: {m['concellos']}")
    if m["fallos"]:
        print(f"  fallos: {m['fallos']}")
    return 0


def _cmd_lume_effis(args) -> int:
    from .lume_effis import ingerir_effis

    m = ingerir_effis(RAIZ)
    print(f"  áreas    : {m['areas']:,} ({m['anos'][0]}–{m['anos'][-1]})")
    print(f"  superficie: {m['ha_totais']:,.0f} ha (detección satelital MODIS)")
    print(f"  silver   : {m['silver_kb']:,} KB")
    return 0


def _cmd_comunal(args) -> int:
    from .comunal import ingerir_comunal

    m = ingerir_comunal(RAIZ)
    for k, v in m["capas"].items():
        print(f"  {v['etiqueta']}: {v['elementos']:,} en {v['concellos']} concellos")
    return 0


def _cmd_lugares_destacados(args) -> int:
    from .destacados import ingerir_destacados

    m = ingerir_destacados(RAIZ)
    print(f"  lugares destacados: {m['lugares']:,}")
    print(f"  con declaración oficial: {m['con_declaracion']:,}")
    print(f"  sen nome en galego, non se serven: {m['sen_nome_en_galego']:,}")
    print(f"  coa súa foto e a súa licenza: {m['con_foto']:,}")
    return 0


def _cmd_xente_persoas(args) -> int:
    from .persoas import ingerir_persoas

    m = ingerir_persoas(RAIZ)
    print(f"  persoas únicas: {m['persoas']:,}")
    print(f"  concellos con persoas: {m['concellos']}")
    return 0


def _cmd_lugares_entidades(args) -> int:
    from .entidades import ingerir_entidades

    m = ingerir_entidades(RAIZ)
    print(f"  entidades: {m['entidades']:,} en {m['concellos']} concellos")
    print(f"  índice perezoso: {m['indice_kb']:,} KB")
    if m["sen_casar"]:
        print(f"  sen casar: {m['sen_casar']}")
    return 0


def _cmd_cultura_bic(args) -> int:
    from .entidades import ingerir_bic_caminos

    m = ingerir_bic_caminos(RAIZ)
    print(f"  BIC: {m['bic']} ({m['bic_kb']} KB)")
    print(f"  Camiños: {m['caminos']} treitos ({m['caminos_kb']} KB)")
    for r in m["rutas"]:
        print(f"    · {r}")
    return 0


def _cmd_cultura_bestiario(args) -> int:
    from .bestiario import ingerir_bestiario

    m = ingerir_bestiario(RAIZ)
    print(f"  seres: {m['seres']} · con imaxe: {m['con_imaxe']} · con artigo na Galipedia: {m['con_artigo']}")
    return 0


def _cmd_cultura_festas(args) -> int:
    from .festas import ingerir_festas_museos

    m = ingerir_festas_museos(RAIZ)
    print(f"  festas: {m['festas']['n']} · museos: {m['museos']['n']}")
    return 0


def _cmd_cultura_ocultas(args) -> int:
    from .ocultas import construir_ocultas

    m = construir_ocultas(RAIZ)
    print(f"  elementos: {m['elementos']:,} en {m['coleccions']} coleccións ({m['kb']} KB)")
    return 0


def _cmd_cultura_senlleiras(args) -> int:
    from .senlleiras import ingerir_senlleiras

    m = ingerir_senlleiras(RAIZ)
    partes = " · ".join(f"{v} {k}s" for k, v in m["contas"].items())
    print(f"  {m['no_mapa']} no mapa: {partes}")
    return 0


def _cmd_natureza(args) -> int:
    from .natureza import ingerir_natureza

    m = ingerir_natureza(RAIZ, limite=args.limite)
    print(f"  {m['concellos']}/313 concellos · {m['observacions']:,} observacións "
          f"· {m['especies_resoltas']} especies resoltas")
    if m["fallos"]:
        print(f"  fallaron {len(m['fallos'])}: volve executar para retomalos")
    return 0


def _cmd_dog(args) -> int:
    from .dog import ingerir_dog

    m = ingerir_dog(RAIZ, dende=args.dende, limite_dias=args.dias)
    print(json.dumps(m, ensure_ascii=False, indent=2))
    return 0


def _cmd_crmh(args) -> int:
    from .crmh import ingerir_crmh

    m = ingerir_crmh(RAIZ, limite=args.limite)
    print(json.dumps(m, ensure_ascii=False, indent=2))
    return 0


def _cmd_oral(args) -> int:
    from .oral import ingerir_oral

    m = ingerir_oral(RAIZ, limite=args.limite)
    print(f"  {m['fichas']:,} fichas · {m['concellos']} concellos · "
          f"{m['asignadas']:,} asignadas")
    if m["sen_casar"]:
        print(f"  lugares sen casar: {m['sen_casar'][:5]}")
    return 0


def _cmd_represion(args) -> int:
    from .represion import ingerir_represion

    m = ingerir_represion(RAIZ)
    print(f"  {m['fichas']:,} fichas · {m['concellos_con_vitimas']} concellos "
          f"· {m['nadas_asignadas']:,} nadas e {m['veciñas_asignadas']:,} veciñas")
    sen = [x for x in m["topónimos_sen_casar"] if x[0] != "Descoñecido"]
    if sen:
        print(f"  topónimos sen casar: {sen[:5]}")
    return 0


def _cmd_imaxes(args) -> int:
    from .imaxes import ingerir_imaxes

    m = ingerir_imaxes(RAIZ, limite=args.limite)
    print(f"  {m['imaxes']:,} imaxes en {m['concellos_procesados']} concellos "
          f"(de {m['concellos_con_categoria']} con categoría en Commons)")
    if m["sen_imaxes"]:
        print(f"  sen ningunha imaxe: {len(m['sen_imaxes'])}")
    return 0


def _cmd_clima(args) -> int:
    from .clima import ingerir_clima

    m = ingerir_clima(RAIZ)
    print(f"  {m['estacions']} estacións · {m['anos_totais']} anos completos · "
          f"{m['dias_totais']:,} días medidos")
    return 0


def _cmd_rede_natura(args) -> int:
    from .redenatura import ingerir_rede_natura

    m = ingerir_rede_natura(RAIZ)
    print(f"  {m['espazos_en_galicia']} espazos en Galicia "
          f"(de {m['placemarks_nacionais']} en España) · "
          f"tocan {m['concellos_con_espazo']} concellos")
    return 0


def _cmd_mar_lonxas(args) -> int:
    from .pesca import ingerir_pesca

    m = ingerir_pesca(RAIZ)
    print(f"  anos: {m['anos'][0]}-{m['anos'][-1]} · lonxas: {m['lonxas']} · especies: {m['especies']}")
    return 0


def _cmd_tempo_sondar(args) -> int:
    from .cobertura import construir_matriz

    doc = construir_matriz(RAIZ)
    print(f"{len(doc['sondas'])} sondas sobre {len(doc['puntos'])} puntos\n")
    for capa, m in doc["capas"].items():
        barra = "#" * len(m["puntos_con_imaxe"]) + "." * (
            m["puntos_sondados"] - len(m["puntos_con_imaxe"])
        )
        print(f"  {m['ano']}  {capa:<28} {barra}  {int(m['cobertura'] * 100):>3}%")
    con = [c for c, m in doc["capas"].items() if m["puntos_con_imaxe"]]
    print(f"\n{len(con)} épocas con imaxe sobre Galicia → apps/web/public/datos/epocas.json")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="arquivo-nos", description="Arquivo Nós")
    sub = p.add_subparsers(dest="grupo", required=True)

    f = sub.add_parser("fontes", help="rexistro de fontes").add_subparsers(
        dest="accion", required=True
    )
    f.add_parser("listar").set_defaults(fn=_cmd_fontes_listar)
    f.add_parser("verificar", help="sondar todas as fontes").set_defaults(
        fn=_cmd_fontes_verificar
    )
    d = f.add_parser("ditame", help="pode combinarse este conxunto nunha descarga?")
    d.add_argument("fontes", nargs="+")
    d.set_defaults(fn=_cmd_fontes_ditame)

    l = sub.add_parser("lugares", help="Place Registry").add_subparsers(
        dest="accion", required=True
    )
    l.add_parser("ingerir", help="ingerir límites administrativos a bronze").set_defaults(
        fn=_cmd_lugares_ingerir
    )
    l.add_parser("silver", help="preparar os datos que consome a interface").set_defaults(
        fn=_cmd_lugares_silver
    )
    l.add_parser("entidades", help="36.190 núcleos de poboación (IDEG)").set_defaults(
        fn=_cmd_lugares_entidades
    )

    c = sub.add_parser("cultura", help="patrimonio e cultura").add_subparsers(
        dest="accion", required=True
    )
    c.add_parser("patrimonio", help="ingerir o Catálogo do Patrimonio Cultural").set_defaults(
        fn=_cmd_cultura_patrimonio
    )
    c.add_parser("bestiario", help="seres míticos galegos desde Wikidata").set_defaults(
        fn=_cmd_cultura_bestiario
    )
    c.add_parser("alga", help="Atlas Lingüístico Galego (índices do ILG)").set_defaults(
        fn=_cmd_alga
    )
    c.add_parser("alpi",
                 help="mapa dialectal: ALPI, 53 puntos de enquisa (CSIC)").set_defaults(
        fn=_cmd_alpi
    )
    pg = c.add_parser("patrimoniogalego",
                      help="catálogo cidadán do patrimonio (13.844 fichas, ~39 h)")
    pg.add_argument("--agarda", type=float, default=10.0,
                    help="segundos entre peticións; o seu robots.txt pide 10")
    pg.add_argument("--tope", type=int, default=None,
                    help="só as N primeiras pendentes, para probar")
    pg.set_defaults(fn=_cmd_patrimoniogalego)
    c.add_parser("festas-museos", help="Festas de Interese Turístico e museos (KML oficiais)").set_defaults(
        fn=_cmd_cultura_festas
    )
    c.add_parser("senlleiras", help="árbores e formacións senlleiras (Decreto 67/2007)").set_defaults(
        fn=_cmd_cultura_senlleiras
    )
    orl = c.add_parser("oral", help="arquivo oral do Museo do Pobo (APOI)")
    orl.add_argument("--limite", type=int, default=None, help="só as N primeiras fichas")
    orl.set_defaults(fn=_cmd_oral)

    rep = c.add_parser("represion-crmh",
                       help="Arquivo da Represión (CRMH da Coruña)")
    rep.add_argument("--limite", type=int, default=None)
    rep.set_defaults(fn=_cmd_crmh)

    dg = c.add_parser("dog", help="Diario Oficial de Galicia")
    dg.add_argument("--dende", default="2013-01-01")
    dg.add_argument("--dias", type=int, default=None)
    dg.set_defaults(fn=_cmd_dog)
    img = c.add_parser("imaxes", help="imaxes por concello desde Wikimedia Commons")
    img.add_argument("--limite", type=int, default=None, help="só os N primeiros")
    img.set_defaults(fn=_cmd_imaxes)
    c.add_parser("clima", help="series climáticas diarias desde 1930 (NOAA GHCN)").set_defaults(
        fn=_cmd_clima
    )
    c.add_parser("rede-natura", help="espazos protexidos ZEC/ZEPA (MITECO)").set_defaults(
        fn=_cmd_rede_natura
    )
    nat = c.add_parser("natureza", help="observacións de GBIF agregadas por concello")
    nat.add_argument("--limite", type=int, default=None, help="só os N primeiros concellos")
    nat.set_defaults(fn=_cmd_natureza)
    c.add_parser("ocultas", help="coleccións da Galicia oculta (pombais, foxos, neveiras…)").set_defaults(
        fn=_cmd_cultura_ocultas
    )
    c.add_parser("comunal",
                 help="montes veciñais e concentracións parcelarias (PBA)"
                 ).set_defaults(fn=_cmd_comunal)
    c.add_parser("bic-caminos", help="BIC nomeados e Camiños de Santiago").set_defaults(
        fn=_cmd_cultura_bic
    )

    pt = c.add_parser("puntos", help="ingerir puntos publicables do patrimonio (ADR-0014)")
    pt.set_defaults(fn=_cmd_cultura_puntos)

    tp = c.add_parser("toponimia", help="ingerir a microtoponimia de Galicia Nomeada")
    tp.set_defaults(fn=_cmd_cultura_toponimia)

    x = sub.add_parser("xente", help="poboación e demografía").add_subparsers(
        dest="accion", required=True
    )
    x.add_parser("poboacion", help="serie municipal de poboación (IGE táboa 1558)").set_defaults(
        fn=_cmd_xente_poboacion
    )
    x.add_parser("censos", help="censos municipais do INE desde 1842").set_defaults(
        fn=_cmd_xente_censos
    )
    x.add_parser("persoas", help="persoas por concello vía Wikidata").set_defaults(
        fn=_cmd_xente_persoas
    )
    x.add_parser(
        "destacados",
        help="lugares declarados e coñecidos vía Wikidata",
    ).set_defaults(fn=_cmd_lugares_destacados)
    # Estaba escrito no bloque de cultura, antes de que `x` existise, así que
    # `main()` rompía sempre ao construír o analizador. Vive aquí porque as
    # vítimas da represión son xente, non patrimonio.
    x.add_parser("represion",
                 help="vítimas da represión por concello (Nomes e Voces)").set_defaults(
        fn=_cmd_represion
    )

    me = sub.add_parser("memoria", help="fondo documental").add_subparsers(
        dest="accion", required=True
    )
    mp = me.add_parser("mapoteca", help="recoller os mapas antigos de Galicia de Commons")
    mp.set_defaults(fn=_cmd_memoria_mapoteca)
    mc = me.add_parser("mapas-concello", help="casar a mapoteca cos concellos")
    mc.set_defaults(fn=_cmd_memoria_mapas_concello)

    pm = me.add_parser("promover", help="promover as colleitas de Hispana a silver por concello")
    pm.set_defaults(fn=_cmd_memoria_promover)

    gz = me.add_parser("gazeta", help="Gazeta de Madrid 1661-1959 por topónimo")
    gz.set_defaults(fn=_cmd_memoria_gazeta)

    hc = me.add_parser("cosechar", help="cosechar un set de Hispana (acoutado)")
    hc.add_argument("--paxinas", type=int, default=20, help="máximo de páxinas OAI (100 rexistros/páxina)")
    hc.add_argument("--set", default="gal", help="set OAI: gal (Galiciana), esebvph3 (prensa histórica)...")
    hc.set_defaults(fn=_cmd_memoria_cosechar)

    lu = sub.add_parser("lume", help="memoria do lume").add_subparsers(
        dest="accion", required=True
    )
    lu.add_parser("ingerir", help="perímetros de incendios SIRFOG a bronze e silver").set_defaults(
        fn=_cmd_lume_ingerir
    )
    lu.add_parser("effis", help="áreas queimadas por satélite (EFFIS, 2016-hoxe)").set_defaults(
        fn=_cmd_lume_effis
    )

    mr = sub.add_parser("mar", help="mar e pesca").add_subparsers(
        dest="accion", required=True
    )
    mr.add_parser("lonxas", help="primeira venda en lonxa (2003-)").set_defaults(
        fn=_cmd_mar_lonxas
    )

    te = sub.add_parser("terra", help="o que hai sobre o territorio").add_subparsers(
        dest="accion", required=True
    )
    te.add_parser("ideg-extra",
                  help="aeroxeradores, viñedo e sendas (IDEG)").set_defaults(
        fn=_cmd_ideg_extra
    )

    tm = sub.add_parser("tempo", help="máquina do tempo").add_subparsers(
        dest="accion", required=True
    )
    tm.add_parser("sondar", help="sondar a cobertura real de todas as épocas").set_defaults(
        fn=_cmd_tempo_sondar
    )

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
