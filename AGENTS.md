# AGENTS.md — Guia Operacional do MediaForge

## Visão Geral
O **MediaForge** é um aplicativo desktop open source para Windows 10/11 x64 escrito em Python + PySide6, reunindo conversão universal de arquivos, ferramentas de PDF/imagens/multimídia/arquivos compactados e gerenciador de downloads local (`yt-dlp`).

## Regras Inegociáveis
1. **Segurança dos arquivos do usuário acima de tudo**:
   - Nunca alterar ou excluir arquivos originais automaticamente.
   - Sempre escrever em arquivo temporário exclusivo do MediaForge (`.mediaforge.tmp`) e promover via movimentação atômica somente após validação da saída.
   - Sempre resolver colisões de nomes (`arquivo (1).ext`, `arquivo (2).ext`).
   - Nunca usar `shell=True` em `subprocess`.
   - Sempre validar contra Zip Slip, Path Traversal, symlinks maliciosos e archive bombs.
   - Nunca executar macros de documentos nem remover DRM ou quebrar senhas.
2. **Transparência técnica**:
   - A matriz central em `src/mediaforge/core/format_registry.py` é a **única fonte de verdade** para formatos, conversões e `docs/FORMAT_COMPATIBILITY.md`.
   - Nunca anunciar codecs ou ferramentas indisponíveis no ambiente real.
   - Nunca declarar uma feature concluída sem teste verificável.
3. **Idioma e estilo**:
   - Código, identificadores e nomes de arquivos/classes/funções em inglês.
   - Comentários no código, documentação em português (`README.md`, `docs/*.md`), relatórios e commits em português do Brasil (com `README.en.md` em inglês).
   - Interface bilíngue (`pt_BR` padrão + `en_US`).
4. **Arquitetura limpa**:
   - Sem lógica de negócio dentro dos widgets em `src/mediaforge/ui/`.
   - Operações pesadas sempre executadas fora da thread da UI via `TaskManager` (`QThreadPool` / `QRunnable` / `SubprocessRunner`).
   - Modo instalado (`%LOCALAPPDATA%\MediaForge`) vs Modo portátil (`portable.marker` / pasta gravável junto ao executável).

## Comandos Úteis
```powershell
# Testes
.venv\Scripts\pytest

# Cobertura
.venv\Scripts\pytest --cov=mediaforge --cov-report=term-missing

# Lint e tipagem
.venv\Scripts\ruff check src tests scripts
.venv\Scripts\mypy src

# Segurança
.venv\Scripts\bandit -c pyproject.toml -r src
.venv\Scripts\pip-audit

# Executar aplicativo
.venv\Scripts\python -m mediaforge
```

## Estado Persistente
Consulte sempre `docs/PROJECT_STATE.md` antes de retomar o trabalho.
