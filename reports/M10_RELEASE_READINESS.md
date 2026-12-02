# Relatório M10 — Auditoria Completa e Prontidão Técnica do MediaForge

- **Data da auditoria**: `2026-12-02`
- **Branch de trabalho**: `refactor/dual-interface-audit` (a partir de `main@cd420cf`)
- **Baseline preservado**: `1.0.0-rc.1` (97/97 testes aprovados em `70.75 s`; artefatos preservados em `dist/release/MediaForge-v1.0.0-rc.1-*` e `SHA256SUMS-v1.0.0-rc.1.txt`)

## 1. Achados Reais da Auditoria Independente e Correções Aplicadas

| # | Módulo | Problema Real Encontrado | Causa Raiz | Correção Implementada |
| :---: | :--- | :--- | :--- | :--- |
| 1 | FFmpeg LGPL / GPU | `libkvazaar` (HEVC CPU no build BtbN LGPL) encerra com Access Violation (`0xC0000005` / `-1073741819`) ao codificar | `HardwareDetector` verificava apenas a presença em `ffmpeg -encoders` para encoders CPU sem executar teste real de codificação | Adicionado probe real de codificação para encoders CPU críticos em `HardwareDetector`; `failed_cpu_encoders` impede que `libkvazaar` seja selecionado ou anunciado |
| 2 | Vídeo / GPU | Falha de GPU em tempo real (ex.: formato/resolução rejeitado pelo hardware) abortava a tarefa mesmo com fallback CPU habilitado; `crf` era ignorado em encoders AMD AMF; `pix_fmt yuv420p` faltava em encoders AMF/HEVC/SVT-AV1/QSV | `VideoEngine.convert()` executava FFmpeg apenas uma vez e não mapeava `-rc cqp -qp_i/-qp_p` para `_amf` | Implementado fallback automático de runtime GPU → CPU com aviso claro, mapeamento de qualidade CQP para AMF e `-pix_fmt yuv420p` abrangente para compatibilidade de players |
| 3 | Áudio | Junção de áudios (`join_audio_files`) com taxas de amostragem ou canais distintos podia falhar no filtro `concat` | Streams concatenados sem normalização prévia de sample rate e layout de canais | Normalização explícita `aformat=sample_rates=<sr>:channel_layouts=stereo` em cada entrada antes do `concat` |
| 4 | Downloader | Downloads repetidos do mesmo vídeo na mesma pasta eram pulados silenciosamente com `overwrites=False` em vez de resolver colisões (`arquivo (1).ext`); MP4 nem sempre priorizava H.264+AAC reproduzível no Windows padrão | `yt-dlp` gravava direto no destino final sem staging/promoção atômica e usava seletor genérico `bestvideo+bestaudio/best` para MP4 | Adicionado staging isolado (`.mf_dl_<hash>.mediaforge.tmp`) preservando retomada `.part` + promoção atômica via `promote_temp_to_final` com resolução de colisão; seletor MP4 prioriza `avc1+m4a` com fallback seguro |
| 5 | Matriz de Formatos | Todas as regras nativas (incluindo entradas raras `mts`, `m2ts`, `amr`, `psd` e reconstruções aproximadas `pdf→docx`) estavam rotuladas como `Implementado e validado`; faltavam `odp→png`, `pptx→jpg`, `odp→jpg` e tabela explícita de incompatíveis/indisponíveis | Classificação inicial não distinguia validação completa de validação parcial/aproximada | Reclassificadas todas as **799 regras** em `format_registry.py` (`688` validadas, `77` parciais, `34` dependentes de opcionais + `6` classes explícitas incompatíveis/indisponíveis) e regenerado `docs/FORMAT_COMPATIBILITY.md` |
| 6 | Segurança | `url_policy.py` não bloqueava explicitamente `0.0.0.0`, `::`, endereços multicast e IPv4-mapped IPv6 (`::ffff:127.0.0.1`, `::ffff:169.254.169.254`); `archive_engine.py` não validava caracteres de controle na senha nem passava `--` ao `7z` | Validação de IP não desembrulhava `ipv4_mapped` nem checava `is_unspecified`/`is_multicast`; CLI `7z` não usava separador de opções `--` | Endurecido `_extract_ip` / `_is_private_non_loopback_ip` em `url_policy.py` e adicionado `_validate_cli_password` + `--` nas 3 chamadas `7z` em `archive_engine.py` |
| 7 | Licenciamento | `THIRD_PARTY_NOTICES.md` e `licenses/` não traziam aviso dedicado do **OpenH264 (BSD-2-Clause)** usado no build LGPL do FFmpeg nem do **CPython (PSF-2.0)** | Foco inicial concentrou-se nas dependências PyPI e Qt/FFmpeg | Criados `licenses/BSD-2-CLAUSE-OPENH264.txt` e `licenses/PSF-2.0-NOTICE.txt` e atualizados `THIRD_PARTY_NOTICES.md`, `reports/LICENSE_REPORT.md` e `reports/sbom-cyclonedx.json` |

