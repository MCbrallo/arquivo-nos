"""
Cosechador OAI-PMH de Hispana — o fondo de Galiciana por vía indirecta.

O OAI da propia Galiciana está caído; Hispana (Ministerio de
Cultura) agrega os seus 341.359 rexistros no set `gal` e o seu OAI-PMH
funciona. Este módulo cosecha con resumptionToken a bronze.

A colleita é ACOUTADA por deseño: o parámetro max_paxinas impide que unha
proba se converta nunha descarga de 340 MB sen querer. A colleita completa
farase cando haxa onde indexala (OpenSearch, Fase 4); mentres, cada lote
queda en bronze con hash e reanudable co token gardado.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "hispana-oai"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
PAUSA_S = 1.0     # entre peticións: é un agregador público, non un CDN


def _token(xml: str) -> str | None:
    m = re.search(r"<resumptionToken[^>]*>([^<]+)</resumptionToken>", xml)
    return m.group(1).strip() if m else None


def _token_previo(raiz: Path, set_spec: str) -> str | None:
    """Token de continuación da última colleita deste set, se o hai."""
    base = raiz / "data" / "bronze" / FONTE_ID
    lotes = sorted(base.glob(f"*-{set_spec}"))
    for lote in reversed(lotes):
        mf = lote / "manifesto.json"
        if mf.exists():
            token = json.loads(mf.read_text(encoding="utf-8")).get("token_para_continuar")
            if token:
                return token
    return None


def cosechar(
    raiz: Path,
    set_spec: str = "gal",
    max_paxinas: int = 20,
    continuar: bool = True,
    rexistro: RexistroFontes | None = None,
) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    base = fonte.endpoint
    assert base
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / (
        instante.strftime("%Y-%m-%dT%H%M%SZ") + f"-{set_spec}"
    )
    destino.mkdir(parents=True, exist_ok=True)

    paxinas = 0
    rexistros = 0
    # Continúa onde quedou a última colleita: sen isto, cada execución
    # volvería empezar polos mesmos 100 primeiros rexistros.
    token: str | None = _token_previo(raiz, set_spec) if continuar else None
    if token:
        print(f"    (continuando coa colleita anterior do set {set_spec})", flush=True)
    total_declarado: int | None = None

    interrompida = None
    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        while paxinas < max_paxinas:
            params = (
                {"verb": "ListRecords", "resumptionToken": token}
                if token
                else {"verb": "ListRecords", "metadataPrefix": "oai_dc", "set": set_spec}
            )
            # Hispana tarda ás veces >2 min nunha páxina con token: tres
            # intentos con espera crecente antes de renderse. Se aínda así
            # falla, gárdase o token e a colleita queda REANUDABLE, non rota.
            r = None
            for intento in range(3):
                try:
                    r = c.get(base, params=params)
                    r.raise_for_status()
                    break
                except (httpx.TimeoutException, httpx.HTTPStatusError) as e:
                    if intento == 2:
                        interrompida = f"{type(e).__name__} tras 3 intentos"
                    else:
                        time.sleep(10 * (intento + 1))
            if r is None or interrompida:
                break

            xml = r.content.decode("utf-8", errors="replace")
            if "<error" in xml[:2000]:
                raise RuntimeError(f"OAI devolveu erro: {xml[:400]}")

            (destino / f"paxina-{paxinas:04d}.xml").write_bytes(r.content)
            paxinas += 1
            rexistros += xml.count("<record>")
            if total_declarado is None:
                m = re.search(r'completeListSize="(\d+)"', xml)
                total_declarado = int(m.group(1)) if m else None

            token = _token(xml)
            if not token:
                break
            time.sleep(PAUSA_S)

    manifesto = {
        "fonte": fonte.id,
        "set": set_spec,
        "cosechado_o": instante.isoformat(timespec="seconds"),
        "paxinas": paxinas,
        "rexistros": rexistros,
        "total_declarado_polo_servidor": total_declarado,
        "completa": token is None and interrompida is None,
        "interrompida_por": interrompida,
        # Co token gardado, a próxima colleita continúa onde quedou esta.
        "token_para_continuar": token,
        "sha256_ultima": hashlib.sha256(r.content).hexdigest() if r is not None else None,
        "nota": "Só metadatos Dublin Core. Os obxectos dixitais teñen cada un "
                "a súa licenza propia e non se descargan aquí.",
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
