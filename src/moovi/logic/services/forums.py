"""Caso de uso de lectura de foros: foros, hilos y mensajes."""

from __future__ import annotations

from collections.abc import Sequence

from moovi.domain.models import Discussion, Forum, Post
from moovi.logic.session import MoodleSession

DEFAULT_DISCUSSIONS_LIMIT = 10


class ForumService:
    def __init__(self, session: MoodleSession) -> None:
        self._session = session

    def list_forums(self, course_id: int) -> list[Forum]:
        return self._session.course_forums(course_id)

    def list_discussions(
        self, forum_id: int, *, limit: int = DEFAULT_DISCUSSIONS_LIMIT
    ) -> list[Discussion]:
        return self._session.forum_discussions(forum_id, limit)

    def list_posts(self, discussion_id: int) -> list[Post]:
        """Mensajes del hilo, con cada respuesta detrás del mensaje que contesta."""
        return _thread_order(self._session.discussion_posts(discussion_id))


def _thread_order(posts: Sequence[Post]) -> list[Post]:
    """Recorre el árbol en profundidad, respetando el orden entre hermanos.

    Un mensaje cuyo padre no está en la respuesta se trata como raíz para no
    perderlo.
    """
    known = {post.id for post in posts}
    replies: dict[int | None, list[Post]] = {}
    for post in posts:
        parent = post.parent_id if post.parent_id in known else None
        replies.setdefault(parent, []).append(post)

    ordered: list[Post] = []
    pending = replies.get(None, [])[::-1]
    while pending:
        post = pending.pop()
        ordered.append(post)
        pending.extend(replies.get(post.id, [])[::-1])
    return ordered
