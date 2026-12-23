"""Comandos de lectura de foros."""

from __future__ import annotations

import argparse

from moovi.cli.commands.arguments import positive_id
from moovi.cli.context import Services
from moovi.cli.formats.base import Formatter
from moovi.cli.tables import DiscussionsTable, ForumsTable, PostsTable
from moovi.logic.services.forums import DEFAULT_DISCUSSIONS_LIMIT


def register(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    common: argparse.ArgumentParser,
) -> None:
    forums = subparsers.add_parser(
        "forums",
        parents=[common],
        help="Listar los foros de un curso",
    )
    forums.add_argument("course_id", type=positive_id, metavar="COURSE_ID")
    forums.set_defaults(handler=_forums)

    discussions = subparsers.add_parser(
        "discussions",
        parents=[common],
        help="Listar los hilos de un foro",
    )
    discussions.add_argument("forum_id", type=positive_id, metavar="FORUM_ID")
    discussions.set_defaults(handler=_discussions)

    posts = subparsers.add_parser(
        "posts",
        parents=[common],
        help="Leer los mensajes de un hilo",
    )
    posts.add_argument("discussion_id", type=positive_id, metavar="DISCUSSION_ID")
    posts.set_defaults(handler=_posts)


def _forums(
    args: argparse.Namespace, services: Services, formatter: Formatter
) -> int:
    items = services.forums.list_forums(args.course_id)
    formatter.render(ForumsTable(items[: getattr(args, "limit", None)]))
    return 0


def _discussions(
    args: argparse.Namespace, services: Services, formatter: Formatter
) -> int:
    limit = getattr(args, "limit", None) or DEFAULT_DISCUSSIONS_LIMIT
    items = services.forums.list_discussions(args.forum_id, limit=limit)
    formatter.render(DiscussionsTable(items))
    return 0


def _posts(
    args: argparse.Namespace, services: Services, formatter: Formatter
) -> int:
    items = services.forums.list_posts(args.discussion_id)
    formatter.render(PostsTable(items[: getattr(args, "limit", None)]))
    return 0
