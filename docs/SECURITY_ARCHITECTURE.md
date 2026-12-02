# Arquitetura de Segurança — MediaForge

## Modelo de Ameaças e Controles Implementados

### 1. Integridade e Preservação dos Arquivos do Usuário (`security/file_safety.py`)
- Originais nunca são sobrescritos, movidos ou removidos automaticamente.
- Toda geração de saída escreve em arquivo temporário exclusivo do aplicativo (`.mediaforge.tmp`), valida existência, tamanho > 0 e integridade específica do formato (FFprobe, Pillow `verify()`, `PdfReader`, `python-docx`, `openpyxl`, `pysubs2`) antes de promover via `os.replace` atômico com trava contra colisões (`arquivo (1).ext`).
- `safe_remove_temp_file()` recusa remover qualquer arquivo cujo nome não contenha o marcador `.mediaforge.tmp`.

### 2. Execução de Subprocessos (`security/subprocess_runner.py`)
- Proibição estrita de `shell=True`: comandos são sempre validados como listas estruturadas (`list[str]`), rejeitando strings e bytes nulos (`\x00`).
- No Windows, aplica `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP` e rastreia todos os PIDs em `ActiveProcessRegistry`, encerrando toda a subárvore via `psutil` em cancelamentos ou fechamento do aplicativo (zero processos órfãos).

### 3. Proteção Contra Arquivos Maliciosos (`security/validators.py`, `security/archive_guard.py`, `security/csv_guard.py`)
- **Magic bytes**: detecta e bloqueia executáveis disfarçados (`MZ`/PE, `ELF`) e arquivos corrompidos/extensões fraudulentas.
- **Zip Slip & Path Traversal**: bloqueia `..`, caminhos absolutos POSIX/Windows, UNC (`\\server\share`), drives (`C:`), NTFS ADS (`:`), bytes nulos e symlinks intermediários antes de extrair qualquer byte.
- **Symlinks & Hardlinks**: rejeita qualquer link simbólico, hardlink ou dispositivo em ZIP/TAR/7Z/RAR.
- **Archive Bombs**: impõe limites de quantidade de entradas, tamanho por arquivo, tamanho total descompactado e taxa de compressão, além de contagem de bytes em tempo real durante streaming.
- **CSV Formula Injection**: neutraliza células iniciadas por `=`, `+`, `-`, `@`, `\t`, `\r` (preservando números negativos legítimos).
- **Sem macros**: planilhas e documentos nunca executam macros; LibreOffice Headless roda em perfil temporário isolado.
- **Sem remoção de DRM nem quebra de senhas**: EPUBs com DRM (`rights.xml`/`encryption.xml` AES/ADEPT) e serviços de streaming DRM são recusados explicitamente.

### 4. Rede, Downloader e Privacidade (`downloader/url_policy.py`, `security/log_redactor.py`)
- Zero telemetria, zero analytics, zero envio de arquivos do usuário.
- Verificação TLS sempre ativa (`nocheckcertificate=False`, `requests` + `certifi`).
- Nunca coleta cookies ou credenciais de navegadores (`cookiesfrombrowser=None`) e nunca habilita componentes remotos arbitrários (`remote_components=[]`).
- URLs com credenciais embutidas, protocolos não HTTP/HTTPS (`file://`, `javascript:`), IPs privados (SSRF) e plataformas DRM são bloqueados.
- Downloads oficiais de dependências e atualizações aceitam apenas HTTPS em domínios oficiais do GitHub e suportam verificação SHA-256 em tempo constante (`hmac.compare_digest`).
- `LogRedactorFilter` sanitiza senhas, tokens, flags `-p` e parâmetros sensíveis de URLs antes de gravar `mediaforge.log`.
