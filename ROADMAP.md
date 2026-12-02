# Roadmap — MediaForge

## v1.0.0-rc.1 (Atual)
- Conversor universal offline para vídeo, áudio, imagem, documentos, planilhas, apresentações, e-books, legendas e arquivos compactados.
- MediaForge Downloader local baseado em `yt-dlp` + `yt-dlp-ejs` + Deno/Node.js.
- Ferramentas PDF completas + integração OCR Tesseract.
- Empacotamento Windows x64 (`--onedir`, portátil ZIP e script Inno Setup).

## v1.0.0 (Release Estável)
- Validação manual completa pelo mantenedor em ambiente Windows 10/11 limpo.
- Validação de download real com mídia pública autorizada no YouTube em rede externa.
- Compilação do instalador `MediaForge-v1.0.0-windows-x64-setup.exe` no workflow Windows (com Inno Setup 6) e publicação via GitHub Releases com SHA-256.

## v1.1.0 (Planejado)
- Pré-visualização de miniaturas de vídeo e recorte visual interativo de imagens.
- Perfis de fila agendada e perfis de pastas monitoradas (watch folders) opt-in.
- Assinatura digital de código (Authenticode) caso certificado oficial seja adquirido.
- Suporte opcional a Linux e macOS mantendo a mesma arquitetura modular.
