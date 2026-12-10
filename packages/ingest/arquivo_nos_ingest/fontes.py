"""
Rexistro mestre de fontes: carga, validación e lóxica de licenzas.

Este módulo é a porta de entrada legal do sistema. Ningún conector debe
ingerir nada sen pasar por `fonte_utilizable()`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import yaml

RAIZ = Path(__file__).resolve().parents[3]
RUTA_FONTES = RAIZ / "data" / "fontes.yaml"


class Estado(str, Enum):
    VERIFICADA = "verificada"
    BLOQUEADA = "bloqueada"
    PENDENTE = "pendente"
    REXEITADA = "rexeitada"


@dataclass(frozen=True)
class Licenza:
    id: str
    verificada: bool = False
    url_termos: str | None = None
    comercial: bool | None = None
    transformacion: bool | None = None
    redistribucion: bool | None = None
    compartir_igual: bool = False
    atribucion_obrigatoria: str | None = None
    obrigas_extra: tuple[str, ...] = ()

    @classmethod
    def desde_dict(cls, d: dict[str, Any] | None) -> "Licenza":
        d = d or {"id": "descoñecida"}
        return cls(
            id=d.get("id", "descoñecida"),
            verificada=bool(d.get("verificada", False)),
            url_termos=d.get("url_termos"),
            comercial=d.get("comercial"),
            transformacion=d.get("transformacion"),
            redistribucion=d.get("redistribucion"),
            compartir_igual=bool(d.get("compartir_igual", False)),
            atribucion_obrigatoria=d.get("atribucion_obrigatoria"),
            obrigas_extra=tuple(d.get("obrigas_extra", ()) or ()),
        )


@dataclass(frozen=True)
class Fonte:
    id: str
    nome: str
    autoridade: str
    tipo: str
    estado: Estado
    licenza: Licenza
    tema: tuple[str, ...] = ()
    prioridade: int = 9
    endpoint: str | None = None
    bruto: dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def bloqueo(self) -> dict[str, Any] | None:
        return self.bruto.get("bloqueo")

    @property
    def avisos(self) -> list[str]:
        """Todos os campos aviso_* declarados na fonte."""
        return [
            str(v).strip()
            for k, v in self.bruto.items()
            if k.startswith("aviso_") and v
        ]


class RexistroFontes:
    def __init__(self, fontes: list[Fonte], meta: dict[str, Any]):
        self._por_id = {f.id: f for f in fontes}
        if len(self._por_id) != len(fontes):
            raise ValueError("Hai identificadores de fonte duplicados en fontes.yaml")
        self.meta = meta

    def __len__(self) -> int:
        return len(self._por_id)

    def __iter__(self):
        return iter(self._por_id.values())

    def __getitem__(self, fonte_id: str) -> Fonte:
        if fonte_id not in self._por_id:
            raise KeyError(f"Fonte non rexistrada: {fonte_id!r}")
        return self._por_id[fonte_id]

    def por_estado(self, estado: Estado) -> list[Fonte]:
        return [f for f in self if f.estado is estado]

    def por_tema(self, tema: str) -> list[Fonte]:
        return [f for f in self if tema in f.tema]

    @classmethod
    def cargar(cls, ruta: Path | None = None) -> "RexistroFontes":
        ruta = ruta or RUTA_FONTES
        doc = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        fontes = []
        for d in doc["fontes"]:
            fontes.append(
                Fonte(
                    id=d["id"],
                    nome=d["nome"],
                    autoridade=d["autoridade"],
                    tipo=d["tipo"],
                    estado=Estado(d["estado"]),
                    licenza=Licenza.desde_dict(d.get("licenza")),
                    tema=tuple(d.get("tema", ())),
                    prioridade=int(d.get("prioridade", 9)),
                    endpoint=d.get("endpoint"),
                    bruto=d,
                )
            )
        return cls(fontes, doc.get("meta", {}))


# ---------------------------------------------------------------------------
# Porta legal
# ---------------------------------------------------------------------------

class FonteNonUtilizable(RuntimeError):
    """Lánzase cando un conector tenta usar unha fonte que non pasou a porta legal."""


def fonte_utilizable(fonte: Fonte) -> None:
    """
    Porta obrigatoria antes de calquera ingesta.

    Regra do proxecto: non se ingire nada cuxa licenza non fose
    revisada e rexistrada. Falla en alto e cedo, nunca en silencio.
    """
    if fonte.estado is Estado.REXEITADA:
        raise FonteNonUtilizable(
            f"{fonte.id}: fonte rexeitada polos seus termos de uso."
        )
    if fonte.estado is Estado.BLOQUEADA:
        motivo = (fonte.bloqueo or {}).get("motivo", "sen motivo rexistrado")
        raise FonteNonUtilizable(f"{fonte.id}: fonte bloqueada — {motivo}")
    if not fonte.licenza.verificada:
        raise FonteNonUtilizable(
            f"{fonte.id}: a licenza {fonte.licenza.id!r} aínda non foi verificada. "
            "Revisa os termos e marca licenza.verificada: true en data/fontes.yaml."
        )


# ---------------------------------------------------------------------------
# Compatibilidade de licenzas para descargas derivadas (§26)
# ---------------------------------------------------------------------------

# Licenzas con cláusula de compartir igual que NON son intercompatibles entre si.
# Combinar CC BY-SA 4.0 con ODbL nunha mesma descarga derivada obrigaría a
# distribuír o resultado baixo dúas licenzas copyleft mutuamente excluíntes.
FAMILIAS_COPYLEFT = {
    "CC-BY-SA-4.0": "cc-sa",
    "CC-BY-NC-SA-4.0": "cc-sa",   # mesma familia: compatible con BY-SA no NC
    "ODbL-1.0": "odbl",
}

# Licenzas que prohiben transformar a obra. Pódense CITAR e LIGAR, que é o que
# fai a plataforma coas referencias, pero non recortar, mesturar nin derivar.
SEN_DERIVADAS = {"CC-BY-NC-ND-4.0", "CC-BY-ND-4.0"}


@dataclass(frozen=True)
class Ditame:
    compatible: bool
    motivo: str
    atribucions: tuple[str, ...] = ()
    licenza_resultante: str | None = None


def ditame_descarga(licenzas: list[Licenza]) -> Ditame:
    """
    Decide se un conxunto de fontes pode combinarse nunha descarga derivada.

    Non é asesoramento legal: é un garda-raís que impide o erro obvio de
    mesturar copyleft incompatibles, e que xunta as atribucións obrigatorias.
    """
    if not licenzas:
        return Ditame(False, "Non se indicou ningunha licenza.")

    sen_verificar = sorted({l.id for l in licenzas if not l.verificada})
    if sen_verificar:
        return Ditame(
            False,
            "Licenzas sen verificar: " + ", ".join(sen_verificar),
        )

    if any(l.redistribucion is False for l in licenzas):
        culpables = sorted({l.id for l in licenzas if l.redistribucion is False})
        return Ditame(False, "Prohiben a redistribución: " + ", ".join(culpables))

    sen_derivadas = sorted({l.id for l in licenzas if l.id in SEN_DERIVADAS})
    if sen_derivadas:
        return Ditame(
            False,
            "Prohiben as obras derivadas e isto é unha: "
            + ", ".join(sen_derivadas)
            + ". Pódense citar e ligar, non combinar.",
        )

    # O uso comercial está decidido no meta do rexistro (uso_comercial: false).
    # Unha fonte NC entra; o que non pode é entrar sen que quede constancia de
    # que ata o conxunto enteiro a NC.
    nc = sorted({l.id for l in licenzas if l.comercial is False})

    familias = {
        FAMILIAS_COPYLEFT[l.id]
        for l in licenzas
        if l.id in FAMILIAS_COPYLEFT and l.compartir_igual
    }
    if len(familias) > 1:
        return Ditame(
            False,
            "Copyleft incompatibles na mesma descarga derivada: "
            + ", ".join(sorted(familias))
            + ". Sepáraas en descargas distintas.",
        )

    atribucions = tuple(
        sorted({l.atribucion_obrigatoria for l in licenzas if l.atribucion_obrigatoria})
    )
    resultante = None
    if familias:
        resultante = next(
            l.id for l in licenzas if l.id in FAMILIAS_COPYLEFT and l.compartir_igual
        )

    # Se algunha fonte é «non comercial», o resultado tamén o é. Isto non se
    # deduce nin se recorda: dise no ditame, porque é o que despois hai que
    # escribir na descarga. Ver `meta.uso_comercial` en data/fontes.yaml.
    if nc:
        aviso = (
            f" Contén fontes NON COMERCIAIS ({', '.join(nc)}): o resultado "
            f"queda atado a uso non comercial."
        )
        if resultante and "NC" not in resultante:
            resultante = f"{resultante} + NC"
    else:
        aviso = ""

    base = (
        "Combinación admisible." if not familias
        else f"Admisible; a descarga derivada debe distribuírse baixo {resultante}."
    )
    return Ditame(True, base + aviso, atribucions=atribucions,
                  licenza_resultante=resultante)
