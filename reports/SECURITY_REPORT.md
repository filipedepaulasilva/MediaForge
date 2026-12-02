# Relatório de Segurança — MediaForge

- **Versão auditada**: `1.0.0-rc.1`
- **Data**: `2026-12-02`

## 1. Análise Estática (SAST — Bandit)
- **Comando**: `bandit -c pyproject.toml -r src`
- **Resultado**: **0 alertas** (0 High, 0 Medium, 0 Low), sem uso de `# nosec`.
- **Achados encontrados e corrigidos durante M7**:
  1. `B202` (High — `z7.extractall` em `archive_engine.py`): substituído por `z7.extract(path=stage, targets=target_names)` extraindo exclusivamente os alvos previamente validados por `validate_archive_members()`.
  2. `B310` (Medium ×4 — `urllib.request.urlopen` em `dependency_manager.py`, `update_service.py`, `ocr_engine.py`): migrado para `requests.get(..., timeout=..., stream=True)` com TLS verificado via `certifi` + validação prévia de esquema HTTPS e allowlist de domínios oficiais do GitHub.
  3. `B607` (Low ×2 — caminho parcial `explorer.exe` em `formatters.py`): substituído por caminho absoluto resolvido a partir de `%WINDIR%\explorer.exe`.

## 2. Auditoria de Dependências (SCA — `pip-audit`)
- **Comando**: `pip-audit --desc off`
- **Resultado**: **`No known vulnerabilities found`** em todas as 98 dependências resolvidas em `uv.lock`.

## 3. Controles de Segurança Validados por Testes Automatizados
Cobertura da camada crítica `src/mediaforge/security/`: **94.1%** (meta mínima: 90%).

| Vetor de Ameaça | Controle Implementado | Status de Teste |
| :--- | :--- | :--- |
| Sobrescrita/perda de arquivos originais | Staging `.mediaforge.tmp` + validação independente + `os.replace` atômico + resolução de colisões `arquivo (1).ext` | Aprovado |
| Exclusão acidental de arquivos do usuário | `safe_remove_temp_file()` recusa remover qualquer arquivo sem marcador `.mediaforge.tmp` | Aprovado |
| Injeção de comandos / shell | `shell=False` estrito, rejeição de comandos string e bytes nulos (`\x00`), encerramento da árvore de processos | Aprovado |
| Zip Slip / Path Traversal / UNC / ADS | `validate_member_target()` bloqueia `..`, `/etc/passwd`, `C:\...`, `\\server\share`, `:` e `\x00` antes de extrair | Aprovado (incl. ataque ZIP real) |
| Links simbólicos e hardlinks maliciosos | Rejeição de symlinks/hardlinks/dispositivos em ZIP, TAR, 7Z e RAR | Aprovado (incl. ataque TAR real) |
| Archive bombs | Limites de contagem de entradas, tamanho por arquivo, tamanho total, taxa de compressão e leitura em streaming | Aprovado |
| Executáveis disfarçados e extensões falsas | Detecção de magic bytes (`MZ`/PE, `ELF` e 31 assinaturas conhecidas) | Aprovado |
| Injeção de fórmulas em CSV (DDE/Excel) | `sanitize_csv_cell()` neutraliza `=`, `+`, `-`, `@`, `\t`, `\r` preservando números negativos legítimos | Aprovado |
| Vazamento de segredos em logs | `LogRedactorFilter` redige senhas, tokens, Bearer, query params e flags `-p` | Aprovado |
| Execução de macros / DRM / paywalls | Macros nunca executadas; EPUBs com DRM e plataformas DRM bloqueados; sem `cookiesfrombrowser` nem `remote_components` | Aprovado |

## 4. Riscos Residuais Documentados
- **Assinatura digital Authenticode**: os binários open source gerados localmente não possuem certificado comercial EV; o Windows Defender SmartScreen pode exibir aviso na primeira execução. Os usuários devem validar o hash SHA-256 em `SHA256SUMS.txt`.
- **Motores externos opcionais**: ferramentas instaladas separadamente pelo usuário (LibreOffice, Calibre, Pandoc, Tesseract, 7-Zip) dependem das atualizações de segurança de seus respectivos mantenedores.
- **YouTube em rede externa**: testes automatizados validam URL policy, opções seguras do `yt-dlp` e download real em servidor HTTP local; validação contra o YouTube ao vivo depende de mídia pública autorizada em rede externa durante a validação manual.
