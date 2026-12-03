# Relatório M11 — Redesign e Interface Dupla (`Modo Simples` + `Modo Avançado`)

- **Versão**: `1.0.0-rc.2`
- **Branch**: `refactor/dual-interface-audit`
- **Data**: 2026-12-02

---

## 1. Problema Resolvido
Na versão `1.0.0-rc.1`, a interface única exibia diretamente na abertura 11 itens laterais e dezenas de parâmetros técnicos (CRF, bitrate, remux, sample rate, codec, backend GPU, flags de CSV, abas avançadas), gerando sobrecarga cognitiva para usuários não técnicos.

A solução implementada em **M11** cria **duas interfaces distintas sobre uma única infraestrutura compartilhada**:
- **Modo Simples (padrão na primeira instalação)**: foco nas tarefas essenciais com linguagem cotidiana e fluxo de 3 passos.
- **Modo Avançado (1 clique ou `Ctrl+M`)**: todos os controles técnicos existentes, reorganizados em 3 grupos lógicos na barra lateral, acrescidos de seletores reais de codec/stream e da central de **Diagnóstico Avançado**.

---

## 2. Arquitetura de Infraestrutura Única (Sem Duplicação)
- `src/mediaforge/ui/mode_manager.py` (`InterfaceModeManager`): coordena o modo ativo (`InterfaceMode.SIMPLE` / `InterfaceMode.ADVANCED`), arquivos selecionados no conversor e URL/mídia analisada no downloader entre os dois modos.
- `src/mediaforge/ui/widgets/mode_switcher.py` (`ModeSwitcher`): controle segmentado no canto superior direito (`[ Modo Simples | Modo Avançado ]`).
- `src/mediaforge/ui/main_window.py`: mantém uma única instância de `AppContext`, motores, `TaskManager`, fila compartilhada (`TaskQueuePanel`), histórico SQLite e `FormatRegistry`, alternando apenas a camada de apresentação em um `QStackedWidget` principal.
- **Evidência de eficiência (medida em `reports/PERFORMANCE_REPORT.md`)**:
  - Tempo médio de alternância em 20 ciclos: **`12,16 ms`**.
  - Memória RSS antes → após 20 alternâncias: **`169,0 MB → 169,8 MB` (`+0,8 MB`)**, confirmando ausência de duplicação de recursos e vazamentos.

---

## 3. Comparativo Objetivo de Complexidade Visual e Passos (Antes vs Depois)

> **Transparência metodológica**: os números abaixo foram medidos por inspeção direta do código-fonte e testes automatizados da interface (`pytest-qt` + capturas de tela reais). Não representam um estudo de usabilidade com voluntários humanos — a validação humana final é etapa explícita do Kit de Homologação (`homologacao/GUIA_DE_TESTES.md`).

| Fluxo / Tela | `1.0.0-rc.1` (Interface Única) | `1.0.0-rc.2` — **Modo Simples** | `1.0.0-rc.2` — **Modo Avançado** |
| :--- | :--- | :--- | :--- |
| **Tela inicial — ações primárias visíveis** | 11 itens na sidebar + 6 cards + 5 atalhos + tabela de deps + tarefas recentes | **2 cartões centrais** (*Converter arquivos*, *Baixar vídeos e áudios*) + 2 botões discretos (*Mais ferramentas*, *Histórico*) | Sidebar em 3 grupos (*Principal*, *Ferramentas*, *Sistema* — 12 rotas) + painel completo |
| **Conversão básica de arquivo (passos)** | Abrir Conversor → Adicionar arquivo → Escolher formato → Conferir ~14 parâmetros técnicos → Converter fila | **3 passos**: 1. Arrastar/escolher arquivo → 2. Escolher formato (e qualidade simples se aplicável) → 3. *Converter agora* | Todos os parâmetros técnicos + presets + seleção dinâmica de codecs validados |
| **Download básico de vídeo/áudio (passos)** | Abrir Downloads → Colar URL → Clicar Analisar → Ajustar 10+ campos → Adicionar à fila | **3 passos**: 1. Colar link (análise automática) → 2. Escolher *Vídeo MP4* ou *Áudio MP3* → 3. *Baixar agora* | Seletor exato de stream (`format_id`), bitrate, legendas, miniaturas, playlists numeradas |
| **Jargões técnicos expostos (CRF, bitrate, codec, FFmpeg, yt-dlp, remux)** | Expostos em toda a interface | **0 jargões** na tela inicial, conversor, downloader, ferramentas e configurações simples | Expostos de forma organizada para usuários técnicos |
| **Ferramentas extras organizadas** | Espalhadas em 5 abas/páginas separadas | **Mais ferramentas**: 27 ações práticas em 5 grupos com alerta contextual de componente opcional | Páginas especialistas completas (Compressor, PDF 16 funções, Imagem, Mídia, Compactados) |
| **Conclusão de operação** | Linha na tabela da fila | Banner destacado (*"Operação concluída."*) com **Abrir arquivo** (seguro via `open_file_safely`), **Abrir pasta** e **Fazer outra operação** | Banner + fila detalhada completa com coluna técnica |

---

## 4. Defeitos Visuais Detectados e Corrigidos por Inspeção Real das Capturas
Todas as capturas geradas por `python -m mediaforge --screenshots-dir assets\screenshots` foram inspecionadas visualmente, revelando e corrigindo 7 problemas concretos antes do empacotamento `v1.0.0-rc.2`:
1. Substituição do glifo Unicode `◫` (renderizado como retângulo ausente na fonte Windows Segoe UI) por `☰` (Modo Simples) e `◆` (Modo Avançado).
2. Remoção do fundo acinzentado padrão Qt (`#1e1e1e`) em `QScrollArea` no tema escuro via `QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget { background: transparent; }`.
3. Contraste AAA no botão selecionado de `Mais ferramentas` (`ToolTileButton[active="true"]` com fundo azul acento e texto branco `#FFFFFF`).
4. Correção da altura da `drop_area` e do rodapé do `SimpleConverterPage` para que, com a fila de atividades e o banner *"Operação concluída."* visíveis em 1280×720, nenhum botão ou campo seja comprimido.
5. Adição de `QScrollArea` no `ConverterPage` (Modo Avançado) para os 4 novos controles (FPS, sample rate, canais, sufixo) nunca achatarem em 1280×720.
6. Largura fixa adequada nas colunas *Estado* e *Ações* do `TaskQueuePanel` para exibir *"Concluído"*, *"Abrir"* e *"Pasta"* sem truncamento.
7. Formatação legível do resumo de regras na tela **Diagnóstico Avançado** e neutralização de caminhos pessoais nas capturas (`Documents\MediaForge\Output`).

---

## 5. Evidências Visuais Geradas
- **Modo Simples (`assets/screenshots/simple/`)**: `home_light.png`, `home_dark.png`, `converter_empty.png`, `converter_with_files.png`, `downloader.png`, `more_tools.png`, `settings.png`, `operation_running.png`, `operation_completed.png`.
- **Modo Avançado (`assets/screenshots/advanced/`)**: `home_dark.png`, `converter_params.png`, `downloader.png`, `pdf_tools_light.png`, `diagnostics.png`, `dependencies.png`, `settings_light.png`.
- **Comparativo (`assets/screenshots/comparison/`)**: `simple_home_light.png`, `simple_home_dark.png`, `advanced_home_dark.png`, `advanced_light.png`.
