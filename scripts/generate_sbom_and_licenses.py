"""Gera SBOM CycloneDX 1.5 JSON, inventario de dependencias e relatorio de licencas reais."""

from __future__ import annotations

import importlib.metadata as md
import json
import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

from mediaforge import __app_name__, __license__, __version__


def _norm_pkg(name: str) -> str:
    """Normaliza nome de pacote conforme PEP 503."""
    return re.sub(r"[-_.]+", "-", name.strip()).lower()


def _load_runtime_packages_from_lock(root: Path) -> set[str] | None:
    """Extrai os nomes normalizados dos pacotes de runtime presentes em requirements.lock."""
    lock_file = root / "requirements.lock"
    if not lock_file.is_file():
        return None
    names: set[str] = set()
    for raw in lock_file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "-")):
            continue
        pkg = re.split(r"[=<>!~;\[ ]", line, maxsplit=1)[0].strip()
        if pkg:
            names.add(_norm_pkg(pkg))
    return names or None


# Fallback caso requirements.lock ainda nao exista (nomes normalizados PEP 503)
DEV_ONLY_PACKAGES = frozenset(
    {
        "pytest",
        "pytest-qt",
        "pytest-cov",
        "coverage",
        "iniconfig",
        "pluggy",
        "ruff",
        "mypy",
        "mypy-extensions",
        "librt",
        "pathspec",
        "bandit",
        "stevedore",
        "pyyaml",
        "pip-audit",
        "pip-api",
        "pip-requirements-parser",
        "cachecontrol",
        "cyclonedx-python-lib",
        "boolean-py",
        "license-expression",
        "packageurl-python",
        "py-serializable",
        "sortedcontainers",
        "filelock",
        "msgpack",
        "rich",
        "markdown-it-py",
        "mdurl",
        "pygments",
        "pyinstaller",
        "pyinstaller-hooks-contrib",
        "altgraph",
        "pefile",
        "pywin32-ctypes",
        "setuptools",
        "pip",
        "tomli",
        "tomli-w",
        "ast-serialize",
        "colorama",
        "platformdirs",
        "pyparsing",
        "types-beautifulsoup4",
        "types-defusedxml",
        "types-html5lib",
        "types-markdown",
        "types-psutil",
        "types-reportlab",
        "types-webencodings",
    }
)


def _extract_license(dist: md.Distribution) -> str:
    meta = dist.metadata
    expr = meta.get("License-Expression")
    if expr and expr.strip():
        return expr.strip()
    lic = meta.get("License")
    if lic and lic.strip() and lic.strip().upper() != "UNKNOWN":
        first = lic.strip().splitlines()[0].strip()
        if len(first) <= 90:
            return first
    classifiers = meta.get_all("Classifier") or []
    lic_cls = [c.split("::")[-1].strip() for c in classifiers if c.startswith("License ::")]
    if lic_cls:
        return " / ".join(dict.fromkeys(lic_cls))
    return "Verificar metadados do pacote"


