"""Hierarquia centralizada de excecoes do MediaForge."""

from __future__ import annotations


class MediaForgeError(Exception):
    """Erro base de dominio do MediaForge com mensagem amigavel ao usuario."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        error_code: str = "MEDIAFORGE_ERROR",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(user_message if not details else f"{user_message} ({details})")
        self.user_message = user_message
        self.details = details
        self.error_code = error_code
        self.cause = cause


class ValidationError(MediaForgeError):
    """Entrada invalida fornecida pelo usuario ou formato incompativel."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            user_message,
            details=details,
            error_code="VALIDATION_ERROR",
            cause=cause,
        )


class SecurityError(MediaForgeError):
    """Violacao de politica de seguranca (path traversal, zip slip, URL bloqueada, etc.)."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            user_message,
            details=details,
            error_code="SECURITY_ERROR",
            cause=cause,
        )


class DependencyMissingError(MediaForgeError):
    """Ferramenta externa obrigatoria ausente ou invalida."""

    def __init__(
        self,
        dependency_name: str,
        user_message: str | None = None,
        *,
        details: str = "",
    ) -> None:
        msg = user_message or (
            f"A dependencia obrigatoria '{dependency_name}' nao foi encontrada. "
            "Configure-a em Configuracoes > Dependencias."
        )
        super().__init__(
            msg,
            details=details,
            error_code="DEPENDENCY_MISSING",
        )
        self.dependency_name = dependency_name


class ConversionError(MediaForgeError):
    """Falha durante conversao, processamento multimidia ou manipulacao de arquivos."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            user_message,
            details=details,
            error_code="CONVERSION_ERROR",
            cause=cause,
        )


class DownloadError(MediaForgeError):
    """Falha durante analise ou download de midia autorizada."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            user_message,
            details=details,
            error_code="DOWNLOAD_ERROR",
            cause=cause,
        )


class TaskCancelledError(MediaForgeError):
    """Operacao interrompida por cancelamento solicitado pelo usuario."""

    def __init__(self, user_message: str = "Operacao cancelada pelo usuario.") -> None:
        super().__init__(user_message, error_code="TASK_CANCELLED")


class StorageError(MediaForgeError):
    """Falha de leitura/escrita no banco local ou arquivos de configuracao."""

    def __init__(
        self,
        user_message: str,
        *,
        details: str = "",
        cause: Exception | None = None,
    ) -> None:
        super().__init__(
            user_message,
            details=details,
            error_code="STORAGE_ERROR",
            cause=cause,
        )
