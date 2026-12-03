# Checklist de Homologação — MediaForge v1.0.0-rc.2

- **Data da validação:** ____/____/______
- **Validador:** _________________________
- **Sistema operacional:** Windows ____ (x64)

## Interface Dupla e Usabilidade
- [ ] Abre no **Modo Simples** por padrão na primeira execução
- [ ] Tela inicial limpa (*"O que você quer fazer?"*, 2 ações principais + Mais ferramentas + Histórico)
- [ ] Nenhum jargão técnico (CRF, bitrate, FFmpeg, codec, yt-dlp) no Modo Simples
- [ ] Alternância `[ Modo Simples | Modo Avançado ]` (e `Ctrl+M`) instantânea e sem perda de estado
- [ ] Tema Claro e Tema Escuro legíveis nos dois modos
- [ ] Idioma Português (Brasil) e Inglês (EUA) funcionando corretamente
- [ ] Janela responsiva sem textos cortados ou sobreposições

## Funcionalidades Reais
- [ ] Conversão de vídeo (MOV/WEBM → MP4) concluída e reproduzível no player do Windows
- [ ] Conversão de áudio (WAV/FLAC → MP3) concluída e reproduzível
- [ ] Conversão de imagem (PNG → JPG com aviso de transparência; lote → WEBP)
- [ ] Conversão de documentos (DOCX → PDF, XLSX → CSV, PPTX → PDF)
- [ ] Conversão de legenda (SRT → VTT)
- [ ] Ferramentas de PDF (Juntar 2 PDFs, Comprimir PDF, Imagens para PDF)
- [ ] Ferramentas de arquivos compactados (Compactar ZIP, Extrair 7Z, Verificar integridade)
- [ ] Downloader (análise de link autorizado + download de vídeo MP4 e/ou áudio MP3)
- [ ] Modo Avançado (parâmetros técnicos, presets, stream real, Diagnóstico Avançado + exportação sanitizada)

## Segurança, Privacidade e Empacotamento
- [ ] Nenhum arquivo original em `homologacao/arquivos_teste/` foi modificado ou excluído
- [ ] Colisão de nomes cria `arquivo (1).ext` sem sobrescrever
- [ ] Sem necessidade de privilégios de administrador
- [ ] Modo portátil (ZIP) executa isolado criando `data/mediaforge.db` local
- [ ] Instalador Windows (`setup.exe`) presente e pronto para validação final

## Decisão Final
- [ ] **APROVADO** para merge em `main` e publicação da release
- [ ] **APROVADO COM RESSALVAS** (descrever abaixo)
- [ ] **REPROVADO / AJUSTES NECESSÁRIOS** (descrever abaixo)

### Observações:
- ...
