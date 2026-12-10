"""
Patrimonio Galego: o catálogo que fixo a xente.

13.844 fichas de hórreos, cruceiros, fontes, muíños, pombais e igrexas,
levantadas unha a unha por veciñas e veciños. É a única fonte deste proxecto
que non ten detrás nin unha institución nin un contrato, e por iso mesmo
cobre o que ningunha outra cobre: o patrimonio pequeno, o que non chega a
BIC e desaparece sen que ninguén o anote.

Cada ficha trae tipo de ben, concello, parroquia, lugar, cronoloxía,
descrición, propiedade, uso actual, estado de conservación e coordenadas. E
trae unha cousa que non ten ningunha fonte oficial: **se o ben está en
perigo agora mesmo**, contestado por quen o foi ver.

## Como se colle, e por que tarda

O índice sae da REST de WordPress de cen en cen: 139 peticións e está.
Pero a REST devolve o contido baleiro, porque o tema garda os campos á parte,
así que os datos de verdade só están no HTML de cada ficha. Son 13.844
páxinas, e o robots.txt pide dez segundos entre peticións. Respéctase, así
que a colleita leva unhas 39 horas.

Por iso vai por partes e retómase: cada ficha que se resolve escríbese no
acto en `fichas.jsonl`, e ao arrincar sáltanse as que xa están. Se se corta
a luz, retómase onde quedou.

## Licenza

Permiso expreso da asociación por correo (xullo de 2026) para usar os datos
citando a fonte. Uso non comercial, que é o deste proxecto. Atribución
obrigatoria: «Patrimonio Galego · patrimoniogalego.net».
"""

from __future__ import annotations

import datetime as dt
import html as _html
import json
import re
import time
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "patrimoniogalego"
BASE = "https://patrimoniogalego.net/index.php"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
AGARDA = 10.0  # o que pide o seu robots.txt, e cúmprese

# O nome do campo na ficha → a chave coa que se garda.
CAMPOS = {
    "Tipo de ben": "tipo",
    "Parroquia": "parroquia",
    "Lugar": "lugar",
    "Outra denominación do ben": "outro_nome",
    "Cronoloxía": "cronoloxia",
    "Propiedade": "propiedade",
    "Uso actual": "uso",
    "Código no Catálogo da Xunta": "codigo_xunta",
    "Categoría do Ben": "categoria",
    "Tradición oral": "tradicion_oral",
    "Historia recente do ben": "historia_recente",
    "Referencias bibliográficas": "bibliografia",
    "Ten camiño de acceso?": "acceso",
    "Está cuberto de maleza": "maleza",
    "Está afectado por algunha obra": "obra",
    "Estado de conservación": "conservacion",
    "Atópase en perigo nestes momentos?": "perigo",
    "Latitude": "lat",
    "Lonxitude": "lon",
}


def _limpar(t: str) -> str:
    """HTML fóra, espazos xuntos, e a coma solta que deixan os campos."""
    t = re.sub(r"<br\s*/?>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = _html.unescape(t)
    return re.sub(r"\s+", " ", t).strip().strip(",").strip()


def _campo(h: str, etiqueta: str) -> str:
    """O valor que segue a `<b>etiqueta: </b>` ata o seguinte campo."""
    m = re.search(
        re.escape(etiqueta) + r"\s*:?\s*</b>\s*:?(.*?)(?=<b>|<h3>|<em>|</div>)",
        h, re.S)
    return _limpar(m.group(1)) if m else ""


def analizar(h: str) -> dict:
    """Unha ficha en HTML → un dicionario. Sen rede, para poder probalo."""
    d: dict = {}
    for etiqueta, chave in CAMPOS.items():
        v = _campo(h, etiqueta)
        if v:
            d[chave] = v

    m = re.search(r"Concello\s*:\s*</b>\s*<a[^>]*>(.*?)</a>", h, re.S)
    if m:
        d["concello"] = _limpar(m.group(1))
    m = re.search(r'category/comarcas/([^/"]+)/([^/"]+)/', h)
    if m:
        d["comarca_slug"], d["concello_slug"] = m.group(1), m.group(2)

    m = re.search(r"Descrición\s*:?\s*</b>(.*?)(?=<b>Fotogrametría|<h3>)", h, re.S)
    if m:
        d["descricion"] = _limpar(m.group(1))

    m = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S)
    if m:
        d["n"] = _limpar(m.group(1))

    fotos = re.findall(r"<img src='([^']+files_mf[^']+)'", h)
    if fotos:
        # As miniaturas veñen con prefixo `th_`; gárdase o orixinal tamén.
        d["fotos"] = list(dict.fromkeys(fotos))[:6]

    for chave in ("lat", "lon"):
        if chave in d:
            try:
                d[chave] = round(float(d[chave]), 6)
            except ValueError:
                d.pop(chave)
    return d


