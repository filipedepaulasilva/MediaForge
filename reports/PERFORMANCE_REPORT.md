# Relatório de Desempenho — MediaForge

Medições reais executadas no ambiente local comparando o baseline `1.0.0-rc.1` com a nova Interface Dupla `1.0.0-rc.2` (nenhum número estimado ou inventado).

## Ambiente de Execução

- **Versão do MediaForge**: `1.0.0-rc.2`
- **Sistema Operacional**: `Windows-11-10.0.26300-SP0`
- **Python**: `3.14.7` (`64bit`)
- **CPUs lógicas**: `12`
- **Memória RAM total**: `15.32 GB`
- **Backends de hardware FFmpeg validados**: `CPU, NVENC, AMF`
- **Backend recomendado**: `NVENC`

## Comparativo Real (`1.0.0-rc.1` vs `1.0.0-rc.2` — Interface Dupla)

| Métrica / Cenário | Baseline `1.0.0-rc.1` | Atual `1.0.0-rc.2` | Observação |
| :--- | :--- | :--- | :--- |
| Inicialização GUI + navegação completa + fechamento (`--smoke-test`) | `3.62 s` (11 telas) | `8.73 s` (18 telas: 6 Simples + 12 Avançadas) | Código de saída `0` |
| Pico de memória RSS do processo GUI (`--smoke-test`) | `248.7 MB` | `348.0 MB` | Infraestrutura única compartilhada |
| Tempo médio de alternância Modo Simples ↔ Modo Avançado (20 ciclos) | N/A | `12.16 ms` | Alternância instantânea sem reiniciar |
| Memória RSS antes → após 20 alternâncias repetidas | N/A | `169.0 MB → 169.8 MB` (`+0.8 MB`) | Sem duplicação de infraestrutura nem vazamento |
| Imagem 1920×1080 PNG → WebP (qualidade 82) | `0.259 s` | `0.251 s` | Pillow offline |
| Documento TXT (200 linhas) → PDF | `0.076 s` | `0.084 s` | ReportLab offline |
| Junção (Merge) de 5 PDFs | `0.044 s` | `0.042 s` | pypdf offline |
| Vídeo 720p 30fps (5s) → MP4 480p | `0.48 s` | `0.48 s` | FFmpeg real + validação FFprobe |
| Extração de áudio de vídeo (5s) → MP3 192 kbps | `0.23 s` | `0.23 s` | FFmpeg real + validação FFprobe |
| Memória RSS do processo de benchmark ao final | `92.5 MB` | `92.2 MB` | Após execução dos motores |
| Processos filhos órfãos remanescentes no registro | `0` | `0` | Limpeza verificada ao final |
