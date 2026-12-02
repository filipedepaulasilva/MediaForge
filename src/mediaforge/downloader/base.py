"""Abstracao desacoplada do motor de download (permite atualizar motor sem alterar UI)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from mediaforge.models.download import AnalyzedMedia, DownloadRequest
from mediaforge.models.task import TaskResult
from mediaforge.services.task_manager import TaskContext


class DownloaderEngine(ABC):
    """Contrato independente para motores de analise e download de midias autorizadas."""

    @abstractmethod
    def analyze_url(self, url: str) -> AnalyzedMedia:
        """Analisa uma URL autorizada e retorna metadados, formatos reais e itens de playlist."""

    @abstractmethod
    def download(self, request: DownloadRequest, ctx: TaskContext) -> TaskResult:
        """Baixa a midia ou playlist selecionada respeitando cancelamento e preservando arquivos existentes."""
