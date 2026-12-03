# Relatório de Segurança — MediaForge v1.0.0-rc.2

- **Data**: 2026-12-02
- **Escopo**: Código-fonte (`src/mediaforge/`), dependências (`uv.lock` / `requirements.lock`), empacotamento Windows x64 e Interface Dupla (`Modo Simples` + `Modo Avançado`).

---

## 1. Resultados das Auditorias Automatizadas

| Controle / Ferramenta | Resultado Real | Detalhes |
| :--- | :--- | :--- |
| **Bandit (SAST)** | **0 alertas** | `16.770` linhas analisadas (`pyproject.toml`, High: 0, Medium: 0, Low: 0, `#nosec`: 0) |
| **pip-audit (CVEs)** | **0 vulnerabilidades** | Todos os 45 pacotes runtime e 50 dev verificados |
| **Suíte de Segurança (`tests/security/`)** | **67/67 aprovados** | Inclui 12 novos testes de regressão M10 + teste de abertura segura M11 |
| **Cobertura `src/mediaforge/security/`** | **93,87%** | Meta ≥ 90% superada |
| **Subprocessos seguros (`shell=True`)** | **0 ocorrências** | Todas as execuções usam lista de argumentos com `shell=False` |
| **Vazamento de segredos / caminhos pessoais** | **0 ocorrências** | Logs rotativos + Diagnóstico Avançado + exportação passam por `redact_sensitive_text` / `sanitize_diagnostic_text` |

---

## 2. Garantias Mantidas Igualmente no Modo Simples e no Modo Avançado
O Modo Simples **nunca** reduz nem desativa controles de segurança:
1. **Preservação absoluta dos arquivos originais**: nenhum arquivo de entrada é alterado ou apagado automaticamente.
2. **Escrita atômica com staging exclusivo**: toda saída grava em `.mediaforge.tmp` (ou `.mf_dl_<hash>.mediaforge.tmp` no Downloader), valida existência/tamanho/estrutura e só promove após sucesso.
3. **Prevenção contra sobrescrita**: colisões de nomes recebem sufixo incremental `arquivo (1).ext`, `arquivo (2).ext`.
4. **Abertura segura pós-operação (`open_file_safely`)**: ao clicar em **Abrir arquivo** no banner de conclusão, extensões executáveis (`.exe`, `.bat`, `.cmd`, `.com`, `.msi`, `.ps1`, `.vbs`, `.js`, `.jse`, `.scr`, `.pif`, `.dll`) **nunca** são executadas — apenas selecionadas no Windows Explorer.
5. **Defesa contra arquivos maliciosos**: validação de 33 assinaturas de magic bytes (bloqueando PE/ELF disfarçados), bloqueio de Zip Slip, Path Traversal, symlinks maliciosos, archive bombs (razão de compressão, número de entradas e tamanho total) e CSV Formula Injection.
6. **Hardening de Rede e Downloader (`url_policy.py`)**:
   - Bloqueio de protocolos perigosos (`file://`, `javascript:`, `ftp://`, `data:`).
   - Bloqueio de destinos locais/privados e variantes SSRF adicionadas em M10: `127.0.0.1`, `localhost`, `0.0.0.0`, `::`, endereços link-local/cloud metadata (`169.254.169.254`), multicast e **IPv4-mapped IPv6** (`::ffff:127.0.0.1`, `::ffff:192.168.x.x`, `::ffff:169.254.169.254`).
   - Bloqueio explícito de plataformas DRM/paywalls, proibição de `cookiesfrombrowser` e proibição de `remote_components` no `yt-dlp`.
7. **Hardening de CLI de compactados (`archive_engine.py`)**: validação de senhas contra caracteres de controle/injeção (`_validate_cli_password`) e separador `--` antes dos caminhos de arquivo passados ao `7z`.
8. **Privacidade e Telemetria Zero**: zero analytics, zero envio de arquivos do usuário para nuvem, zero coleta de credenciais e diagnóstico exportado automaticamente sanitizado (`<USER_HOME>` e `<REDACTED>`).

---

## 3. Riscos Residuais Conhecidos e Transparência
- **SmartScreen em executáveis não assinados**: sem certificado Authenticode pago, o Windows Defender SmartScreen pode alertar na primeira execução. Mitigação: publicação de `SHA256SUMS.txt` e código aberto auditável.
- **Processamento de formatos complexos (PDF, FFmpeg, Pillow, LibreOffice)**: bibliotecas de mídia/documentos historicamente podem apresentar vulnerabilidades upstream; mitigação via atualizações periódicas monitoradas por `pip-audit`, SBOM CycloneDX 1.5 e builds recentes.
