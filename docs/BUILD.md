# Guia de Compilação e Empacotamento — MediaForge

O **MediaForge** utiliza **PyInstaller em modo `--onedir`** (obrigatório para conformidade LGPLv3 do PySide6/Qt e LGPLv2.1 do `py7zr`, mantendo DLLs soltas e substituíveis, sem UPX nem ofuscação).

## Modalidades de Distribuição
1. **Instalador Windows x64**: `dist/release/MediaForge-v<versao>-windows-x64-setup.exe` (via Inno Setup 6/7)
2. **Versão Portátil x64**: `dist/release/MediaForge-v<versao>-windows-x64-portable.zip` (com `portable.marker`)
3. **Código-fonte**: instalação reproduzível via `uv.lock` / `requirements.lock`

## Gerar Build Completo Localmente
```powershell
.venv\Scripts\python.exe scripts\build_release.py
```

O script executa automaticamente (preservando artefatos de versões anteriores em `dist/release/`):
1. PyInstaller usando `installer/mediaforge.spec` (`--onedir`, excluindo `QtWebEngine`, `Qt3D`, `QtQuick` não usados).
2. Inclusão dos avisos legais (`LICENSE`, `THIRD_PARTY_NOTICES.md`, `licenses/`, `installer/mediaforge.spec`).
3. Inclusão de binários essenciais legalmente redistribuíveis presentes em `.tools/` (**Deno MIT** e **FFmpeg LGPL-shared**, nunca builds GPL).
4. Validação real do executável empacotado (`MediaForge.exe --version` e `MediaForge.exe --smoke-test` navegando Modo Simples e Modo Avançado).
5. Geração do arquivo portátil ZIP (`MediaForge-v<versao>-windows-x64-portable.zip`) com `portable.marker`.
6. Compilação do instalador Windows (`installer/mediaforge.iss`) via `ISCC.exe` (Inno Setup 6/7), caso instalado.
7. Geração de hashes SHA-256 (`SHA256SUMS.txt`) e cópia do SBOM atualizado (`reports/sbom-cyclonedx.json`).

Em seguida, valide as conversões reais dentro do executável e do portátil ZIP com:
```powershell
.venv\Scripts\pytest.exe tests/e2e/test_packaged_app.py -v
```

## Aviso Sobre Assinatura Digital e SmartScreen
Builds abertas sem certificado comercial Authenticode podem exibir um aviso do **Microsoft Defender SmartScreen** na primeira execução. Nunca declaramos assinatura digital quando o artefato não estiver assinado com certificado válido. Os usuários devem sempre conferir o hash SHA-256 publicado em `SHA256SUMS.txt`.

## Substituição das Bibliotecas LGPL (Conformidade PySide6 / Qt)
Para substituir as bibliotecas Qt/PySide6 em uma distribuição `--onedir`:
1. Instale a versão desejada de `PySide6` em um ambiente Python compatível.
2. Substitua os arquivos `.dll`/`.pyd` correspondentes dentro de `_internal/PySide6` e `_internal/shiboken6`, ou reconstrua o pacote com `pyinstaller installer/mediaforge.spec`.
