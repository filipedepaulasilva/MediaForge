# Como Contribuir — MediaForge

Obrigado pelo interesse em contribuir com o **MediaForge**!

## Princípios do Projeto
- **Local-first e privacidade absoluta**: nunca introduzir telemetria, anúncios, contas obrigatórias ou envio de arquivos do usuário para servidores externos.
- **Segurança dos arquivos**: arquivos originais do usuário nunca devem ser modificados ou excluídos automaticamente; toda escrita usa staging temporário (`.mediaforge.tmp`) e movimentação atômica com resolução de colisões.
- **Transparência técnica**: toda nova conversão deve ser registrada na matriz única em `src/mediaforge/core/format_registry.py` e sincronizada em `docs/FORMAT_COMPATIBILITY.md` via `scripts/generate_matrix.py`.
- **Licenciamento compatível**: o código próprio é MIT; novas dependências Python empacotadas não devem introduzir licenças GPL ou AGPL.

## Preparando o Ambiente
```powershell
git clone https://github.com/filipedepaulasilva/MediaForge.git
cd MediaForge
uv sync --extra dev
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py
```

## Padrões de Código e Commits
- Código, classes, funções e arquivos em **inglês**; comentários e documentação em **português do Brasil** (com `README.en.md` em inglês).
- Commits seguindo **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `build:`, `ci:`).

## Validação Antes do Pull Request
```powershell
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pytest.exe --cov=mediaforge
```
