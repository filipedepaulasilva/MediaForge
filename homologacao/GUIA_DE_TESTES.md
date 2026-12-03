# Guia de Testes de Homologação — MediaForge v1.0.0-rc.2

Este guia permite validar o **MediaForge v1.0.0-rc.2** em menos de 15 minutos, cobrindo o **Modo Simples** (padrão para usuários comuns), a **alternância instantânea para o Modo Avançado**, segurança dos arquivos e modo portátil.

## Como abrir o aplicativo
- **Opção 1 (recomendada):** Clique com o botão direito em `ABRIR_MEDIAFORGE.ps1` → **Executar com o PowerShell**, ou execute no terminal:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\homologacao\ABRIR_MEDIAFORGE.ps1
  ```
- **Opção 2 (direta):** Abra `dist\MediaForge\MediaForge.exe`.
- **Pasta sugerida para salvar resultados:** `homologacao\resultados\` (mantenha seus arquivos originais em `homologacao\arquivos_teste\` intactos).

---

## Roteiro de 20 Testes Práticos

### Bloco A — Primeira Experiência (Modo Simples)
1. **Abertura padrão no Modo Simples:** Abra o MediaForge.
   - *Esperado:* O aplicativo abre direto no **Modo Simples**, exibindo *"O que você quer fazer?"*, dois cards grandes (**Converter arquivos** e **Baixar vídeos e áudios**) e acesso discreto a **Mais ferramentas** e **Histórico**. No canto superior direito, o seletor mostra `[ Modo Simples | Modo Avançado ]` com **Modo Simples** ativo.
2. **Troca de tema (Claro / Escuro) no Modo Simples:** Clique no ícone de engrenagem (Configurações) → alterne entre **Claro** e **Escuro** → salve.
   - *Esperado:* Interface limpa, contraste legível, sem textos cortados ou sobrepostos.
3. **Troca de idioma (PT-BR / EN-US):** Nas Configurações Simples, troque para **English (US)**, observe a interface traduzida e retorne para **Português (Brasil)**.
   - *Esperado:* Títulos, botões e navegação mudam sem reiniciar.

### Bloco B — Conversor Simples (3 passos)
4. **Converter vídeo MOV → MP4:** Entre em **Converter arquivos**, arraste `video_teste.mov`, confirme destino **MP4**, escolha `homologacao\resultados` e clique em **Converter agora**.
   - *Esperado:* Barra de progresso simples, aviso *"Operação concluída."* com botões **Abrir arquivo**, **Abrir pasta** e **Fazer outra operação**. Arquivo original permanece inalterado.
5. **Converter imagem PNG (com transparência) → JPG:** Adicione `imagem_teste.png` e escolha **JPG**.
   - *Esperado:* Aviso contextual claro sobre transparência ao converter para JPG; conversão conclui e gera `.jpg` válido.
6. **Converter lote de arquivos com formato comum:** Arraste `imagem_teste.png` e `imagem_teste.jpg` juntos, selecione **WEBP** em *"Aplicar formato para todos"* e clique em **Converter agora**.
   - *Esperado:* Ambos são convertidos em lote sem travar a interface.
7. **Converter documento DOCX → PDF:** Adicione `documento_teste.docx` e converta para **PDF**.
   - *Esperado:* Gera PDF legível com acentuação PT-BR preservada.
8. **Converter planilha XLSX → CSV e apresentação PPTX → PDF:** Adicione `planilha_teste.xlsx` (destino **CSV**) e `apresentacao_teste.pptx` (destino **PDF**).
   - *Esperado:* Ambos concluem com sucesso e sem erros.
9. **Converter áudio WAV → MP3 e legenda SRT → VTT:** Adicione `audio_teste.wav` (→ **MP3**) e `legenda_teste.srt` (→ **VTT**).
   - *Esperado:* Arquivos de saída reproduzíveis/legíveis na pasta `homologacao\resultados`.
10. **Resolução segura de colisão de nomes:** Converta `imagem_teste.jpg` → **PNG** duas vezes seguidas para a mesma pasta.
    - *Esperado:* Cria `imagem_teste.png` e `imagem_teste (1).png` sem sobrescrever nada.

### Bloco C — Mais Ferramentas (Modo Simples)
11. **Juntar 2 PDFs:** Abra **Mais ferramentas** → **Juntar PDFs** → adicione `documento_parte1.pdf` e `documento_parte2.pdf` → execute.
    - *Esperado:* Gera 1 PDF combinado com 2 páginas.
12. **Comprimir PDF e Imagens para PDF:** Teste **Comprimir PDF** em `documento_parte1.pdf` e **Imagens para PDF** com `imagem_teste.png` + `imagem_teste.jpg`.
    - *Esperado:* Novos arquivos válidos criados sem alterar os originais.
13. **Compactar e extrair arquivos (ZIP e 7Z):** Teste **Compactar arquivos** (gera `.zip`), **Verificar integridade** em `pacote_teste.zip` e **Extrair arquivos** em `pacote_teste.7z`.
    - *Esperado:* Verificação retorna OK e extração cria os arquivos de forma segura.
14. **Ferramenta com dependência opcional (OCR):** Clique em **OCR em PDF/imagem** (caso Tesseract não esteja instalado).
    - *Esperado:* Em vez de erro genérico, exibe aviso claro e botão **Configurar componente**.

### Bloco D — Downloader Simples & Alternância em Tempo Real
15. **Downloader — análise de link autorizado:** Abra **Baixar vídeos e áudios**, cole uma URL pública autorizada do YouTube (ex.: vídeo Creative Commons ou teste próprio), aguarde a análise automática e teste **Vídeo (MP4)** ou **Apenas áudio (MP3)**.
    - *Esperado:* Exibe título, duração, qualidades disponíveis e baixa para `homologacao\resultados` sem jargões técnicos.
16. **Alternância instantânea Modo Simples ↔ Modo Avançado:** Com arquivos carregados no Conversor ou durante uma conversão/download em andamento, clique em **Modo Avançado** no topo direito (ou `Ctrl+M`) e depois volte para **Modo Simples**.
    - *Esperado:* Troca imediata (< 1s), sem reiniciar, mantendo tarefas ativas na fila, arquivos selecionados e URL analisada.

### Bloco E — Modo Avançado, Diagnóstico, Histórico e Portabilidade
17. **Controles técnicos do Modo Avançado:** No **Modo Avançado**, abra **Conversor** e verifique seleção real de codec de vídeo/áudio, CRF, resolução, FPS, taxa de amostragem e presets; abra **Downloads** e verifique o seletor de stream real (`format_id`).
    - *Esperado:* Apenas codecs validados no ambiente aparecem; controles avançados funcionam corretamente.
18. **Central de Diagnóstico Avançado:** No **Modo Avançado**, abra **Diagnóstico**, clique em **Testar codificação GPU/CPU** e em **Exportar diagnóstico sanitizado...**.
    - *Esperado:* Mostra tabela de dependências, encoders testados e exporta `.txt` sem nome de usuário/caminhos pessoais (`<USER_HOME>`).
19. **Histórico compartilhado e persistência:** Abra **Histórico** nos dois modos, depois feche e reabra o MediaForge.
    - *Esperado:* O histórico é o mesmo nos dois modos e o aplicativo reabre no último modo/tema escolhido.
20. **Modo Portátil (ZIP):** Extraia `dist\release\MediaForge-v1.0.0-rc.2-windows-x64-portable.zip` em uma pasta temporária e abra o `MediaForge.exe` de lá.
    - *Esperado:* Executa sem instalação e cria `data\mediaforge.db` dentro da própria pasta extraída.
