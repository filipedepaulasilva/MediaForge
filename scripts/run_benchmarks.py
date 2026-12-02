"""Executa benchmarks reais de inicializacao, memoria, conversoes e processos orfaos."""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import psutil
from PIL import Image

from mediaforge import __version__
from mediaforge.core.constants import TaskType
from mediaforge.core.paths import AppPaths
from mediaforge.engines.documents.document_engine import DocumentEngine
from mediaforge.engines.documents.pdf_engine import PdfEngine
from mediaforge.engines.images.image_engine import ImageEngine
from mediaforge.engines.media.audio_engine import AudioEngine
from mediaforge.engines.media.video_engine import VideoEngine
from mediaforge.models.task import TaskItem
from mediaforge.security.subprocess_runner import GLOBAL_PROCESS_REGISTRY, run_subprocess
from mediaforge.services.dependency_manager import DependencyManager
from mediaforge.services.hardware_detector import HardwareDetector
from mediaforge.services.task_manager import TaskContext


def _ctx(title: str) -> TaskContext:
    return TaskContext(TaskItem(title=title, task_type=TaskType.CONVERSION), threading.Event(), lambda _: None)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    proc = psutil.Process(os.getpid())
    ram_total_gb = psutil.virtual_memory().total / (1024**3)

    # 1. Tempo real de inicializacao da UI (modo --smoke-test)
    env = os.environ.copy()
    with tempfile.TemporaryDirectory(prefix="mf_bench_") as tmp_str:
        tmp = Path(tmp_str)
        env["MEDIAFORGE_DATA_DIR"] = str(tmp / "profile")
        t0 = time.perf_counter()
        p = subprocess.Popen(
            [sys.executable, "-m", "mediaforge", "--smoke-test"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        peak_rss_mb = 0.0
        try:
            ps_child = psutil.Process(p.pid)
            while p.poll() is None:
                try:
                    # Soma processo launcher + filhos reais (python.exe real no venv do uv)
                    rss_total = ps_child.memory_info().rss
                    for sub in ps_child.children(recursive=True):
                        rss_total += sub.memory_info().rss
                    peak_rss_mb = max(peak_rss_mb, rss_total / (1024 * 1024))
                except psutil.Error:
                    pass
                time.sleep(0.05)
        finally:
            p.wait(timeout=20)
        startup_and_smoke_s = time.perf_counter() - t0
        smoke_rc = p.returncode

        # 2. Benchmarks reais de conversao
        paths = AppPaths.resolve(base_override=tmp / "data", portable=True, app_root=root)
        dm = DependencyManager(
            AppPaths(
                root_dir=root,
                data_dir=paths.data_dir,
                config_dir=paths.config_dir,
                logs_dir=paths.logs_dir,
                cache_dir=paths.cache_dir,
                tools_dir=paths.tools_dir,
                temp_dir=paths.temp_dir,
                db_path=paths.db_path,
                default_output_dir=paths.default_output_dir,
                is_portable=True,
            )
        )
        dm.detect_all()
        hw = HardwareDetector(dm)
        caps = hw.get_capabilities(force_refresh=True)

        # Imagem 1920x1080 PNG -> WebP
        img_src = tmp / "hd.png"
        Image.new("RGB", (1920, 1080), (45, 110, 210)).save(img_src, format="PNG")
        img_engine = ImageEngine()
        t0 = time.perf_counter()
        img_engine.convert(img_src, tmp / "out", "webp", {"quality": 82}, _ctx("bench img"))
        img_time = time.perf_counter() - t0

        # Documento TXT 200 linhas -> PDF -> Merge 5x
        txt_src = tmp / "doc.txt"
        txt_src.write_text("\n".join(f"Linha {i}: MediaForge benchmark real." for i in range(200)), encoding="utf-8")
        doc_engine = DocumentEngine(dm)
        t0 = time.perf_counter()
        pdf_res = doc_engine.convert(txt_src, tmp / "out", "pdf", {}, _ctx("bench pdf"))
        doc_pdf_time = time.perf_counter() - t0

        pdf_engine = PdfEngine()
        t0 = time.perf_counter()
        pdf_engine.merge_pdfs([pdf_res.output_paths[0]] * 5, tmp / "out", {"output_name": "m5"}, _ctx("bench merge"))
        pdf_merge_time = time.perf_counter() - t0

        # Video sintetico 5s 720p -> MP4 + extracao MP3
        video_time = None
        audio_time = None
        ff = dm.detect_one("ffmpeg")
        if ff.is_available and ff.executable_path is not None:
            vid_src = tmp / "sample_720p_5s.mp4"
            run_subprocess(
                [
                    str(ff.executable_path),
                    "-hide_banner",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=1280x720:rate=30:duration=5",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=440:sample_rate=44100:duration=5",
                    "-c:v",
                    "mpeg4",
                    "-c:a",
                    "aac",
                    "-shortest",
                    str(vid_src),
                ],
                timeout=30.0,
            )
            vid_engine = VideoEngine(dm, hw)
            t0 = time.perf_counter()
            vid_engine.convert(vid_src, tmp / "out", "mp4", {"max_height": 480, "crf": 24}, _ctx("bench vid"))
            video_time = time.perf_counter() - t0

            aud_engine = AudioEngine(dm, hw)
            t0 = time.perf_counter()
            aud_engine.convert(vid_src, tmp / "out", "mp3", {"audio_bitrate_kbps": 192}, _ctx("bench aud"))
            audio_time = time.perf_counter() - t0

        orphan_count = len(GLOBAL_PROCESS_REGISTRY.active_pids())
        current_rss_mb = proc.memory_info().rss / (1024 * 1024)

    lines = [
        "# Relatório de Desempenho — MediaForge",
        "",
        "Medições reais executadas no ambiente local (nenhum número estimado ou inventado).",
        "",
        "## Ambiente de Execução",
        "",
        f"- **Versão do MediaForge**: `{__version__}`",
        f"- **Sistema Operacional**: `{platform.platform()}`",
        f"- **Python**: `{platform.python_version()}` (`{platform.architecture()[0]}`)",
        f"- **CPUs lógicas**: `{os.cpu_count()}`",
        f"- **Memória RAM total**: `{ram_total_gb:.2f} GB`",
        f"- **Backends de hardware FFmpeg validados**: `{', '.join(b.value.upper() for b in caps.available_backends)}`",
        f"- **Backend recomendado**: `{caps.recommended_backend.value.upper()}`",
        "",
        "## Resultados Reais Medidos",
        "",
        "| Métrica / Cenário | Valor medido | Observação |",
        "| :--- | :--- | :--- |",
        f"| Inicialização GUI + navegação nas 11 páginas + fechamento (`--smoke-test`) | `{startup_and_smoke_s:.2f} s` | Código de saída `{smoke_rc}` |",
        f"| Pico de memória RSS do processo GUI (`--smoke-test`) | `{peak_rss_mb:.1f} MB` | PySide6 + SQLite + 11 páginas carregadas |",
        f"| Memória RSS do processo de benchmark ao final | `{current_rss_mb:.1f} MB` | Após execução dos motores |",
        f"| Imagem 1920×1080 PNG → WebP (qualidade 82) | `{img_time:.3f} s` | Pillow offline |",
        f"| Documento TXT (200 linhas) → PDF | `{doc_pdf_time:.3f} s` | ReportLab offline |",
        f"| Junção (Merge) de 5 PDFs | `{pdf_merge_time:.3f} s` | pypdf offline |",
        f"| Vídeo 720p 30fps (5s) → MP4 480p | `{f'{video_time:.2f} s' if video_time is not None else 'N/A'}` | FFmpeg real + validação FFprobe |",
        f"| Extração de áudio de vídeo (5s) → MP3 192 kbps | `{f'{audio_time:.2f} s' if audio_time is not None else 'N/A'}` | FFmpeg real + validação FFprobe |",
        f"| Processos filhos órfãos remanescentes no registro | `{orphan_count}` | Limpeza verificada ao final |",
        "",
    ]
    report_path = root / "reports" / "PERFORMANCE_REPORT.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Benchmark concluido e gravado em {report_path}")


if __name__ == "__main__":
    main()
