"""Utilidades de texto para presentación."""

from __future__ import annotations

import re
from html.parser import HTMLParser

_LINK_SCHEMES = ("http://", "https://", "mailto:")

_BLOCK_TAGS = frozenset(
    {
        "br",
        "p",
        "div",
        "li",
        "tr",
        "ul",
        "ol",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "blockquote",
        "pre",
    }
)


def html_to_text(value: str, *, references: bool = False) -> str:
    """Convierte HTML a texto conservando saltos de párrafo.

    Con ``references`` no se pierde lo que solo está en atributos: añade la URL
    de los enlaces que no la muestran y marca las imágenes.
    """
    if not value:
        return ""
    parser = _TextExtractor(references=references)
    parser.feed(value)
    parser.close()
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in "".join(parser.parts).splitlines()
    ]
    return "\n".join(line for line in lines if line)


def flatten_text(value: str) -> str:
    """Convierte un texto multilínea en una sola línea."""
    return " ".join(value.split())


class _TextExtractor(HTMLParser):
    def __init__(self, *, references: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._references = references
        # Enlace abierto: destino y posición en `parts` donde empieza su texto.
        self._link: tuple[str, int] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")
        if not self._references:
            return
        attributes = dict(attrs)
        if tag == "a":
            href = (attributes.get("href") or "").strip()
            if href.startswith(_LINK_SCHEMES):
                self._link = (href, len(self.parts))
        elif tag == "img":
            alt = (attributes.get("alt") or "").strip()
            self.parts.append(f"[imagen: {alt}]" if alt else "[imagen]")

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link is not None:
            href, start = self._link
            self._link = None
            shown = "".join(self.parts[start:])
            bare = re.sub(r"^(https?://|mailto:)", "", href).rstrip("/")
            if bare not in shown:
                self.parts.append(f" ({href.removeprefix('mailto:')})")
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)
