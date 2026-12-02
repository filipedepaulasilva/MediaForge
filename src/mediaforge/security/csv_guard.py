"""Protecao contra injecao de formulas (CSV/Formula Injection) em exportacoes tabulares."""

from __future__ import annotations

import re
from typing import Any

# Caracteres que planilhas (Excel/Calc) interpretam como inicio de formula
_DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_PURE_NUMBER_RE = re.compile(r"^[+-]?\d+(?:[.,]\d+)?$")


def sanitize_csv_cell(
    value: Any,
    *,
    enabled: bool = True,
    preserve_numbers: bool = True,
) -> str:
    """Neutraliza celulas potencialmente perigosas contra injecao de formulas em CSV/TSV."""
    if value is None:
        return ""

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)

    text = str(value)
    if not enabled or not text:
        return text

    stripped_leading = text.lstrip(" ")
    if not stripped_leading:
        return text

    if preserve_numbers and _PURE_NUMBER_RE.match(stripped_leading):
        return text

    if text[0] in _DANGEROUS_PREFIXES or stripped_leading[0] in _DANGEROUS_PREFIXES:
        return f"'{text}"
    return text


def sanitize_csv_row(
    row: list[Any] | tuple[Any, ...],
    *,
    enabled: bool = True,
    preserve_numbers: bool = True,
) -> list[str]:
    """Aplica saneamento contra injecao de formulas a toda uma linha tabular."""
    return [
        sanitize_csv_cell(cell, enabled=enabled, preserve_numbers=preserve_numbers)
        for cell in row
    ]
