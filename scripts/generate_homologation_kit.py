"""Gera o Kit de Homologacao manual do MediaForge (16 arquivos sinteticos leves + guia + checklist + launcher)."""

from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path

import openpyxl
import py7zr
from docx import Document
from PIL import Image, ImageDraw
from pptx import Presentation
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from mediaforge import __version__
from mediaforge.core.paths import AppPaths
from mediaforge.security.subprocess_runner import run_subprocess
from mediaforge.services.dependency_manager import DependencyManager


def _create_pdf(path: Path, title: str, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, 770, title)
    c.setFont("Helvetica", 11)
    y = 740
    for line in lines:
        c.drawString(72, y, line)
        y -= 20
    c.showPage()
    c.save()


def _create_media_samples(test_dir: Path, ffmpeg_path: Path) -> None:
    # 1. Video MP4 (1.5s, 320x240, H.264 libopenh264 + AAC)
    mp4 = test_dir / "video_teste.mp4"
    run_subprocess(
        [
            str(ffmpeg_path),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=duration=1.5:size=320x240:rate=24",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1.5",
            "-c:v",
            "libopenh264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            str(mp4),
        ],
        timeout=45.0,
    )

    # 2. Video MOV (1.5s)
    mov = test_dir / "video_teste.mov"
    run_subprocess(
        [
            str(ffmpeg_path),
            "-y",
            "-i",
            str(mp4),
            "-c:v",
            "libopenh264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(mov),
        ],
        timeout=45.0,
    )

    # 3. Video WEBM (1.5s, VP8 + Vorbis/Opus)
    webm = test_dir / "video_teste.webm"
    run_subprocess(
        [
            str(ffmpeg_path),
            "-y",
            "-i",
            str(mp4),
            "-c:v",
            "libvpx",
            "-b:v",
            "300k",
            "-c:a",
            "libopus",
            str(webm),
        ],
        timeout=45.0,
    )

    # 4. Audio WAV (1.5s)
    wav = test_dir / "audio_teste.wav"
    run_subprocess(
        [
            str(ffmpeg_path),
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=523:duration=1.5",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(wav),
        ],
        timeout=30.0,
    )

    # 5. Audio MP3
    mp3 = test_dir / "audio_teste.mp3"
    run_subprocess(
        [str(ffmpeg_path), "-y", "-i", str(wav), "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)],
        timeout=30.0,
    )

    # 6. Audio FLAC
    flac = test_dir / "audio_teste.flac"
    run_subprocess(
        [str(ffmpeg_path), "-y", "-i", str(wav), "-c:a", "flac", str(flac)],
        timeout=30.0,
    )


def _create_documents_and_images(test_dir: Path) -> None:
    # 7. Imagem PNG (com transparencia alfa para validar aviso PNG -> JPG)
    png = test_dir / "imagem_teste.png"
    img_rgba = Image.new("RGBA", (320, 200), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img_rgba)
    draw.rounded_rectangle([20, 20, 300, 180], radius=24, fill=(37, 99, 235, 235))
    draw.ellipse([110, 50, 210, 150], fill=(255, 255, 255, 240))
    img_rgba.save(png, "PNG")

    # 8. Imagem JPG
    jpg = test_dir / "imagem_teste.jpg"
    img_rgb = Image.new("RGB", (320, 200), (15, 23, 42))
    draw2 = ImageDraw.Draw(img_rgb)
    draw2.rectangle([30, 30, 290, 170], fill=(16, 185, 129))
    img_rgb.save(jpg, "JPEG", quality=88)

    # 9. Documento DOCX
    docx_path = test_dir / "documento_teste.docx"
    doc = Document()
    doc.add_heading("MediaForge — Documento de Homologação", level=1)
    doc.add_paragraph(
        "Este arquivo sintético foi gerado automaticamente para validar conversões "
        "de documentos (DOCX para PDF, TXT, HTML e Markdown) no Modo Simples e Modo Avançado."
    )
    doc.add_paragraph("Acentuação PT-BR: ação, coração, áudio, vídeo, compressão.")
    doc.save(str(docx_path))

    # 10. Planilha XLSX
    xlsx_path = test_dir / "planilha_teste.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Resumo"
    ws.append(["Item", "Categoria", "Quantidade", "Status"])
    ws.append(["Conversor", "Núcleo", 799, "Ativo"])
    ws.append(["Downloader", "Mídia", 1, "Ativo"])
    ws.append(["PDF", "Documentos", 10, "Ativo"])
    wb.save(str(xlsx_path))

    # 11. Apresentacao PPTX
    pptx_path = test_dir / "apresentacao_teste.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "MediaForge — Homologação"
    slide.placeholders[1].text = "Slide de teste para exportação em PDF, PNG e TXT."
    prs.save(str(pptx_path))

    # 12 & 13. Dois PDFs
    _create_pdf(
        test_dir / "documento_parte1.pdf",
        "MediaForge — PDF Parte 1",
        [
            "Este é o primeiro arquivo PDF de homologação.",
            "Use-o com documento_parte2.pdf para testar Juntar PDFs, Dividir e Comprimir.",
        ],
    )
    _create_pdf(
        test_dir / "documento_parte2.pdf",
        "MediaForge — PDF Parte 2",
        [
            "Este é o segundo arquivo PDF de homologação.",
            "Valida também extração de texto e conversão para imagens PNG.",
        ],
    )

    # 14. Legenda SRT
    srt_path = test_dir / "legenda_teste.srt"
    srt_path.write_text(
        "1\n00:00:00,500 --> 00:00:02,500\nBem-vindo à homologação do MediaForge!\n\n"
        "2\n00:00:03,000 --> 00:00:05,000\nConversão local de legendas SRT, VTT e ASS.\n",
        encoding="utf-8",
    )

    # 15. Arquivo ZIP
    zip_path = test_dir / "pacote_teste.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(srt_path, arcname="legenda_teste.srt")
        zf.write(png, arcname="imagem_teste.png")

    # 16. Arquivo 7Z
    sevenz_path = test_dir / "pacote_teste.7z"
    with py7zr.SevenZipFile(sevenz_path, "w") as sz:
        sz.write(srt_path, arcname="legenda_teste.srt")
        sz.write(jpg, arcname="imagem_teste.jpg")


def _write_docs_and_launcher(homolog_dir: Path) -> None:
    guia = f"""# Guia de Testes de Homologação — MediaForge v{__version__}

Este guia permite validar o **MediaForge v{__version__}** em menos de 15 minutos, cobrindo o **Modo Simples** (padrão para usuários comuns), a **alternância instantânea para o Modo Avançado**, segurança dos arquivos e modo portátil.

## Como abrir o aplicativo
- **Opção 1 (recomendada):** Clique com o botão direito em `ABRIR_MEDIAFORGE.ps1` → **Executar com o PowerShell**, ou execute no terminal:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\\homologacao\\ABRIR_MEDIAFORGE.ps1
  ```
- **Opção 2 (direta):** Abra `dist\\MediaForge\\MediaForge.exe`.
- **Pasta sugerida para salvar resultados:** `homologacao\\resultados\\` (mantenha seus arquivos originais em `homologacao\\arquivos_teste\\` intactos).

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
4. **Converter vídeo MOV → MP4:** Entre em **Converter arquivos**, arraste `video_teste.mov`, confirme destino **MP4**, escolha `homologacao\\resultados` e clique em **Converter agora**.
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
   - *Esperado:* Arquivos de saída reproduzíveis/legíveis na pasta `homologacao\\resultados`.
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
    - *Esperado:* Exibe título, duração, qualidades disponíveis e baixa para `homologacao\\resultados` sem jargões técnicos.
16. **Alternância instantânea Modo Simples ↔ Modo Avançado:** Com arquivos carregados no Conversor ou durante uma conversão/download em andamento, clique em **Modo Avançado** no topo direito (ou `Ctrl+M`) e depois volte para **Modo Simples**.
    - *Esperado:* Troca imediata (< 1s), sem reiniciar, mantendo tarefas ativas na fila, arquivos selecionados e URL analisada.

### Bloco E — Modo Avançado, Diagnóstico, Histórico e Portabilidade
17. **Controles técnicos do Modo Avançado:** No **Modo Avançado**, abra **Conversor** e verifique seleção real de codec de vídeo/áudio, CRF, resolução, FPS, taxa de amostragem e presets; abra **Downloads** e verifique o seletor de stream real (`format_id`).
    - *Esperado:* Apenas codecs validados no ambiente aparecem; controles avançados funcionam corretamente.
18. **Central de Diagnóstico Avançado:** No **Modo Avançado**, abra **Diagnóstico**, clique em **Testar codificação GPU/CPU** e em **Exportar diagnóstico sanitizado...**.
    - *Esperado:* Mostra tabela de dependências, encoders testados e exporta `.txt` sem nome de usuário/caminhos pessoais (`<USER_HOME>`).
19. **Histórico compartilhado e persistência:** Abra **Histórico** nos dois modos, depois feche e reabra o MediaForge.
    - *Esperado:* O histórico é o mesmo nos dois modos e o aplicativo reabre no último modo/tema escolhido.
20. **Modo Portátil (ZIP):** Extraia `dist\\release\\MediaForge-v{__version__}-windows-x64-portable.zip` em uma pasta temporária e abra o `MediaForge.exe` de lá.
    - *Esperado:* Executa sem instalação e cria `data\\mediaforge.db` dentro da própria pasta extraída.
"""

    checklist = f"""# Checklist de Homologação — MediaForge v{__version__}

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
"""

    launcher = """# Launcher de homologacao do MediaForge (nao altera politicas do sistema)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PackagedExe = Join-Path $RepoRoot "dist\\MediaForge\\MediaForge.exe"
$VenvPython = Join-Path $RepoRoot ".venv\\Scripts\\python.exe"

if (Test-Path $PackagedExe) {
    Write-Host "Iniciando MediaForge empacotado: $PackagedExe" -ForegroundColor Cyan
    Start-Process -FilePath $PackagedExe -WorkingDirectory (Split-Path -Parent $PackagedExe)
} elseif (Test-Path $VenvPython) {
    Write-Host "Executavel empacotado nao encontrado; iniciando via ambiente virtual..." -ForegroundColor Yellow
    Start-Process -FilePath $VenvPython -ArgumentList "-m", "mediaforge" -WorkingDirectory $RepoRoot
} else {
    Write-Error "Nem dist\\MediaForge\\MediaForge.exe nem .venv\\Scripts\\python.exe foram encontrados."
    exit 1
}
"""

    (homolog_dir / "GUIA_DE_TESTES.md").write_text(guia.strip() + "\n", encoding="utf-8")
    (homolog_dir / "CHECKLIST.md").write_text(checklist.strip() + "\n", encoding="utf-8")
    (homolog_dir / "ABRIR_MEDIAFORGE.ps1").write_text(launcher.strip() + "\n", encoding="utf-8")
    res_dir = homolog_dir / "resultados"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / ".gitkeep").write_text("", encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    homolog_dir = root / "homologacao"
    test_dir = homolog_dir / "arquivos_teste"
    test_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="mf_homolog_paths_") as tmp_p:
        dep_mgr = DependencyManager(AppPaths.resolve(base_override=Path(tmp_p), portable=True, app_root=root))
        ffmpeg = dep_mgr.detect_one("ffmpeg").executable_path
        if ffmpeg is None:
            raise RuntimeError("FFmpeg nao encontrado para gerar amostras sinteticas de video/audio.")
        _create_media_samples(test_dir, ffmpeg)
    _create_documents_and_images(test_dir)
    _write_docs_and_launcher(homolog_dir)

    files = sorted(p for p in test_dir.iterdir() if p.is_file())
    total_kb = sum(p.stat().st_size for p in files) / 1024.0
    print(f"Kit de homologacao gerado em {homolog_dir} ({len(files)} arquivos de teste, {total_kb:.1f} KB total).")
    for f in files:
        print(f"  - {f.name} ({f.stat().st_size / 1024.0:.1f} KB)")


if __name__ == "__main__":
    main()
