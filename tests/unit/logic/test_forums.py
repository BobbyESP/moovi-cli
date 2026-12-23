from __future__ import annotations

from moovi.domain.models import Post
from moovi.logic.services.forums import ForumService


def post(post_id: int, parent_id: int | None = None) -> Post:
    return Post(post_id, 8001, "Asunto", "Autor", parent_id=parent_id)


class FakeSession:
    def __init__(self, posts: list[Post]) -> None:
        self.posts = posts
        self.calls: list[tuple[int, int]] = []

    def discussion_posts(self, discussion_id: int) -> list[Post]:
        assert discussion_id == 8001
        return self.posts

    def forum_discussions(self, forum_id: int, limit: int) -> list[object]:
        self.calls.append((forum_id, limit))
        return []


def ids(posts: list[Post]) -> list[int]:
    return [item.id for item in ForumService(FakeSession(posts)).list_posts(8001)]


def test_each_reply_follows_the_post_it_answers() -> None:
    posts = [post(1), post(2, 1), post(3, 1), post(4, 2), post(5, 4)]

    assert ids(posts) == [1, 2, 4, 5, 3]


def test_posts_with_a_missing_parent_are_kept() -> None:
    assert ids([post(1), post(7, 99), post(8, 7)]) == [1, 7, 8]


def test_very_deep_threads_do_not_overflow() -> None:
    chain = [post(1)] + [post(n, n - 1) for n in range(2, 3000)]

    assert ids(chain) == list(range(1, 3000))


def test_list_discussions_uses_a_default_limit() -> None:
    session = FakeSession([])

    ForumService(session).list_discussions(2217)

    assert session.calls == [(2217, 10)]