def _indice(c: httpx.Client, agarda: float) -> list[dict]:
    """Todas as fichas que existen, coa súa ligazón. 139 peticións."""
    saida, paxina = [], 1
    while True:
        r = c.get(f"{BASE}/wp-json/wp/v2/posts",
                  params={"per_page": 100, "page": paxina,
                          "_fields": "id,link,title,date,categories"})
        if r.status_code != 200:
            break
        lote = r.json()
        if not lote:
            break
        saida.extend({"id": p["id"], "url": p["link"],
                      "titulo": _limpar(p["title"]["rendered"]),
                      "data": p.get("date", "")[:10],
                      "cats": p.get("categories", [])} for p in lote)
        total = int(r.headers.get("x-wp-totalpages") or 0)
        print(f"  índice: páxina {paxina}/{total} ({len(saida):,} fichas)",
              flush=True)
        if total and paxina >= total:
            break
        paxina += 1
        time.sleep(agarda)
    return saida


def ingerir_patrimoniogalego(raiz: Path, rexistro: RexistroFontes | None = None,
                             agarda: float = AGARDA,
                             tope: int | None = None) -> dict:
    """Colle o catálogo enteiro. Retomable: chámese as veces que faga falla."""
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    destino = raiz / "data" / "bronze" / FONTE_ID / "corrente"
    destino.mkdir(parents=True, exist_ok=True)
    idx_f, fichas_f = destino / "indice.json", destino / "fichas.jsonl"

    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        if idx_f.exists():
            indice = json.loads(idx_f.read_text(encoding="utf-8"))
            print(f"  índice xa colleitado: {len(indice):,} fichas", flush=True)
        else:
            indice = _indice(c, agarda)
            tmp = idx_f.with_suffix(".tmp")
            tmp.write_text(json.dumps(indice, ensure_ascii=False),
                           encoding="utf-8")
            tmp.replace(idx_f)

        feitas: set[int] = set()
        if fichas_f.exists():
            with fichas_f.open(encoding="utf-8") as fh:
                for liña in fh:
                    try:
                        feitas.add(json.loads(liña)["id"])
                    except Exception:
                        pass
        pendentes = [p for p in indice if p["id"] not in feitas]
        if tope:
            pendentes = pendentes[:tope]
        print(f"  {len(feitas):,} feitas · {len(pendentes):,} pendentes "
              f"(~{len(pendentes) * agarda / 3600:.1f} h)", flush=True)

        erros = 0
        with fichas_f.open("a", encoding="utf-8") as fh:
            for i, p in enumerate(pendentes, 1):
                try:
                    r = c.get(p["url"])
                    r.encoding = "utf-8"
                    if r.status_code != 200:
                        raise RuntimeError(f"HTTP {r.status_code}")
                    d = analizar(r.text)
                    d["id"], d["url"], d["data"] = p["id"], p["url"], p["data"]
                    if not d.get("n"):
                        d["n"] = p["titulo"]
                except Exception as e:  # a ficha que falla anótase e séguese
                    erros += 1
                    d = {"id": p["id"], "url": p["url"], "erro": str(e)[:120]}
                fh.write(json.dumps(d, ensure_ascii=False) + "\n")
                fh.flush()
                if i % 100 == 0:
                    print(f"  {i:,}/{len(pendentes):,} · {erros} erros",
                          flush=True)
                time.sleep(agarda)

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "no_indice": len(indice),
        "fichas": len(feitas) + len(pendentes) - erros,
        "erros": erros,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
