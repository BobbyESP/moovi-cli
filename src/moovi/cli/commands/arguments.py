"""Tipos de argumento compartidos por los comandos."""

from __future__ import annotations

import argparse


def positive_id(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"'{value}' no es un número entero"
        ) from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("el id debe ser mayor que cero")
    return number
