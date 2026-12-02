# Relatório de Desempenho — MediaForge

Medições reais executadas no ambiente local (nenhum número estimado ou inventado).

## Ambiente de Execução

- **Versão do MediaForge**: `1.0.0-rc.1`
- **Sistema Operacional**: `Windows-11-10.0.26300-SP0`
- **Python**: `3.14.7` (`64bit`)
- **CPUs lógicas**: `12`
- **Memória RAM total**: `15.32 GB`
- **Backends de hardware FFmpeg validados**: `CPU, NVENC, AMF`
- **Backend recomendado**: `NVENC`

## Resultados Reais Medidos

| Métrica / Cenário | Valor medido | Observação |
| :--- | :--- | :--- |
| Inicialização GUI + navegação nas 11 páginas + fechamento (`--smoke-test`) | `3.62 s` | Código de saída `0` |
| Pico de memória RSS do processo GUI (`--smoke-test`) | `248.7 MB` | PySide6 + SQLite + 11 páginas carregadas |
| Memória RSS do processo de benchmark ao final | `92.5 MB` | Após execução dos motores |
| Imagem 1920×1080 PNG → WebP (qualidade 82) | `0.259 s` | Pillow offline |
| Documento TXT (200 linhas) → PDF | `0.076 s` | ReportLab offline |
| Junção (Merge) de 5 PDFs | `0.044 s` | pypdf offline |
| Vídeo 720p 30fps (5s) → MP4 480p | `0.48 s` | FFmpeg real + validação FFprobe |
| Extração de áudio de vídeo (5s) → MP3 192 kbps | `0.23 s` | FFmpeg real + validação FFprobe |
| Processos filhos órfãos remanescentes no registro | `0` | Limpeza verificada ao final |
