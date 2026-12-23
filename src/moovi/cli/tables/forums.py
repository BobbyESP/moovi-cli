"""Tablas de foros, hilos y mensajes."""

from __future__ import annotations

import textwrap
from collections.abc import Sequence

from moovi.cli.tables.base import Column, RichValue, Table
from moovi.cli.text import flatten_text, html_to_text
from moovi.domain.models import Discussion, Forum, Post

_MESSAGE_WIDTH = 72
_MAX_INDENT_LEVELS = 6


class ForumsTable(Table):
    def __init__(self, forums: Sequence[Forum]) -> None:
        self._forums = forums

    @property
    def columns(self) -> Sequence[Column]:
        return [
            Column("id", "ID"),
            Column("name", "NOMBRE"),
            Column("type", "TIPO"),
            Column("num_discussions", "HILOS"),
            Column("force_subscribe", "SUSCRIPCIÓN FORZOSA", table=False),
        ]

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        return [
            (
                forum.id,
                forum.name,
                forum.type,
                forum.num_discussions,
                forum.force_subscribe,
            )
            for forum in self._forums
        ]

    @property
    def single_row(self) -> bool:
        return False


class DiscussionsTable(Table):
    def __init__(self, discussions: Sequence[Discussion]) -> None:
        self._discussions = discussions

    @property
    def columns(self) -> Sequence[Column]:
        return [
            Column("id", "ID"),
            Column("post_id", "MENSAJE INICIAL", table=False),
            Column("subject", "ASUNTO"),
            Column("author", "AUTOR"),
            Column("created", "CREADO", table=False),
            Column("modified", "ÚLTIMA ACTIVIDAD"),
            Column("num_replies", "RESPUESTAS"),
            Column("pinned", "FIJADO", table=False),
            Column("locked", "BLOQUEADO", table=False),
        ]

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        return [
            (
                discussion.id,
                discussion.post_id,
                discussion.subject,
                discussion.author,
                discussion.created,
                discussion.modified,
                discussion.num_replies,
                discussion.pinned,
                discussion.locked,
            )
            for discussion in self._discussions
        ]

    @property
    def single_row(self) -> bool:
        return False


class PostsTable(Table):
    """Mensajes de un hilo, en el orden en que se leen.

    Espera que cada respuesta venga detrás de su mensaje padre.
    """

    def __init__(self, posts: Sequence[Post]) -> None:
        self._posts = posts

    @property
    def columns(self) -> Sequence[Column]:
        return [
            Column("id", "ID"),
            Column("parent_id", "RESPONDE A", table=False),
            Column("discussion_id", "HILO", table=False),
            Column("author", "AUTOR"),
            Column("created", "FECHA"),
            Column("modified", "MODIFICADO", table=False),
            Column("subject", "ASUNTO", table=False),
            Column("message_format", "FORMATO", table=False, csv=False),
            Column("message", "MENSAJE", csv_key="message_text"),
            Column("message_text", "TEXTO", table=False, csv=False),
            Column("attachments", "ADJUNTOS", table=False),
            Column("deleted", "BORRADO", table=False),
            Column("private_reply", "PRIVADO", table=False),
        ]

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        depths: dict[int, int] = {}
        rows: list[Sequence[object]] = []
        for post in self._posts:
            parent = post.parent_id
            depth = depths[parent] + 1 if parent in depths else 0
            depths[post.id] = depth
            text = _plain_text(post)
            rows.append(
                (
                    post.id,
                    post.parent_id,
                    post.discussion_id,
                    _author_value(post, depth),
                    post.created,
                    post.modified,
                    post.subject,
                    post.message_format,
                    _message_value(post, text, is_root=depth == 0),
                    text,
                    _attachments_value(post),
                    post.deleted,
                    post.private_reply,
                )
            )
        return rows

    @property
    def single_row(self) -> bool:
        return False


def _author_value(post: Post, depth: int) -> RichValue:
    indent = "  " * (min(depth, _MAX_INDENT_LEVELS) - 1) + "↳ " if depth else ""
    private = " (privado)" if post.private_reply else ""
    return RichValue(
        raw=post.author,
        text=f"{indent}{post.author or '—'}{private}",
        csv_text=post.author,
    )


def _plain_text(post: Post) -> str:
    if post.message_format == 1:
        return html_to_text(post.message, references=True)
    return post.message


def _message_value(post: Post, text: str, *, is_root: bool) -> RichValue:
    # La tabla humana no tiene columna de asunto: encabeza el mensaje inicial.
    lines = [post.subject] if is_root and post.subject else []
    lines.extend(text.splitlines())
    if post.attachments:
        names = ", ".join(file.name for file in post.attachments)
        lines.append(f"Adjuntos: {names}")
    return RichValue(
        raw=post.message,
        text="\n".join(
            wrapped
            for line in lines
            # Las URL no se parten, para poder copiarlas.
            for wrapped in textwrap.wrap(
                line,
                _MESSAGE_WIDTH,
                break_long_words=False,
                break_on_hyphens=False,
            )
        ),
        csv_text=flatten_text(text),
    )


def _attachments_value(post: Post) -> RichValue:
    names = [file.name for file in post.attachments]
    return RichValue(
        raw=post.attachments,
        text=", ".join(names),
        csv_text=";".join(names),
    )