def _classify_copyleft(lic: str) -> str:
    upper = lic.upper()
    if "AGPL" in upper:
        return "AGPL (Proibido no bundle)"
    if "LGPL" in upper:
        return "Weak Copyleft (LGPL — compatível com MIT via --onedir)"
    if "GPL" in upper and "LGPL" not in upper:
        return "Strong Copyleft (GPL — avaliar/evitar no bundle)"
    return "Permissiva / Domínio Público"


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    reports_dir = root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    runtime_rows: list[dict[str, str]] = []
    dev_rows: list[dict[str, str]] = []
    components: list[dict[str, object]] = []

    runtime_from_lock = _load_runtime_packages_from_lock(root)
    dists = sorted(md.distributions(), key=lambda d: (d.metadata.get("Name") or "").lower())
    seen: set[str] = set()
    for dist in dists:
        name = (dist.metadata.get("Name") or "").strip()
        key = _norm_pkg(name)
        if not name or key in seen or key == "mediaforge":
            continue
        seen.add(key)
        version = dist.version
        lic = _extract_license(dist)
        if runtime_from_lock is not None:
            scope = "runtime" if key in runtime_from_lock else "dev"
        else:
            scope = "dev" if key in DEV_ONLY_PACKAGES else "runtime"
        classification = _classify_copyleft(lic)
        homepage = dist.metadata.get("Home-page") or ""
        if not homepage:
            for url_line in dist.metadata.get_all("Project-URL") or []:
                if "," in url_line:
                    homepage = url_line.split(",", 1)[1].strip()
                    break

        row = {
            "name": name,
            "version": version,
            "license": lic,
            "classification": classification,
            "scope": scope,
            "url": homepage,
        }
        if scope == "runtime":
            runtime_rows.append(row)
        else:
            dev_rows.append(row)

        components.append(
            {
                "type": "library",
                "name": name,
                "version": version,
                "purl": f"pkg:pypi/{key}@{version}",
                "scope": "required" if scope == "runtime" else "optional",
                "licenses": [{"license": {"name": lic}}],
            }
        )

    # 1. SBOM CycloneDX 1.5 JSON
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(),
            "component": {
                "type": "application",
                "name": __app_name__,
                "version": __version__,
                "licenses": [{"license": {"id": __license__}}],
            },
        },
        "components": components,
    }
    sbom_path = reports_dir / "sbom-cyclonedx.json"
    sbom_path.write_text(json.dumps(sbom, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Relatorio de Licencas (`reports/LICENSE_REPORT.md`)
    lines = [
        "# Relatório de Auditoria de Licenças — MediaForge",
        "",
        f"- **Versão auditada**: `{__version__}`",
        f"- **Licença do código próprio**: `{__license__}` (separada das licenças de terceiros)",
        f"- **Dependências Python de runtime**: {len(runtime_rows)}",
        f"- **Dependências Python exclusivas de dev/build**: {len(dev_rows)}",
        "- **SBOM gerado**: `reports/sbom-cyclonedx.json` (CycloneDX 1.5)",
        "",
        "## Decisões Jurídicas e de Redistribuição",
        "",
        "1. **Código próprio em MIT**: compatível com todas as dependências de runtime escolhidas.",
        "2. **PySide6 / Qt (`LGPL-3.0-only`) e py7zr (`LGPL-2.1-or-later`)**: empacotamento obrigatório em PyInstaller **`--onedir`** (DLLs e bibliotecas dinâmicas soltas e substituíveis), com inclusão dos avisos de licença em `licenses/` e `THIRD_PARTY_NOTICES.md`, além da publicação integral do arquivo `.spec` e instruções de rebuild.",
        "3. **Ausência de dependências GPL/AGPL no bundle Python**: `mutagen` (GPL-2.0-or-later) foi removido explicitamente (substituído por `yt-dlp` + `yt-dlp-ejs` + FFmpeg) e `ebooklib` (AGPL-3.0) não foi adotado (substituído por parser/gerador EPUB nativo com `zipfile` + `defusedxml`).",
        "4. **FFmpeg / FFprobe**: utiliza-se exclusivamente build **LGPL-shared** (`BtbN/FFmpeg-Builds` `win64-lgpl-shared`, sem `libx264`/`libx265` GPL) para redistribuição opcional/local, ou obtenção direta pelo usuário via Dependency Manager a partir da fonte oficial. Builds GPL do FFmpeg não são embutidos no instalador.",
        "5. **Deno**: licenciado sob **MIT**, totalmente compatível para empacotamento ou download oficial com verificação SHA-256.",
        "6. **Ferramentas opcionais externas** (LibreOffice MPL-2.0, Pandoc GPL-2.0+, Tesseract Apache-2.0, Calibre GPL-3.0, ImageMagick, 7-Zip LGPL/unRAR): **NÃO são empacotadas** nos binários do MediaForge; são invocadas apenas como processos CLI separados quando instaladas pelo próprio usuário.",
        "",
        "## Inventário de Dependências de Runtime (Empacotadas)",
        "",
        "| Pacote | Versão | Licença | Classificação |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in runtime_rows:
        lines.append(f"| `{r['name']}` | `{r['version']}` | {r['license']} | {r['classification']} |")

    lines.extend(
        [
            "",
            "## Dependências Exclusivas de Desenvolvimento / Build (Não Redistribuídas)",
            "",
            "| Pacote | Versão | Licença |",
            "| :--- | :--- | :--- |",
        ]
    )
    for d in dev_rows:
        lines.append(f"| `{d['name']}` | `{d['version']}` | {d['license']} |")

    (reports_dir / "LICENSE_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 3. THIRD_PARTY_NOTICES.md
    notices = [
        "# Avisos de Software de Terceiros — MediaForge",
        "",
        "O código-fonte original do **MediaForge** é licenciado sob a **Licença MIT** (consulte `LICENSE`).",
        "O MediaForge utiliza e/ou se integra aos seguintes componentes de terceiros, cada qual regido por sua própria licença:",
        "",
        "## Componentes Python Empacotados",
        "",
        "| Componente | Versão | Licença | Referência |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in runtime_rows:
        url = r["url"] or f"https://pypi.org/project/{r['name']}/"
        notices.append(f"| {r['name']} | {r['version']} | {r['license']} | {url} |")

    notices.extend(
        [
            "",
            "## Obrigações LGPL e Código-Fonte Correspondente (PySide6/Qt, py7zr, FFmpeg, CPython)",
            "",
            "- **CPython Runtime**: redistribuído sob a licença **PSF-2.0** (https://docs.python.org/3/license.html; consulte `licenses/PSF-2.0-NOTICE.txt`).",
            "- **Qt for Python (PySide6)** (`LGPL-3.0-only`) e **py7zr** (`LGPL-2.1-or-later`):",
            "  - Os pacotes distribuídos (instalador e versão portátil) são gerados obrigatoriamente em formato PyInstaller **`--onedir`** mantendo as bibliotecas dinâmicas (`.dll`/`.pyd`) soltas e substituíveis pelo usuário.",
            "  - Código-fonte correspondente do PySide6/Qt: https://code.qt.io/cgit/pyside/pyside-setup.git/",
            "  - Código-fonte correspondente do py7zr: https://github.com/miurahr/py7zr",
            "  - Script de empacotamento e rebuild do MediaForge: `installer/mediaforge.spec` e `docs/BUILD.md`.",
            "- Os avisos e textos de referência das licenças encontram-se no diretório `licenses/`.",
            "",
            "## Ferramentas Externas (Obtidas Separadamente ou em Build LGPL/MIT/BSD)",
            "",
            "- **FFmpeg / FFprobe** — **LGPL-2.1+** (build `win64-lgpl-shared` de https://github.com/BtbN/FFmpeg-Builds, código-fonte oficial em https://ffmpeg.org/download.html; bibliotecas compartilhadas `.dll` soltas em `tools/ffmpeg/bin/` permitindo substituição). Builds GPL não são embutidos por padrão.",
            "- **OpenH264 (`libopenh264`)** — **BSD-2-Clause** (embutido no build LGPL do FFmpeg para codificação H.264 em CPU sem GPL; https://github.com/cisco/openh264; consulte `licenses/BSD-2-CLAUSE-OPENH264.txt`).",
            "- **Deno** — **MIT License** (https://github.com/denoland/deno).",
            "- **yt-dlp e yt-dlp-ejs** — **Unlicense / MIT / ISC** (https://github.com/yt-dlp/yt-dlp).",
            "- **Ferramentas opcionais instaladas pelo usuário** (NÃO empacotadas nos binários): LibreOffice (MPL-2.0), Pandoc (GPL-2.0+), Tesseract OCR (Apache-2.0), Calibre (GPL-3.0), ImageMagick (ImageMagick License), 7-Zip (LGPL-2.1+ com cláusula unRAR).",
            "",
        ]
    )
    (root / "THIRD_PARTY_NOTICES.md").write_text("\n".join(notices), encoding="utf-8")
    print(f"SBOM e licencas gerados: {len(runtime_rows)} runtime, {len(dev_rows)} dev.")


if __name__ == "__main__":
    main()
