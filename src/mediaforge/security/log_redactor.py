"""Redacao automatica de dados sensiveis antes da gravacao em logs."""

from __future__ import annotations

import logging
import re

# Padroes comuns de segredos, tokens, senhas em CLI e credenciais em URLs
_REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Credenciais embutidas em URLs: https://user:pass@host
    (
        re.compile(r"(https?://[^/\s:@]+):([^/\s@]+)@", re.IGNORECASE),
        r"\1:[REDACTED]@",
    ),
    # Parametros de query sensiveis em URLs
    (
        re.compile(
            r"([?&](?:token|key|api_key|apikey|sig|signature|password|passwd|pwd|auth|secret|access_token)=)([^&\s]+)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]",
    ),
    # Pares chave=valor ou chave: valor em mensagens
    (
        re.compile(
            r"(\b(?:password|passwd|pwd|secret|token|api_key|apikey|authorization|bearer|cookie)\b\s*[:=]\s*)(['\"]?)([^\s,'\"&;]+)\2",
            re.IGNORECASE,
        ),
        r"\1\2[REDACTED]\2",
    ),
    # Flag de senha do 7-Zip (-pSENHA)
    (
        re.compile(r"(\s-p)([^\s]+)"),
        r"\1[REDACTED]",
    ),
    # Tokens Bearer
    (
        re.compile(r"\b(Bearer\s+)([A-Za-z0-9\-._~+/]+=*)", re.IGNORECASE),
        r"\1[REDACTED]",
    ),
)


def redact_sensitive_text(text: str) -> str:
    """Substitui segredos, senhas e tokens conhecidos por [REDACTED]."""
    if not text:
        return text
    sanitized = text
    for pattern, replacement in _REDACTION_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class LogRedactorFilter(logging.Filter):
    """Filtro de logging que sanitiza mensagem e argumentos antes de gravar."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            redacted = redact_sensitive_text(rendered)
            record.msg = redacted
            record.args = ()
        except Exception:
            record.msg = redact_sensitive_text(str(record.msg))
            record.args = ()
        return True
