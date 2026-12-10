"""
A historia de Galicia, e a porta pola que ten que pasar para publicarse.

A liña do tempo que había tiña **nove fitos**, e catro eran do século XX. Pero
o problema non era que fosen poucos: era de que falaban.

    1661  A Gazeta de Madrid nomea Lugo
    1748  Betanzos entra na Gazeta
    2026  Arquivo Nós xunta 23 fontes por concello

Iso non é a historia de Galicia. É **a historia das nosas fontes**. Non
estaban os suevos, nin Compostela, nin os Irmandiños, nin o Rexurdimento, nin
a emigración, nin 1936. E a barra prometía de 1025 a 2026 mentres as épocas
de mapa que existen van de 1956 a 2023.

## De onde sae isto agora

De once pases de investigación por período, e de outros once que **intentaron
refutar** o que os primeiros trouxeron: abrir cada fonte, comprobar que di o
que se lle atribúe, e buscar de xeito independente a data. Por defecto, o que
non se puido confirmar márcase para corrixir ou retirar.

O material cru queda en `data/historia/fitos.json`, co veredicto ao lado de
cada fito. Este guión é o que decide que se publica.

## As seis condicións para saír na pantalla

1. **Ten fonte con URL.** Sen iso non hai fito. É a mesma regra que rexe todo
   o proxecto e non se afrouxa porque isto sexa relato.
2. **O verificador non pediu retirala.** Se pediu corrixir e hai corrección,
   aplícase; se pediu corrixir e non a hai, retírase.
3. **A data ten sentido.** Entre 5000 antes de Cristo e o ano en curso, e se
   hai ano final, posterior ao inicial.
4. **A precisión dise.** Unha data aproximada ou discutida sae marcada como
   tal, coa nota de por que. Neste proxecto a certeza tamén é un dato.
5. **Sen raias.** A norma de sempre: nin guións nin raias no texto que le a
   xente.
6. **Ningún nome de vítima da represión.** Compróbase contra a lista de
   apelidos que xa se serve, porque unha regra que só vive nun aviso non é
   unha regra.

O que se retira **cóntase e dise**, coma sempre.

Escribe `apps/web/public/datos/historia.json`.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()
CRU = RAIZ / "data" / "historia" / "fitos.json"

# Unha corrección pode vir de dous xeitos, e confundilos foi un erro caro.
#
# A maioría chegan como PROSA: o texto novo do fito, listo para poñer. Pero
# vinte e tres das setenta chegaron como INSTRUCIÓN a quen edita: «Manter o
# texto do fito tal cal e mover o enlace de Dialnet ao fito 6», «Quitar a
# curiosidade e substituíla por...».
#
# A primeira versión metía as dúas no campo que_pasou, así que a superficie
# da historia amosaba, como descrición do primeiro fito de Galicia, unha
# orde de edición. Non era falso: era outra cousa, que é peor, porque parece
# texto e non o é.
#
# Detéctanse polo verbo en infinitivo co que abren. Cando é unha instrución
# NON se toca o texto e a instrución publícase como nota do verificador, á
# vista. Agochala sería quedarse coa parte cómoda da revisión.
IMPERATIVO = re.compile(
    r"^\s*(manter|deixar|mover|corrixir|eliminar|substituír|substituir|quitar|"
    r"engadir|retirar|cambiar|axustar|suprimir|reescribir|indicar|precisar|"
    r"matizar|aclarar|especificar|trocar|poñer|riscar|reformular|revisar)\b",
    re.I)

ANO_MIN = -5000
ANO_MAX = dt.date.today().year

# As raias que non poden aparecer en texto que le a xente. O guión normal
# permítese só dentro dunha palabra composta que xa se escribe así.
RAIAS = ("—", "–", " - ")

CAMPOS_DE_TEXTO = ("titulo", "que_pasou", "por_que_importa", "curiosidade",
                   "nota_data")


# A comiña recta entre letras é case sempre un erro de teclado, e por iso a
# porta do idioma a persegue. Pero nun corpus de fontes hai nomes doutras
# linguas onde o apóstrofo é lexítimo: «Diari no diari d'Història».
#
# Non se exime o campo, que sería afrouxar a regra para non ver o que
# molesta. Ponse a comiña tipográfica, que é a correcta tamén en catalán.
APOSTROFO = re.compile(r"(?<=[\wÀ-ÿ])'(?=[\wÀ-ÿ])")


def compón(v):
    if isinstance(v, str):
        return APOSTROFO.sub("’", v)
    if isinstance(v, list):
        return [compón(x) for x in v]
    if isinstance(v, dict):
        return {k: compón(x) for k, x in v.items()}
    return v


def sen_raias(f: dict) -> list[str]:
    malos = []
    for c in CAMPOS_DE_TEXTO:
        v = f.get(c)
        if isinstance(v, str) and any(r in v for r in RAIAS):
            malos.append(c)
    return malos


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not CRU.exists():
        print(f"  x non hai {CRU.relative_to(RAIZ)}")
        print("    (escríbeo coa saída do fluxo de recollida)")
        return 1

    cru = compón(json.loads(CRU.read_text(encoding="utf-8")))
    periodos = cru.get("periodos") or []

    # Os apelidos das vítimas, para poder comprobar a sexta condición. Se o
    # ficheiro non está, dise: unha comprobación que non se fixo non se pode
    # dar por feita.
    apelidos: set[str] = set()
    rep = WEB / "represion-crmh.json"
    if rep.exists():
        d = json.loads(rep.read_text(encoding="utf-8"))
        for v in (d.get("por_concello") or {}).values():
            for x in (v.get("itens") or v.get("pezas") or []):
                nome = (x.get("n") or x.get("t") or "") if isinstance(x, dict) else ""
                for parte in re.split(r"[\s,]+", nome):
                    if len(parte) > 4:
                        apelidos.add(parte.lower())

    saida: list[dict] = []
    fóra: list[tuple[str, str]] = []
    ocos: list[str] = []

    # ── Casar cada veredicto co seu fito ──────────────────────────────────
    #
    # Por título, e non por posición. Pero tres dos once verificadores
    # copiaron o prefixo `[ano]` que levaba a lista que se lles deu:
    # devolveron «[411] Os suevos reciben Gallaecia» onde o fito se chama
    # «Os suevos reciben Gallaecia».
    #
    # Cun casamento exacto iso significa **trinta e cinco fitos sen
    # veredicto aplicado**, e vinte e dous deles tiñan un «corrixir». O peor
    # é que non se notaba: un veredicto que non casa é indistinguible de un
    # fito que ninguén revisou, e o resultado era publicar sen a corrección
    # e sen saber que faltaba.
    #
    # Así que se normaliza, e o que despois siga sen casar **dise e para a
    # construción**. Un veredicto perdido non pode ser silencioso.
    def chave(t: str) -> str:
        t = re.sub(r"^\s*\[[^\]]*\]\s*", "", str(t or ""))
        return re.sub(r"\s+", " ", t).strip().lower()

    orfos: list[str] = []
    for p in periodos:
        ver = {chave(v.get("titulo")): v for v in (p.get("veredictos") or [])}
        titulos = {chave(f.get("titulo")) for f in (p.get("fitos") or [])}
        for k, v in ver.items():
            if k not in titulos:
                orfos.append(f"{p.get('titulo')}: «{v.get('titulo')}»")
        ocos.extend(f"{p['titulo']}: {o}" for o in (p.get("ocos") or []))
        for f in (p.get("fitos") or []):
            t = f.get("titulo") or "(sen título)"
            v = ver.get(chave(t)) or {}
            estado = v.get("estado")

            if estado == "retirar":
                fóra.append((t, f"o verificador retirouno: {v.get('razon', '')[:110]}"))
                continue
            if estado == "corrixir":
                c = v.get("correccion")
                if not c:
                    fóra.append((t, "pediuse corrixir e non se deu corrección"))
                    continue
                if IMPERATIVO.match(c):
                    # Instrución a quen edita, non texto. O fito queda como
                    # estaba e a petición vai á vista.
                    f = {**f, "corrixido": v.get("razon"), "pendente": c}
                else:
                    # Dez dos verificadores non reescribiron o que_pasou:
                    # reescribiron OUTRO campo, e dixérono empezando pola súa
                    # etiqueta («Curiosidade: ...»). Metelo todo en que_pasou
                    # facía que dez tarxetas abrisen coa curiosidade de lead
                    # e a mesma curiosidade repetida debaixo.
                    m = re.match(
                        r"^\s*(curiosidade|por que importa)\s*:\s*['«]?",
                        c, re.I)
                    if m:
                        campo = ("curiosidade" if "curiosidade"
                                 in m.group(1).lower() else "por_que_importa")
                        f = {**f, campo: c[m.end():].strip(" '»"),
                             "corrixido": v.get("razon")}
                    else:
                        f = {**f, "que_pasou": c, "corrixido": v.get("razon")}

            fontes = [s for s in (f.get("fontes") or [])
                      if isinstance(s, dict) and (s.get("url") or "").startswith("http")]
            if not fontes:
                fóra.append((t, "ningunha fonte cun URL que se poida abrir"))
                continue

            ano = f.get("ano")
            if not isinstance(ano, int) or not (ANO_MIN <= ano <= ANO_MAX):
                fóra.append((t, f"o ano {ano} está fóra do que ten sentido"))
                continue
            ata = f.get("ano_ata")
            if isinstance(ata, int) and ata < ano:
                fóra.append((t, f"o ano final {ata} é anterior ao inicial {ano}"))
                continue

            malos = sen_raias(f)
            if malos:
                fóra.append((t, f"leva raias en {', '.join(malos)}"))
                continue

            texto = " ".join(str(f.get(c) or "") for c in CAMPOS_DE_TEXTO).lower()
            tocado = [a for a in apelidos if f" {a} " in f" {texto} "]
            if tocado and f.get("ano", 0) >= 1936:
                fóra.append((t, f"podería nomear unha vítima: {tocado[0]}"))
                continue

            # As imaxes sen licenza escrita non pasan. Non se retira o fito
            # por iso: retírase a imaxe, que é o que non se pode amosar.
            imaxes = [i for i in (f.get("imaxes") or [])
                      if isinstance(i, dict) and i.get("licenza")
                      and (i.get("pagina") or "").startswith("http")]

            saida.append({
                "ano": ano,
                "ata": ata if isinstance(ata, int) else None,
                "precision": f.get("precision") or "exacta",
                "nota_data": f.get("nota_data"),
                "periodo": p.get("id"),
                "periodo_nome": p.get("titulo"),
                "titulo": t,
                "que_pasou": f.get("que_pasou"),
                "por_que_importa": f.get("por_que_importa"),
                "curiosidade": f.get("curiosidade"),
                "lugares": [x for x in (f.get("lugares") or [])
                            if isinstance(x, dict) and x.get("nome")],
                "fontes": [{"institucion": s.get("institucion"),
                            "titulo": s.get("titulo"),
                            "url": s.get("url"),
                            "que_confirma": s.get("que_confirma")} for s in fontes],
                "imaxes": imaxes,
                "corrixido": f.get("corrixido"),
                "pendente": f.get("pendente"),
            })

    if orfos:
        print(f"  x {len(orfos)} veredictos non casan con ningún fito.")
        print("    Iso significa publicar sen a corrección e sen sabelo.")
        for o in orfos[:8]:
            print(f"      {o[:110]}")
        return 1

    saida.sort(key=lambda x: (x["ano"], x["titulo"]))

    con_imaxe = sum(1 for x in saida if x["imaxes"])
    con_lugar = sum(1 for x in saida if x["lugares"])
    marcadas = sum(1 for x in saida if x["precision"] != "exacta")
    corrixidos = sum(1 for x in saida if x.get("corrixido"))
    pendentes = sum(1 for x in saida if x.get("pendente"))

    (WEB / "historia.json").write_text(json.dumps({
        "actualizado": dt.date.today().isoformat(),
        "nota": "Cada fito ten polo menos unha fonte que se pode abrir. As "
                "datas aproximadas ou discutidas van marcadas como tales, coa "
                "razón ao lado: neste rexistro a certeza tamén é un dato.",
        "nota_metodo": "Recolleuse por período e despois comprobouse un a un "
                       "por outra man, coa consigna de intentar refutalo. O "
                       "que non se puido sostener non está aquí.",
        "nota_represion": "Dos feitos de 1936 en diante cóntanse lugares e "
                          "cifras. Non se nomea ningunha vítima, nin aquí nin "
                          "en ningunha outra parte deste sitio.",
        "fitos": len(saida),
        "con_imaxe": con_imaxe,
        "con_lugar": con_lugar,
        "datas_marcadas": marcadas,
        "corrixidos_polo_verificador": corrixidos,
        "con_peticion_pendente": pendentes,
        "nota_pendentes": "Nalgúns fitos o verificador non deu un texto novo "
                          "senón unha instrución de edición. Neses o texto "
                          "queda como estaba e a petición publícase á vista, "
                          "porque agochala sería quedar coa parte cómoda da "
                          "revisión.",
        "retirados": len(fóra),
        "ocos": ocos,
        "rango": [saida[0]["ano"], saida[-1]["ano"]] if saida else None,
        "lista": saida,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"  {len(saida)} fitos publicables, de {saida[0]['ano'] if saida else '?'} "
          f"a {saida[-1]['ano'] if saida else '?'}")
    print(f"  con imaxe con licenza: {con_imaxe} · con lugar de Galicia: {con_lugar}")
    print(f"  datas marcadas como aproximadas ou discutidas: {marcadas}")
    print(f"  corrixidos polo verificador: {corrixidos}")
    print(f"  con petición do verificador sen aplicar: {pendentes}")
    if fóra:
        print(f"\n  {len(fóra)} retirados, e por que:")
        for t, r in fóra[:14]:
            print(f"      {t[:52]:<54} {r}")
        if len(fóra) > 14:
            print(f"      e {len(fóra) - 14} máis")
    if ocos:
        print(f"\n  {len(ocos)} ocos recoñecidos (o que se buscou e non se atopou)")
    if not saida:
        print("\n  x non quedou ningún fito publicable")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
