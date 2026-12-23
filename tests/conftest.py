"""Fixtures compartidas: servidor Moodle falso y datos de ejemplo."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs

import pytest

SITE_INFO: dict[str, Any] = {
    "sitename": "Moovi UVigo",
    "username": "profesor",
    "fullname": "Profesor de Prueba",
    "userid": 42,
    "release": "4.5 (Build: 20241007)",
    "functions": [
        {"name": "core_webservice_get_site_info", "version": "4.5"},
        {"name": "core_enrol_get_users_courses", "version": "4.5"},
    ],
}

COURSES: list[dict[str, Any]] = [
    {
        "id": 101,
        "shortname": "M1",
        "fullname": "Matemáticas I",
        "visible": 1,
        "startdate": 1704067200,
    },
    {
        "id": 102,
        "shortname": "M2",
        "fullname": "Matemáticas II",
        "visible": 0,
        "startdate": 0,
    },
]

CONTENTS: list[dict[str, Any]] = [
    {
        "id": 1,
        "name": "Tema 1",
        "summary": "<p>Introducción</p>",
        "modules": [
            {
                "id": 11,
                "name": "Foro de avisos",
                "modname": "forum",
                "visible": 1,
                "url": "https://moovi.uvigo.gal/mod/forum/view.php?id=11",
            },
            {
                "id": 12,
                "name": "Apuntes",
                "modname": "resource",
                "visible": 0,
            },
        ],
    }
]

PARTICIPANTS: list[dict[str, Any]] = [
    {
        "id": 7,
        "firstname": "Ana",
        "lastname": "Alumna",
        "fullname": "Ana Alumna",
        "groups": [
            {"id": 146, "name": "PROII_1 (Laboratorio)"},
            {"id": 147, "name": "MODALIDAD_GLOBAL"},
        ],
        "roles": [
            {"roleid": 5, "name": "", "shortname": "student", "sortorder": 0}
        ],
        "lastcourseaccess": 1700000000,
        "email": "ana@uvigo.gal",
        "idnumber": "297275",
    },
    {
        "id": 8,
        "firstname": "Profesor",
        "lastname": "Uno",
        "fullname": "Profesor Uno",
        "groups": [{"id": 150, "name": "PROII_A (Teoría)"}],
        "roles": [
            {
                "roleid": 3,
                "name": "",
                "shortname": "editingteacher",
                "sortorder": 0,
            }
        ],
        "lastcourseaccess": 1700000001,
        "email": "profesor@uvigo.gal",
        "idnumber": "123456",
    },
    {
        "id": 9,
        "firstname": "Sin",
        "lastname": "Grupo",
        "fullname": "Sin Grupo",
        "groups": [],
        "roles": [
            {"roleid": 5, "name": "", "shortname": "student", "sortorder": 0}
        ],
        "lastcourseaccess": 0,
        "email": "singrupo@uvigo.gal",
        "idnumber": "654321",
    },
]

ASSIGNMENTS: dict[str, Any] = {
    "courses": [
        {
            "id": 101,
            "assignments": [
                {
                    "id": 501,
                    "name": "Práctica 1",
                    "duedate": 1704067200,
                    "cutoffdate": 0,
                    "grade": 100,
                }
            ],
        }
    ]
}

FORUMS: list[dict[str, Any]] = [
    {
        "id": 2217,
        "course": 101,
        "name": "Foro de novas",
        "type": "news",
        "forcesubscribe": 1,
    },
    {
        "id": 2218,
        "course": 101,
        "name": "Foro xeral",
        "type": "general",
        "forcesubscribe": 0,
    },
]

DISCUSSION_POST: dict[str, Any] = {
    "post": {
        "id": 9001,
        "discussionid": 8001,
        "subject": "Aviso importante",
        "author": {"id": 8, "fullname": "Profesor Uno"},
        "message": "<p>Hola, mundo</p><p>Segundo párrafo</p>",
        "messageformat": 1,
        "timecreated": 1704067200,
        "timemodified": 1704153600,
    },
    "warnings": [],
}

ANNOUNCEMENTS: dict[str, Any] = {
    "discussions": [
        {
            "id": 9001,
            "discussion": 8001,
            "timemodified": 1704067200,
            "name": "Aviso importante",
            "userfullname": "Profesor Uno",
            "created": 1704067200,
            "numreplies": 0,
            "pinned": False,
            "locked": False,
        },
        {
            "id": 9002,
            "discussion": 8002,
            "timemodified": 1704240000,
            "name": "Segundo aviso",
            "userfullname": "Profesor Uno",
            "created": 1704153600,
            "numreplies": 2,
            "pinned": True,
            "locked": False,
        },
    ],
    "warnings": [],
}


def _post(
    post_id: int, parent_id: int | None, author: str, message: str, **extra: Any
) -> dict[str, Any]:
    return {
        "id": post_id,
        "discussionid": 8001,
        "parentid": parent_id,
        "subject": "Aviso importante" if parent_id is None else "Re: Aviso importante",
        "author": {"id": 8, "fullname": author},
        "message": message,
        "messageformat": 1,
        "timecreated": 1704067200 + post_id,
        "timemodified": 1704067200 + post_id,
        "isdeleted": False,
        "isprivatereply": False,
        "attachments": [],
        **extra,
    }


# En orden cronológico: la respuesta 9004 llega después de la 9003 pero cuelga
# de la 9002, así que el orden de lectura del hilo es 9001, 9002, 9004, 9003.
DISCUSSION_POSTS: dict[str, Any] = {
    "posts": [
        _post(
            9001,
            None,
            "Profesor Uno",
            "<p>Hola, mundo</p><p>Segundo párrafo</p>",
            attachments=[
                {
                    "filename": "guia.pdf",
                    "url": "https://moovi.uvigo.gal/pluginfile.php/1/guia.pdf",
                    "filesize": 2048,
                    "mimetype": "application/pdf",
                }
            ],
        ),
        _post(9002, 9001, "Ana Alumna", "<p>Primera respuesta</p>"),
        _post(9003, 9001, "Sin Grupo", "<p>Segunda respuesta</p>"),
        _post(9004, 9002, "Profesor Uno", "<p>Contestación a Ana</p>"),
    ],
    "forumid": 2217,
    "courseid": 101,
    "warnings": [],
}


class FakeMoodle:
    def __init__(self) -> None:
        self.valid_token = "test-token"
        self.username = "profesor"
        self.password = "secreto"
        self.invalid_token_once = False
        self.forbidden: set[str] = set()
        self.server_errors: set[str] = set()
        self.forums: list[dict[str, Any]] = list(FORUMS)
        self.announcements: dict[str, Any] = ANNOUNCEMENTS
        self.discussion_post: dict[str, Any] = DISCUSSION_POST
        self.contents: list[dict[str, Any]] = CONTENTS
        self.files: dict[str, bytes] = {}
        self.requests: list[tuple[str, dict[str, str]]] = []
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}"

    def start(self) -> None:
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:
                pass

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8")
                params = {key: values[0] for key, values in parse_qs(body).items()}
                outer.requests.append((self.path, params))
                if self.path == "/login/token.php":
                    outer._login(self, params)
                elif self.path == "/webservice/rest/server.php":
                    outer._webservice(self, params)
                elif self.path.startswith("/webservice/pluginfile.php/"):
                    outer._file(self, params)
                else:
                    outer._send(self, 404, {"error": "not found"})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def count(self, path: str) -> int:
        return sum(1 for requested, _ in self.requests if requested == path)

    def _login(
        self, handler: BaseHTTPRequestHandler, params: dict[str, str]
    ) -> None:
        if (
            params.get("username") == self.username
            and params.get("password") == self.password
        ):
            self._send(handler, 200, {"token": self.valid_token})
        else:
            self._send(
                handler,
                200,
                {"error": "Invalid login, please try again", "errorcode": "invalidlogin"},
            )

    def _webservice(
        self, handler: BaseHTTPRequestHandler, params: dict[str, str]
    ) -> None:
        if params.get("wstoken") != self.valid_token:
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "invalidtoken",
                    "message": "Invalid token",
                },
            )
            return

        if self.invalid_token_once:
            self.invalid_token_once = False
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "invalidtoken",
                    "message": "Invalid token",
                },
            )
            return

        function = params.get("wsfunction", "")
        if function in self.forbidden:
            self._send(
                handler,
                200,
                {
                    "exception": "webservice_access_exception",
                    "errorcode": "accessexception",
                    "message": "Access control exception",
                },
            )
            return
        if function in self.server_errors:
            self._send(handler, 500, {"error": "boom"})
            return
        if (
            function == "mod_forum_get_discussion_post"
            and params.get("postid") != "9001"
        ):
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "invalidpostid",
                    "message": "Invalid post",
                },
            )
            return

        # Respuestas reales de Moodle para un foro o un hilo que no existen.
        if params.get("forumid") == "999999999":
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "Unable to find forum with id 999999999",
                    "message": "error/Unable to find forum with id 999999999",
                },
            )
            return
        if params.get("discussionid") == "999999999":
            self._send(
                handler,
                200,
                {
                    "exception": "Error",
                    "message": "Call to a member function get_forum_id() on null",
                },
            )
            return

        responses: dict[str, object] = {
            "core_webservice_get_site_info": SITE_INFO,
            "core_enrol_get_users_courses": COURSES,
            "core_course_get_contents": self.contents,
            "core_enrol_get_enrolled_users": PARTICIPANTS,
            "mod_assign_get_assignments": ASSIGNMENTS,
            "mod_forum_get_forums_by_courses": self.forums,
            "mod_forum_get_forum_discussions": self.announcements,
            "mod_forum_get_discussion_post": self.discussion_post,
            "mod_forum_get_discussion_posts": DISCUSSION_POSTS,
        }
        if function not in responses:
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "invalidfunction",
                    "message": function,
                },
            )
            return
        self._send(handler, 200, responses[function])

    def file_url(self, name: str) -> str:
        return f"{self.url}/webservice/pluginfile.php/1/mod_resource/content/1/{name}"

    def _file(
        self, handler: BaseHTTPRequestHandler, params: dict[str, str]
    ) -> None:
        if params.get("token") != self.valid_token or self.invalid_token_once:
            self.invalid_token_once = False
            self._send(
                handler,
                200,
                {
                    "exception": "moodle_exception",
                    "errorcode": "invalidtoken",
                    "message": "Invalid token",
                },
            )
            return
        name = handler.path.split("?", 1)[0].rsplit("/", 1)[-1]
        if name not in self.files:
            self._send(handler, 404, {"error": "not found"})
            return
        body = self.files[name]
        handler.send_response(200)
        handler.send_header("Content-Type", "application/octet-stream")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)

    @staticmethod
    def _send(
        handler: BaseHTTPRequestHandler, status: int, payload: object
    ) -> None:
        body = json.dumps(payload).encode("utf-8")
        handler.send_response(status)
        handler.send_header("Content-Type", "application/json")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)


@pytest.fixture
def fake_moodle() -> FakeMoodle:
    server = FakeMoodle()
    server.start()
    try:
        yield server
    finally:
        server.stop()
