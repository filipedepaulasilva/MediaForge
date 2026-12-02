# Guia de Desenvolvimento — MediaForge

## Pré-requisitos
- Windows 10 ou Windows 11 x64
- Python 3.12+ (testado e validado em CPython 3.14.7 x64)
- [uv](https://docs.astral.sh/uv/) (ou `venv` + `pip`)
- Git

## Configuração Inicial do Ambiente
```powershell
git clone https://github.com/filipedepaulasilva/MediaForge.git
cd MediaForge
uv sync --extra dev
```

Para obter localmente (dentro de `.tools/`, ignorado pelo Git) os builds oficiais de FFmpeg LGPL-shared e Deno com verificação SHA-256 para testes reais de integração:
```powershell
.venv\Scripts\python.exe scripts\bootstrap_dev_tools.py
```

## Executando o Aplicativo em Desenvolvimento
```powershell
# Modo normal (dados em %LOCALAPPDATA%\MediaForge)
.venv\Scripts\python.exe -m mediaforge

# Modo portátil forçado
.venv\Scripts\python.exe -m mediaforge --portable

# Smoke test automatizado (navega pelas 11 telas e fecha com código 0)
.venv\Scripts\python.exe -m mediaforge --smoke-test
```

## Sincronização de Artefatos Derivados
- **Matriz de formatos** (`docs/FORMAT_COMPATIBILITY.md` a partir de `FormatRegistry`):
  ```powershell
  .venv\Scripts\python.exe scripts\generate_matrix.py
  ```
- **Ícones e logotipo** (`.ico` multi-resolução e `.png` a partir do `.svg`):
  ```powershell
  .venv\Scripts\python.exe scripts\generate_assets.py
  ```
- **SBOM CycloneDX 1.5 e relatórios de licenças**:
  ```powershell
  .venv\Scripts\python.exe scripts\generate_sbom_and_licenses.py
  ```

## Qualidade e Testes
```powershell
.venv\Scripts\ruff.exe check src tests scripts
.venv\Scripts\mypy.exe src
.venv\Scripts\bandit.exe -c pyproject.toml -r src
.venv\Scripts\pip-audit.exe --desc off
.venv\Scripts\pytest.exe --cov=mediaforge --cov-report=term-missing
```
