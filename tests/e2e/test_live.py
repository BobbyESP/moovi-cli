"""Tests contra una instancia real de Moovi. Desactivados por defecto."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.live


def _skip_unless_enabled() -> None:
    if os.environ.get("MOOVI_E2E") != "1":
        pytest.skip("Define MOOVI_E2E=1 para ejecutar los tests live")
    if not (ROOT / ".env").exists():
        pytest.skip("Falta .env en la raíz del repositorio")


def test_live_whoami() -> None:
    _skip_unless_enabled()

    result = subprocess.run(
        [sys.executable, "-m", "moovi", "whoami"],
        cwd=str(ROOT),
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert "USUARIO:" in result.stdout


def test_live_courses() -> None:
    _skip_unless_enabled()

    result = subprocess.run(
        [sys.executable, "-m", "moovi", "courses", "--json"],
        cwd=str(ROOT),
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().startswith("[")


def _live_json(*args: str) -> list[dict]:
    result = subprocess.run(
        [sys.executable, "-m", "moovi", *args, "--json"],
        cwd=str(ROOT),
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_live_forum_thread() -> None:
    _skip_unless_enabled()

    for course in _live_json("courses"):
        for forum in _live_json("forums", str(course["id"])):
            if not forum["num_discussions"]:
                continue
            discussions = _live_json("discussions", str(forum["id"]))
            if not discussions:
                continue
            posts = _live_json("posts", str(discussions[0]["id"]))
            assert posts[0]["id"] == discussions[0]["post_id"]
            assert posts[0]["parent_id"] is None
            return
    pytest.skip("No hay ningún hilo visible en los cursos de la cuenta")
