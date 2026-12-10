"""
O rexistro do rexistro: o que sabemos, o que non, e o que tivemos que retirar.

Todo o demais deste sitio conta Galicia. Isto conta **como o contamos**, e é
a única superficie que ningún competidor pode copiar, porque para copiala
habería que ter cometido os mesmos erros e recoñecelos.

Non é unha páxina de créditos. É a resposta a «e por que che vou crer?».

## Tres cousas, e as tres saen de ficheiros e non da man

**As fontes.** As 55 do rexistro, coa súa licenza, quen a verificou e cando.
Non todas están na pantalla: as que si, dise en que peza.

**O baleiro.** `cobertura.py` grava, para cada fonte e cada un dos 313
concellos, se hai algo, se se buscou e non hai nada, ou se non se mirou.
Son miles de afirmacións de ausencia, e aquí resúmense: unha fonte que
cobre o 12 % dise que cobre o 12 %.

**O retirado.** Isto é o que fai a peza. Cada vez que este proxecto publicou
algo que non se sostiña e o quitou, quedou un rastro no dato. Recóllense
eses rastros, non se escriben a man:

  · unha fonte enteira co seu campo `retirada` no rexistro
  · os concellos onde un reconto leva `sen_reconto` porque a busca non
    contaba o que dicía contar
  · as fichas descartadas por contradicirse consigo mesmas, coa razón
  · as figuras que declaran servir menos do que contan

Se algún día se arranxa un deses erros, a lista baixa soa. Se aparece un
novo, sobe soa. Unha páxina de honestidade escrita a man envellece mal.

Escribe `apps/web/public/datos/rexistro.json`.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos, SERVIDO  # noqa: E402

WEB = Datos()
FONTES_YAML = RAIZ / "data" / "fontes.yaml"


def ler(nome: str, obrigatorio: bool = True):
    r = WEB / nome
    if not r.exists():
        if obrigatorio:
            raise SystemExit(f"  x falta {nome}")
        return None
    return json.loads(r.read_text(encoding="utf-8"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        import yaml
    except ImportError:
        print("  x falta pyyaml")
        return 1

    cru = yaml.safe_load(FONTES_YAML.read_text(encoding="utf-8"))
    fontes = cru["fontes"] if isinstance(cru, dict) and "fontes" in cru else cru

    # ── 1. As fontes ─────────────────────────────────────────────────────
    folla = ler("atlas/fontes.json", obrigatorio=False) or {}
    en_pantalla: dict[str, list[str]] = {}
    for chave, p in (folla.get("pezas") or {}).items():
        for fid in (p.get("fontes") or []):
            en_pantalla.setdefault(fid, []).append(p.get("que") or chave)

    lista = []
    for f in fontes:
        lic = f.get("licenza") or {}
        ver = f.get("verificacion") or {}
        lista.append({
            "id": f["id"],
            "nome": f.get("nome"),
            "autoridade": f.get("autoridade"),
            "url": f.get("endpoint"),
            "licenza": lic.get("id"),
            "verificada": bool(lic.get("verificada")),
            "url_termos": lic.get("url_termos"),
            "atribucion": lic.get("atribucion_obrigatoria"),
            "probada_o": ver.get("probada_o"),
            "resultado": ver.get("resultado"),
            "en_pantalla": sorted(set(en_pantalla.get(f["id"], []))),
            # O YAML converte as datas en obxectos e o JSON non os sabe
            # escribir. Pásanse a texto aquí, que é onde se sabe que son.
            "retirada": ({**f["retirada"], "data": str(f["retirada"].get("data") or "")}
                         if f.get("retirada") else None),
        })
    lista.sort(key=lambda x: (not x["en_pantalla"], x["nome"] or ""))

    # ── 2. O baleiro ─────────────────────────────────────────────────────
    cob = ler("cobertura.json")
    pcob, fcob = cob["por_concello"], (cob.get("fontes") or {})
    cobertura = []
    for ch, cfg in fcob.items():
        hai = sum(1 for v in pcob.values() if (v.get(ch) or {}).get("estado") == "hai")
        baleiro = sum(1 for v in pcob.values()
                      if (v.get(ch) or {}).get("estado") == "baleiro")
        sen = len(pcob) - hai - baleiro
        cobertura.append({
            "etiqueta": cfg.get("etiqueta", ch), "chave": ch,
            "hai": hai, "baleiro": baleiro, "sen_mirar": sen,
            "de": len(pcob), "nota": cfg.get("nota"),
        })
    cobertura.sort(key=lambda x: x["hai"])

    # ── 3. O retirado, recollido do dato e non escrito a man ─────────────
    retirado = []

    for f in lista:
        if f["retirada"]:
            r = f["retirada"]
            retirado.append({
                "que": f"A fonte enteira: {f['nome']}",
                "cando": str(r.get("data") or ""),
                "por_que": (r.get("razon") or "").strip(),
                "canto": None,
            })

    # Os recontos que non contaban o que dicían contar.
    for nome in sorted(SERVIDO.glob("*.json")):
        try:
            d = json.loads(nome.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if not isinstance(d, dict):
            continue
        pc = d.get("por_concello")
        if not isinstance(pc, dict):
            continue
        sen_reconto = [k for k, v in pc.items()
                       if isinstance(v, dict) and v.get("sen_reconto")]
        if sen_reconto:
            mostra = next(pc[k]["sen_reconto"] for k in sen_reconto)
            retirado.append({
                "que": f"O reconto de {nome.stem} en varios concellos",
                "cando": str(d.get("actualizado") or ""),
                "por_que": str(mostra)[:300],
                "canto": len(sen_reconto),
            })

    # E a maior de todas, que vive nos ficheiros por concello e non nos
    # resumos: os 22 concellos onde o nome é tamén palabra corrente en
    # castelán e a busca non contaba o que dicía contar.
    marcados: dict[str, list[str]] = {}
    for f in sorted((SERVIDO / "detalle").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        for bloque, v in d.items():
            if isinstance(v, dict) and v.get("sen_reconto"):
                marcados.setdefault(bloque, []).append(str(v["sen_reconto"]))
    for bloque, razons in marcados.items():
        retirado.append({
            "que": f"O reconto do bloque «{bloque}» en varios concellos",
            "cando": "",
            "por_que": razons[0][:300],
            "canto": len(razons),
        })

    # As fichas que se descartaron por contradicirse.
    for f in ("patrimoniogalego.json", "estado-patrimonio.json"):
        d = ler(f, obrigatorio=False)
        for razon, n in ((d or {}).get("descartadas") or {}).items():
            retirado.append({
                "que": f"Fichas de {f.replace('.json', '')}",
                "cando": str((d or {}).get("actualizado") or ""),
                "por_que": razon,
                "canto": n,
            })

    retirado.sort(key=lambda x: -(x["canto"] or 10_000))

    verificadas = sum(1 for f in lista if f["verificada"])
    en_uso = sum(1 for f in lista if f["en_pantalla"])

    saida = {
        "actualizado": dt.date.today().isoformat(),
        "nota": "Todo o demais deste sitio conta Galicia. Isto conta como a "
                "contamos, e é a resposta a por que nos habías de crer.",
        "nota_metodo": "Nada desta páxina está escrito a man. As fontes saen "
                       "do rexistro, o baleiro sae das comprobacións por "
                       "concello, e o retirado sae do rastro que cada erro "
                       "deixou no propio dato. Se un se arranxa, a lista "
                       "baixa soa.",
        "fontes": {"n": len(lista), "verificadas": verificadas,
                   "en_pantalla": en_uso, "lista": lista},
        "cobertura": cobertura,
        "retirado": retirado,
    }
    (WEB / "rexistro.json").write_text(
        json.dumps(saida, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"  {len(lista)} fontes no rexistro · {verificadas} coa licenza "
          f"verificada · {en_uso} na pantalla")
    print(f"  {len(cobertura)} fontes seguidas concello a concello")
    print(f"\n  {len(retirado)} cousas retiradas, coa súa razón:")
    for r in retirado[:8]:
        n = f"{r['canto']:,} " if r["canto"] else ""
        print(f"      {n}{r['que'][:46]:<48} {r['por_que'][:64]}")
    if len(retirado) > 8:
        print(f"      e {len(retirado) - 8} máis")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
