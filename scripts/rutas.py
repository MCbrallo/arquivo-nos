"""
Onde vive cada cousa: o que baixa o navegador e o que só le a cadea.

`apps/web/public/datos` chegou a ter 210 MB, dos que **183 eran entrada da
cadea que o navegador non pide nunca**. Non sobraba nada (todo tiña quen o
lese) pero estaba no sitio equivocado: todo o que hai en `public/` vai no
paquete que se despregue, así que a toponimia enteira, o DOG enteiro e o
patrimonio en bruto viaxaban a produción para que non os baixase ninguén.

Aquí distínguense as dúas cousas:

    SERVIDO   apps/web/public/datos     o que o navegador pode pedir
    ENTRADA   data/silver               o que só le a cadea

E `onde()` resolve un nome ao seu sitio, para que ningún guión teña que
sabelo. Se mañá se move outro directorio, cámbiase `SO_ENTRADA` e xa está.

**O que non cambia é o dato.** Isto é unha mudanza de armario: os mesmos
ficheiros, o mesmo contido e as mesmas comprobacións. O que cambia é que
non se publican tres directorios que ninguén ía abrir.
"""

from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SERVIDO = RAIZ / "apps" / "web" / "public" / "datos"
ENTRADA = RAIZ / "data" / "silver"

# Os tres grandes. Son entrada da cadea e ningunha páxina os pide:
#
#   toponimia/   118 MB   538.222 topónimos por concello. O atlas serve unha
#                         mostra en `atlas/micro.json` e a ficha parroquial
#                         serve o seu recorte; o bruto non o baixa ninguén.
#   dog.json      29 MB   O Diario Oficial enteiro. A interface le
#                         `dog-resumo.json` e `detalle/{ine}.json`.
#   patrimonio/   12 MB   Os 64.397 puntos con coordenada. O atlas debuxa
#                         unha mostra por tipoloxía en `atlas/capas.json`.
SO_ENTRADA = {"toponimia", "dog.json", "patrimonio"}


def onde(nome: str) -> Path:
    """A ruta dun ficheiro ou directorio de datos, no sitio que lle toque.

    Acepta tanto «dog.json» coma «toponimia/15001.geojson»: mírase sempre a
    primeira peza do camiño, que é a que decide.
    """
    cabeza = str(nome).replace("\\", "/").split("/", 1)[0]
    return (ENTRADA if cabeza in SO_ENTRADA else SERVIDO) / nome


def entrada(nome: str) -> bool:
    """Se este nome vive fóra do que se serve."""
    return str(nome).replace("\\", "/").split("/", 1)[0] in SO_ENTRADA


class Datos:
    """Compórtase coma o directorio de datos, pero sabe onde está cada cousa.

    Existe para non tocar os cen sitios que fan `WEB / "algo"`. O que cambia
    non é como se escribe unha ruta: é a que devolve, segundo o nome viva no
    que se serve ou na entrada da cadea.

    Todo o demais delega no directorio servido, que é onde vai o groso: así
    `WEB.glob("*.json")`, `WEB.iterdir()` ou `WEB.exists()` seguen falando do
    que se publica, que é o que esas chamadas querían dicir desde sempre.
    """

    def __truediv__(self, nome) -> Path:
        return onde(str(nome))

    def __getattr__(self, atributo):
        return getattr(SERVIDO, atributo)

    def __fspath__(self) -> str:
        return str(SERVIDO)

    def __str__(self) -> str:
        return str(SERVIDO)

    def __repr__(self) -> str:
        return f"Datos({SERVIDO})"
