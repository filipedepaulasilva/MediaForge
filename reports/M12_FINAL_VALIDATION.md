# Relatório M12 — Validação Final, Empacotamento e Kit de Homologação (`v1.0.0-rc.2`)

- **Versão**: `1.0.0-rc.2` (`1.0.0rc2`)
- **Branch**: `refactor/dual-interface-audit` (branch `main` preservada intacta em `cd420cf` / `v1.0.0-rc.1`)
- **Data**: 2026-12-02

---

## 1. Gates de Qualidade Executados (Resultados Reais)

| Verificação | Comando | Resultado Real |
| :--- | :--- | :--- |
| Lint (`ruff`) | `.venv\Scripts\ruff.exe check src tests scripts` | **0 erros** (`All checks passed!`) |
| Tipagem estática (`mypy`) | `.venv\Scripts\mypy.exe src` | **0 erros em 101 arquivos-fonte** |
| Análise SAST (`bandit`) | `.venv\Scripts\bandit.exe -c pyproject.toml -r src` | **0 alertas** em 16.770 linhas (High: 0, Medium: 0, Low: 0) |
| Auditoria de CVEs (`pip-audit`) | `.venv\Scripts\pip-audit.exe --desc off` | **0 vulnerabilidades conhecidas** |
| Suíte Unitária + Integração + Segurança + GUI | `.venv\Scripts\pytest.exe --ignore=tests/e2e --cov=mediaforge --cov-fail-under=85` | **149 aprovados, 0 falhas, 0 ignorados** (`172,04 s`) |
| Cobertura de código global (linhas + branches) | `pytest-cov` (`src/mediaforge`) | **86,24%** (meta ≥ 85%) |
| Cobertura do pacote `src/mediaforge/security/` | `pytest-cov` (6 módulos) | **93,87%** (meta ≥ 90%) |
| Suíte E2E nos artefatos empacotados `v1.0.0-rc.2` | `.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v` | **3 aprovados, 0 falhas, 0 ignorados** (`61,03 s`) |
| SBOM e Licenças | `scripts/generate_sbom_and_licenses.py` | **45 runtime, 50 dev, 0 GPL/AGPL** |
| Benchmarks comparativos (`rc.1` vs `rc.2`) | `scripts/run_benchmarks.py` | **Alternância 12,16 ms**, `+0,8 MB` após 20 ciclos, **0 processos órfãos** |

---

## 2. Artefatos Reais `v1.0.0-rc.2` e Preservação de `v1.0.0-rc.1`

### Novos artefatos `v1.0.0-rc.2` (verificados em `dist/release/SHA256SUMS.txt`)
| Artefato | Tamanho Real | SHA-256 Real | Assinatura Digital |
| :--- | :--- | :--- | :--- |
| `dist/MediaForge/MediaForge.exe` (`--onedir`) | `19,79 MB` | `695ee77e7e5f9dda85be1cd130ecedae8797ef43623a6686f631467698ffc8a2` | Não assinado (Authenticode ausente — aviso SmartScreen esperado) |
| `dist/release/MediaForge-v1.0.0-rc.2-windows-x64-portable.zip` | `212,09 MB` | `9cd812414592af28a5e845fb8e3390a0ea545ea08b88dad091b87494580cfdb3` | Verificação via `SHA256SUMS.txt` |
| `dist/release/MediaForge-v1.0.0-rc.2-windows-x64-setup.exe` | `154,53 MB` | `e5b3a1a1b01ebbeb8d4144db48c9b0fe2754c618377e1a7534f4b700628f747c` | Não assinado (Inno Setup 7.1.1; verificação via `SHA256SUMS.txt`) |
| `dist/release/sbom-cyclonedx.json` | CycloneDX 1.5 | Copiado de `reports/sbom-cyclonedx.json` | N/A |

### Artefatos `v1.0.0-rc.1` preservados (não removidos)
- `dist/release/MediaForge-v1.0.0-rc.1-windows-x64-portable.zip` (`211,99 MB`)
- `dist/release/MediaForge-v1.0.0-rc.1-windows-x64-setup.exe` (`154,43 MB`)
- `dist/release/SHA256SUMS-v1.0.0-rc.1.txt`

### Validação E2E real dentro dos binários empacotados
Tanto `dist/MediaForge/MediaForge.exe` quanto o `MediaForge.exe` extraído isoladamente de `MediaForge-v1.0.0-rc.2-windows-x64-portable.zip` executaram com código de saída `0`:
- `--version` → `MediaForge 1.0.0-rc.2`
- `--smoke-test` → abertura, navegação das 6 rotas do Modo Simples e das 12 rotas do Modo Avançado e encerramento limpo (criando `data/mediaforge.db` portátil no ZIP extraído)
- `--self-test-dir` → conversões reais executadas pelo binário congelado:
  - `image`: `OK (img.jpg, img.webp)`
  - `document_and_pdf`: `OK (doc_merged.pdf, 2 pages)`
  - `archive`: `OK (img.7z)`
  - `video_and_audio`: `OK (sample.mkv, sample.mp3)`

---

## 3. Kit de Homologação Manual (`homologacao/`)
Gerado via `scripts/generate_homologation_kit.py`:
- `homologacao/arquivos_teste/`: **16 arquivos sintéticos leves** (`539,1 KB` no total): MP4, MOV, WEBM, WAV, MP3, FLAC, PNG (RGBA com transparência), JPG, DOCX, XLSX, PPTX, 2 PDFs (`documento_parte1.pdf`, `documento_parte2.pdf`), SRT, ZIP e 7Z.
- `homologacao/resultados/.gitkeep`: pasta dedicada para salvar os arquivos convertidos sem misturar com os originais.
- `homologacao/GUIA_DE_TESTES.md`: roteiro prático de **20 testes** cobrindo Modo Simples, alternância em tempo real, Modo Avançado, segurança e modo portátil.
- `homologacao/CHECKLIST.md`: lista de verificação marcável para decisão final de aprovação.
- `homologacao/ABRIR_MEDIAFORGE.ps1`: script de abertura segura sem modificar políticas do Windows.

---

## 4. Transparência sobre Itens Não Validados Automaticamente
1. **Instalação interativa em máquina Windows 10/11 limpa**: o instalador `setup.exe` foi compilado com Inno Setup 7.1.1, teve cabeçalho PE (`MZ`) e SHA-256 validados, mas a instalação interativa de ponta a ponta em um Windows limpo não foi executada automaticamente neste ambiente (requer validação humana).
2. **Download ao vivo do YouTube na internet pública**: os testes automatizados usam servidor HTTP local e validação real de `yt-dlp` + `yt-dlp-ejs` + Deno para evitar flakiness e violação de direitos autorais; o teste ao vivo com mídia autorizada consta como Passo 15 do `homologacao/GUIA_DE_TESTES.md`.
3. **Execução remota do GitHub Actions**: o repositório `filipedepaulasilva/MediaForge` é privado e não há `gh` CLI instalado neste host, portanto o status dos workflows remotos não pôde ser consultado via API anônima — conferir diretamente em `https://github.com/filipedepaulasilva/MediaForge/actions`.
4. **Ferramentas opcionais ausentes no host local** (`LibreOffice`, `Pandoc`, `Tesseract`, `Calibre`, `ImageMagick`, `7-Zip`): validadas por degradação graciosa e testes unitários/mockados, não por binário nativo instalado.
