"""
A cadea de construción, escrita nun sitio en vez de na miña cabeza.

Isto naceu dunha pregunta incómoda: «están todos eses erros xa corrixidos?».
A resposta era «case», e o «case» doía. As marcas de ambigüidade —as que din
que Ordes ten 27.805 mencións porque «Ordes» casa con «órdenes»— estampábanse
correctamente e **desaparecían á primeira reconstrución**, porque
`marcar-ambiguos.py` corre DESPOIS dos derivados e ninguén o volvía a chamar.

O erro de fondo non eran as marcas: era que **non había cadea**. Doce scripts
que hai que executar nunha orde concreta, e a orde vivía nun documento e na
memoria de quen os escribiu. Un arranxo que non sobrevive a unha
reconstrución non é un arranxo, é unha demostración.

A orde importa e non é arbitraria:

1. **normalizar** — pon o vocabulario canónico e o `ine` en todo o servido.
   Vai primeiro porque todo o demais le eses campos.
2. **derivados** — gazeta partida, densidade documental. Len o normalizado.
3. **cobertura** e **cifras** — len os derivados.
4. **idempotencia** — comproba que cada derivado dá o mesmo dúas veces. Vai
   aquí, e non ao final, porque para comprobalo ten que **rexenerar**: se
   corre despois do marcado, bórrao.
5. **marcar-ambiguos** — o último que escribe, porque precisa a
   microtoponimia e o censo enteiros e porque estampa sobre ficheiros que os
   pasos anteriores acaban de reescribir.
6. **as portas que só len** — órfos e asignacións. Se algunha falla, isto
   sae con 1.

`--rapido` salta a normalización, que tarda minutos e só fai falla cando
entraron datos novos.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"


def _correr(nome: str) -> int:
    """Executa un script en proceso aparte: se peta, non tumba a cadea enteira.

    A codificación pásase por variable de entorno e non se confía en que
    cada guión se lembre de reconfigurar a súa saída. Un subproceso de
    Python en Windows escribe en cp1252 cando a saída vai por unha tubaría,
    e o primeiro «✓» que imprime mátao cun UnicodeEncodeError. Xa pasou, e
    o peor non foi que fallase: foi que o traceback ocupou as catorce liñas
    que se ensinan e tapou exactamente os cinco problemas que a porta
    acababa de atopar.
    """
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / f"{nome}.py")],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=entorno,
    )
    saida = (r.stdout or "").rstrip()
    if saida:
        print("\n".join("    " + l for l in saida.splitlines()[-14:]))
    if r.returncode != 0 and (r.stderr or "").strip():
        print("\n".join("    ! " + l for l in r.stderr.strip().splitlines()[-8:]))
    return r.returncode


# (script, é unha porta?)  As portas non modifican nada: só din se vale.
CADEA = [
    ("normalizar", False),
    ("adelgazar", False),
    ("memoria-densidade", False),
    ("gastronomia", False),
    ("encoros-aldeas", False),
    # A xeometría manda sobre o código declarado (ADR-0067). Vai antes dos
    # dossiers e do detalle, porque eses len o `ine` xa corrixido.
    ("asignar-por-xeometria", False),
    # «Descoñecido» non é un nome. Vai ANTES da relevancia e do detalle
    # porque o que fai é converter en ausencia os valores que significaban
    # ausencia e estaban gardados como presenza: se corre despois, as
    # frases xa se escribiron con eles dentro.
    ("sen-valor", False),
    # Retira o que leva o nome do concello sen falar del. Vai antes do
    # detalle e das figuras, que son as que copian estes recontos.
    ("auditar-relevancia", False),
    # E a comprobación de que ningún retrato quedou no concello equivocado.
    # Vai xusto despois de quen os filtra, porque é a súa proba.
    ("auditar-retratos", True),
    ("aldeas-baleiras", False),
    ("parroquias-dossier", False),
    # E a concentración parcelaria baixada á parroquia, que é a escala coa
    # que a xente di de onde é. Vai despois do dossier porque le as
    # xeometrías das parroquias, e é a súa propia porta: comproba que cada
    # zona ten parroquia por XEOMETRÍA e non por nome.
    ("concentracion-parroquia", False),
    # E os que marcharon. A curva de poboación de cada concello É a
    # emigración, e ata hoxe dicíase que perdera xente sen dicir a onde
    # fora. Le o silver do IGE e é a súa propia porta: comproba que o
    # reparto por país non se conte dúas veces e que as dúas advertencias
    # (o saldo non son emigrantes; o reparto é dos vivos de hoxe) viaxen
    # co dato.
    ("emigracion", False),
    # E as escolas que a emigración pagou. Permiso expreso do Consello da
    # Cultura Galega, con cita obrigatoria e uso non comercial: a peza é a
    # súa propia porta e non deixa servir o ficheiro se se perde a cita ou
    # algunha ligazón á ficha orixinal.
    ("escolas", False),
    # E o monte veciñal como capa: 3.290 polígonos que son case un cuarto
    # de Galicia e que estaban colleitados sen verse no mapa. Setenta e
    # catro megas de xeometría crua que hai que simplificar antes de servir.
    ("montes-capa", False),
    # E as zonas de concentración como capa. Corenta e oito megas de
    # xeometría crua para dúas cifras que xa estaban na ficha e que non se
    # vían no territorio: 3.556.906 parcelas que pasaron a ser 669.343.
    ("concentracion-capa", False),
    # E o mar repartido: 5.171 cuadrículas de cultivo nas rías, 3.713 delas
    # cunha batea con nome propio enriba. É a súa propia porta, e a que
    # importa é a da distancia: ningunha batea está dentro dun concello, e
    # unha que apareza a máis de oito quilómetros da costa non é unha batea
    # mar adentro, é unha reproxección mal feita.
    ("bateas", False),
    # Vai antes de atlas-datos porque le os ficheiros por concello xa
    # normalizados e escribe os seus propios, que non entran no atlas.
    ("detalle-concello", False),
    # As figuras van despois do detalle porque comparten as mesmas fontes
    # por concello, e así se algo falla, fállase unha vez e non dúas.
    ("figuras-concello", False),
    ("atlas-datos", False),
    # E o estilo do mapa, que se recolorea desde a escala neutra en vez de
    # ter as cores escritas a man. Vai despois porque atlas-datos escribe o
    # ficheiro de estilo.
    ("estilo-mapa", False),
    # Escribe a folla de fontes que le a interface, e falla se hai algo na
    # pantalla que ninguén avale. Vai despois de atlas-datos porque
    # comproba os ficheiros que atlas-datos acaba de escribir.
    ("atribucions", False),
    ("resumos-colleitas", False),
    ("cobertura", False),
    ("cifras", False),
    # A frase máis rara de cada lugar. Vai aquí porque le case todo o que
    # os pasos anteriores acaban de escribir, incluído o estado do
    # patrimonio e as aldeas baleiras.
    ("destaques", False),
    # Os nomes das aldeas que quedaron sen ninguén, e as outras dúas perdas
    # que si se poden datar. Le as aldeas baleiras, os encoros e as
    # concentracións, así que vai despois de todas elas.
    ("o-que-xa-non-esta", False),
    # E o rexistro do rexistro, que le o que todos os anteriores deixaron
    # escrito, incluídas as marcas de retirada. Ten que ir dos últimos.
    # A historia verificada. Vai antes do rexistro porque este cóntaa.
    ("historia", False),
    # E o casamento dos fitos cos concellos, que é o que fai que a historia
    # sexa territorio e non unha enciclopedia. Vai xusto despois porque
    # escribe dentro do mesmo ficheiro.
    ("historia-lugares", False),
    # E as imaxes, coa licenza preguntada á API de Commons e non crida.
    # Vai despois porque escribe no mesmo ficheiro.
    ("historia-imaxes", False),
    ("rexistro", False),
    # A porta de idempotencia REXENERA cada derivado para comparalos, así que
    # ten que ir ANTES do marcado: se vai despois, lévase as marcas por diante
    # e a seguinte porta acusa de algo que ela mesma acaba de borrar. Foi
    # exactamente o que pasou.
    ("idempotencia", True),
    ("marcar-ambiguos", False),
    # Saca os parámetros de seguimento das ligazóns gardadas. Vai aquí,
    # despois de todo o que escribe e antes das portas, porque a clave chega
    # pegada ao dato de fóra e cada colleita nova volveríaa traer.
    ("limpar-claves", False),
    # E as ligazóns cun segundo interrogante, que Europeana serve así e que
    # devolven un cadrado gris de 2.319 bytes en vez da fotografía.
    ("ligazons-rotas", False),
    # Comproba que cada figura di o mesmo que a súa fonte. Vai coas portas
    # porque unha gráfica é máis convincente ca unha cifra e por iso é máis
    # perigosa: ninguén comproba unha curva.
    # E a porta que o vixía: cada punto ten que caer no concello que di.
    ("puntos-no-sitio", True),
    ("figuras-auditoria", True),
    # E as frases. A auditoría de datos daba verde mentres a tarxeta dicía
    # «1 hectáreas queimadas»: o defecto non estaba no dato senón na
    # redacción do dato, e iso non o miraba ninguén.
    ("frases-auditoria", True),
    # E como se din, non só o que din. A norma de non usar raias levábase a
    # man, e a man non chega: había raias no título da páxina e no propio
    # comentario que enunciaba a regra.
    ("idioma", True),
    # E as cores. Os demos e os infernos estaban a ΔE 1,8 baixo
    # deuteranopía: para unha de cada doce persoas o mapa das lendas tiña
    # sete categorías e non oito, e iso non o ve ninguén mirando a pantalla.
    # A paleta mídese antes de comprobala. Non pide á rede se o bronce xa
    # está: as tres fotografías do voo de 1956 gárdanse a primeira vez.
    ("paleta", False),
    ("cores", True),
    # E despois de medir, o sistema que reparte o medido. Tres capas, e a do
    # medio existe para que a de abaixo non teña que saber nada: un
    # compoñente pide «papel» e non «o neutro do 96 %». `tokens` non escribe
    # o ficheiro se algunha parella declarada non chega ao contraste, así que
    # unha cor ilexible non pode chegar á pantalla nin por descoido.
    ("tokens", True),
    # E a que fai que o sistema sexa un sistema. O anterior tamén tiña un
    # ficheiro de fichas: o que non tiña era nada que impedise escribir un
    # hexadecimal ao lado. Había cento trinta e tres clases facéndoo.
    # E os tres modos. Van despois de `tokens` porque son outra capa: os
    # papeis son o sistema e os modos son as superficies da pantalla
    # insignia. A porta é a mesma idea: se unha parella non chega, dise cal
    # e canto, nos tres modos e non só no que un mira.
    ("modos", True),
    # E que o CSS xerado sexa CSS. Unha declaración fóra de bloque non se
    # ignora: cómelle o selector á regra seguinte. Custoume a pantalla
    # enteira do cristal, e  seguía atopando a regra no ficheiro.
    ("css-valido", True),
    ("cor-crua", True),
    # E as letras. A voz da casa ten sesenta e seis signos e non ten
    # maiúsculas: un texto cun paréntese debuxaríase cun cadrado baleiro no
    # medio, que parece un fallo de carga e é un texto sen comprobar.
    ("glifos", True),
    # E a que pregunta se o que se afirma se pode sostener: sete maneiras de
    # mentir cun dato, unha por cada vez que este proxecto o fixo sen querer.
    ("veracidade", True),
    # E que toda afirmación da ficha teña fonte alcanzable. Non abonda con
    # ter unha folla de fontes: hai que poder chegar a ela DESDE a cifra.
    ("evidencia", True),
    # E que a lenda de cada capa diga QUE é o que se ve e POR QUE importa.
    # `evidencia` comproba a ficha do concello; isto comproba o mapa, que
    # é onde a xente mira primeiro. Naceu de que a lenda da concentración
    # parcelaria daba tres cifras e non dicía que é unha concentración
    # parcelaria.
    ("lendas", True),
    ("orfos", True),
    ("asignacions", True),
    # E os concellos que mudaron de termo. Vigo multiplicou por vinte e
    # seis desde 1857 e dous deses chanzos son anexións, non natalidade: na
    # curva debúxanse igual. O dato non se corrixe, dise, e esta porta
    # comproba que se siga dicindo.
    ("censos-alteracions", True),
    # E a única parte do sitio que se ve sen entrar. A tarxeta que sae ao
    # pegar a ligazón nun chat leva as cifras debuxadas dentro dunha imaxe,
    # e unha imaxe non se pode ler: se o dato muda e ninguén a volve
    # debuxar, segue dicindo o número vello e nada avisa. Vai a última
    # porque compara contra `cifras.json`, que escribe un paso de arriba.
    ("social", True),
]
SO_CON_DATOS_NOVOS = {"normalizar", "adelgazar"}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true",
                    help="salta a normalización e a partición (só se non entraron datos novos)")
    args = ap.parse_args()

    fallos = []
    for nome, e_porta in CADEA:
        if args.rapido and nome in SO_CON_DATOS_NOVOS:
            print(f"  · {nome}: saltado (--rapido)")
            continue
        marca = "porta" if e_porta else "paso"
        print(f"\n  {marca} · {nome}")
        t0 = time.time()
        codigo = _correr(nome)
        print(f"    ({time.time() - t0:.0f} s)")
        if codigo != 0:
            fallos.append(nome)

    if fallos:
        print(f"\n  ✗ falla: {', '.join(fallos)}")
        return 1
    print("\n  ✓ cadea completa: o servido está normalizado, derivado, "
          "marcado e comprobado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