## 2. Auditoria Real do FFmpeg LGPL-shared e GPU

Build auditado: `BtbN/FFmpeg-Builds` `ffmpeg-master-latest-win64-lgpl-shared` (`N-129461-ga2c031c450-20261202`).

- **Encoders de vídeo CPU validados em codificação real**: `libopenh264` (H.264 BSD-2-Clause), `libsvtav1` (AV1), `libvpx` (VP8), `libvpx-vp9` (VP9), `mpeg4`, `mpeg2video`, `wmv2`, `libtheora`, `flv`.
- **Encoders de vídeo CPU que falharam em teste real e foram bloqueados**: `libkvazaar` (HEVC — segfault `0xC0000005`), `hevc_mf` (MediaFoundation erro `80004005`).
- **Encoders de GPU validados em codificação real nesta máquina**: `h264_nvenc` (OK), `hevc_nvenc` (OK), `h264_amf` (OK), `hevc_amf` (OK); indisponíveis neste hardware: `av1_nvenc`, `av1_amf`, `h264_qsv`, `hevc_qsv`, `av1_qsv`.
- **Encoders de áudio validados em conversão real**: `libmp3lame` (MP3), `pcm_s16le` (WAV), `pcm_s16be` (AIFF), `flac`, `aac`, `libvorbis` (OGG), `libopus` (OPUS), `wmav2` (WMA), `ac3`, `mp2`.
- **Garantia para usuários sem GPU dedicada**: todas as conversões essenciais (MP4, MKV, MOV, AVI, WEBM, WMV, FLV, MPEG, M4V, TS, 3GP, OGV e todos os 10 formatos de áudio) foram testadas e aprovadas em modo **100% CPU** com validação independente via **FFprobe**.

## 3. Cobertura Funcional Real Validada (M10)

Testes parametrizados reais em `tests/integration/test_matrix_audit_m10.py` e regressões de segurança em `tests/security/test_security_m10_regressions.py`:

- **Vídeos (CPU + GPU + Remux + Fallback)**: MP4 → MKV/AVI/MOV/WEBM/WMV/FLV/MPEG/M4V/TS/3GP/OGV/MP4, MOV/WEBM/AVI → MP4, remux sem recodificação, fallback runtime GPU → CPU, validação FFprobe (streams, resolução, duração) e integridade SHA-256 do original.
- **Áudios**: WAV → MP3/WAV/FLAC/AAC/M4A/OGG/OPUS/WMA/AIFF/AC3, normalização EBU R128 + corte, junção com taxas e canais diferentes (`44.1 kHz mono` + `48 kHz estéreo`).
- **Imagens**: PNG RGBA → JPG/PNG/WEBP/AVIF/HEIC/BMP/TIFF/GIF/ICO/TGA/PPM/PDF + aviso de transparência em JPEG + validação Pillow/pypdf.
- **Documentos, Planilhas, Apresentações, Legendas, E-books e Arquivos**: DOCX→PDF→DOCX/TXT, ODT→DOCX, MD→HTML, XLSX↔CSV (com proteção contra CSV Formula Injection) + XLSX→PDF, PPTX→PDF/PNG, SRT→VTT, MD→EPUB→TXT, ZIP↔7Z↔TAR com verificação de integridade.
- **Bloqueados por dependências opcionais não instaladas neste ambiente**: `doc`, `xls`, `ppt`, `pptx↔odp`, `mobi`, `azw3`, `fb2`, extração `rar` e OCR via Tesseract — todos corretamente sinalizados na matriz como `Dependente de ferramenta opcional` e degradando graciosamente sem travar o app.

## 4. Parecer M10

Núcleo, motores, matriz de compatibilidade, segurança e licenciamento auditados e corrigidos com sucesso. O projeto encontra-se tecnicamente íntegro e pronto para **M11 — Arquitetura de Interface Dupla (Modo Simples + Modo Avançado)**.
