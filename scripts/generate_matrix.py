"""Gera `docs/FORMAT_COMPATIBILITY.md` diretamente a partir do FormatRegistry."""

from __future__ import annotations

from pathlib import Path

from mediaforge.core.format_registry import DEFAULT_FORMAT_REGISTRY


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    target = root / "docs" / "FORMAT_COMPATIBILITY.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    content = DEFAULT_FORMAT_REGISTRY.generate_markdown_matrix()
    target.write_text(content, encoding="utf-8")
    print(f"Matriz sincronizada em {target} ({len(DEFAULT_FORMAT_REGISTRY.all_rules())} regras).")


if __name__ == "__main__":
    main()
