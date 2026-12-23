from __future__ import annotations

from moovi.cli.tables import PostsTable
from moovi.domain.models import Post, RemoteFile


def cell(table: PostsTable, row: int, key: str) -> object:
    keys = [column.key for column in table.columns]
    return table.rows[row][keys.index(key)]


def test_posts_table_indents_replies_and_keeps_clean_text() -> None:
    long_word_line = "palabra " * 30
    table = PostsTable(
        [
            Post(1, 8, "Asunto", "Profesor", message="<p>Hola</p>"),
            Post(
                2,
                8,
                "Re: Asunto",
                "Ana",
                parent_id=1,
                message=f"<p>{long_word_line}</p>",
                attachments=(RemoteFile("a.pdf", "https://x/a.pdf"),),
            ),
            Post(3, 8, "Re: Asunto", "Profesor", parent_id=2, private_reply=True),
        ]
    )

    assert cell(table, 0, "author").text == "Profesor"
    assert cell(table, 1, "author").text == "↳ Ana"
    assert cell(table, 2, "author").text == "  ↳ Profesor (privado)"
    assert cell(table, 2, "author").raw == "Profesor"

    assert cell(table, 0, "message").text == "Asunto\nHola"
    reply = cell(table, 1, "message")
    assert "Re: Asunto" not in reply.text
    assert reply.text.endswith("Adjuntos: a.pdf")
    assert max(len(line) for line in reply.text.splitlines()) <= 72
    assert reply.csv_text == long_word_line.strip()
    assert cell(table, 1, "message_text") == long_word_line.strip()


def test_posts_table_does_not_split_urls() -> None:
    url = "https://moovi.uvigo.gal/mod/forum/discuss.php?d=" + "1" * 80
    table = PostsTable([Post(1, 8, "", "Ana", message=f"<p>Mira {url}</p>")])

    assert cell(table, 0, "message").text == f"Mira\n{url}"


def test_posts_table_marks_a_missing_author() -> None:
    table = PostsTable([Post(1, 8, "Asunto", "", deleted=True)])

    assert cell(table, 0, "author").text == "—"
    assert cell(table, 0, "author").raw == ""
