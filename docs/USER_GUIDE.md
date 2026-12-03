# Guia do Usuário — MediaForge

Bem-vindo ao **MediaForge** (*Convert. Download. Simplify.*), um conversor universal de arquivos e gerenciador de downloads gratuito, open source e com duas interfaces: **Modo Simples** e **Modo Avançado**.

---

## 1. Segurança e Privacidade
- **Arquivos originais protegidos**: seus arquivos originais **nunca** são alterados ou excluídos automaticamente.
- **Sem sobrescrita**: se já existir um arquivo com o mesmo nome na pasta de destino, o MediaForge salva como `arquivo (1).ext`, `arquivo (2).ext`.
- **100% local**: conversões, PDF, imagens e compactados rodam offline no seu computador, sem anúncios, sem contas e sem envio de arquivos.
- **Abertura segura**: ao clicar em **Abrir arquivo**, arquivos comuns (vídeo, áudio, imagem, PDF, texto) abrem no programa padrão do Windows; arquivos executáveis nunca são executados diretamente.

---

## 2. Modo Simples (padrão)
Na primeira abertura, o MediaForge exibe o **Modo Simples** com uma tela limpa: *"O que você quer fazer?"*.

### Converter arquivos em 3 passos
1. Clique em **Converter arquivos**.
2. Arraste um ou vários arquivos (ou clique em **Escolher arquivos**) e selecione o formato desejado (ex.: MP4, MP3, JPG, PDF, WEBP). Se houver vários arquivos compatíveis, você pode aplicar o mesmo formato a todos.
3. Escolha a qualidade simples quando aplicável (`Alta`, `Equilibrada` ou `Arquivo menor`), confirme a pasta de destino e clique em **Converter agora**.
   - Ao terminar, o painel inferior mostra **"Operação concluída."** com botões **Abrir arquivo**, **Abrir pasta** e **Fazer outra operação**.

### Baixar vídeos e áudios em 3 passos
1. Clique em **Baixar vídeos e áudios**.
2. Cole um link autorizado (como YouTube) — o MediaForge analisa o link automaticamente e mostra título, duração e qualidades reais disponíveis.
3. Escolha **Vídeo MP4** ou **Áudio MP3** (e os itens desejados caso seja playlist) e clique em **Baixar agora**.

### Mais ferramentas (27 recursos prontos)
Clique em **Mais ferramentas** na tela inicial para acessar rapidamente:
- **PDF**: Juntar PDF, Dividir PDF, Comprimir PDF, PDF para Word, Word para PDF, Imagens para PDF, Reconhecer texto (OCR).
- **Imagens**: Converter, Redimensionar, Comprimir, Recortar, Remover metadados (EXIF), Criar ícones `.ico`.
- **Vídeos e áudios**: Comprimir vídeo, Extrair áudio, Cortar vídeo, Cortar áudio, Juntar áudios compatíveis, Normalizar volume.
- **Arquivos compactados**: Compactar (ZIP/7Z/TAR), Extrair com segurança, Verificar integridade.
- **Documentos e legendas**: Converter documento, planilha, apresentação, e-book ou legenda (SRT/VTT/ASS).

Se alguma ferramenta precisar de um componente opcional não instalado (como Tesseract para OCR ou LibreOffice para arquivos `.doc`), o MediaForge mostra um aviso claro e o botão **Configurar componente**.

---

## 3. Modo Avançado e Alternância Instantânea
No canto superior direito existe o alternador **`[ Modo Simples | Modo Avançado ]`** (atalho **`Ctrl+M`**):
- A troca é **instantânea** (sem reiniciar o aplicativo).
- Todas as **conversões e downloads em andamento continuam rodando**, e os arquivos selecionados, link analisado e histórico são preservados entre os dois modos.

No **Modo Avançado**, o menu lateral organizado em **Principal**, **Ferramentas** e **Sistema** dá acesso completo a:
- **Conversor Universal**: codecs de vídeo realmente validados no ambiente, CRF, resolução, FPS, bitrate/sample rate/canais de áudio, remux sem recodificação, aceleração GPU (NVENC/QSV/AMF), sufixo de nome, proteção CSV e **Presets**.
- **Downloads**: seleção exata de stream (`format_id` com codec, resolução, FPS e tamanho), legendas, miniaturas, playlists numeradas e limite de velocidade.
- **Compressor**, **Ferramentas PDF** (16 funções), **Ferramentas de imagem**, **Ferramentas multimídia**, **Arquivos compactados** e **Histórico**.
- **Diagnóstico Avançado**: versões, tabela de dependências, encoders FFmpeg validados, teste real GPU/CPU, logs sanitizados, verificação de atualizações e botão **Exportar diagnóstico sanitizado...** (remove automaticamente caminhos pessoais e tokens).

---

## 4. Modo Instalado vs Modo Portátil
- **Instalado**: configurações, presets e histórico ficam em `%LOCALAPPDATA%\MediaForge` (não exige administrador).
- **Portátil**: extraia o ZIP em qualquer pasta gravável e execute `MediaForge.exe`. O arquivo `portable.marker` mantém todos os dados dentro da própria pasta.

## 5. Atalhos de Teclado
- **`Ctrl+M`**: alternar instantaneamente entre Modo Simples e Modo Avançado.
- **`Ctrl+1` a `Ctrl+9`**: alternar rapidamente entre páginas do Modo Avançado.
- **`Ctrl+,`**: abrir Configurações.
- **`F1`**: abrir Sobre.
