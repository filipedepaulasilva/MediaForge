"""Gera mediaforge.ico multi-resolucao e logo.png a partir do SVG oficial."""

from __future__ import annotations

import shutil
import threading
from pathlib import Path

from mediaforge.core.constants import TaskType
from mediaforge.engines.images.image_engine import ImageEngine
from mediaforge.models.task import TaskItem
from mediaforge.services.task_manager import TaskContext


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    svg_path = root / "src" / "mediaforge" / "resources" / "icons" / "mediaforge.svg"
    res_icons = root / "src" / "mediaforge" / "resources" / "icons"
    assets_dir = root / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    engine = ImageEngine()
    ctx = TaskContext(TaskItem(title="Generate Icon", task_type=TaskType.IMAGE_TOOL), threading.Event(), lambda _: None)

    ico_target = res_icons / "mediaforge.ico"
    ico_target.unlink(missing_ok=True)
    ico_res = engine.convert(
        svg_path,
        res_icons,
        "ico",
        {"width": 256, "height": 256, "ico_sizes": [16, 24, 32, 48, 64, 128, 256]},
        ctx,
    )
    generated_ico = ico_res.output_paths[0]
    if generated_ico != ico_target:
        shutil.move(str(generated_ico), str(ico_target))
    shutil.copy2(ico_target, assets_dir / "mediaforge.ico")

    png_target = assets_dir / "logo.png"
    png_target.unlink(missing_ok=True)
    png_res = engine.convert(svg_path, assets_dir, "png", {"width": 256, "height": 256}, ctx)
    shutil.move(str(png_res.output_paths[0]), str(png_target))
    print(f"Assets gerados: {ico_target}, {assets_dir / 'mediaforge.ico'}, {png_target}")


if __name__ == "__main__":
    main()
