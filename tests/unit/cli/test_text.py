from __future__ import annotations

import pytest

from moovi.cli.text import html_to_text


def test_references_are_off_by_default() -> None:
    html = '<p><a href="https://uvigo.gal/x">aquí</a> <img alt="logo"></p>'

    assert html_to_text(html) == "aquí"


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ('<a href="https://uvigo.gal/x">aquí</a>', "aquí (https://uvigo.gal/x)"),
        ('<a href="https://uvigo.gal/x/">uvigo.gal/x</a>', "uvigo.gal/x"),
        ('<a href="mailto:a@uvigo.gal">escríbeme</a>', "escríbeme (a@uvigo.gal)"),
        ('<a href="mailto:a@uvigo.gal">a@uvigo.gal</a>', "a@uvigo.gal"),
        ('<a href="#seccion">arriba</a>', "arriba"),
        ('<img src="x.png">', "[imagen]"),
        ('<img src="x.png" alt="Horario">', "[imagen: Horario]"),
        (
            '<a href="https://uvigo.gal/x"><img alt="cartel"></a>',
            "[imagen: cartel] (https://uvigo.gal/x)",
        ),
    ],
)
def test_references_keep_link_targets_and_images(html: str, expected: str) -> None:
    assert html_to_text(html, references=True) == expected
