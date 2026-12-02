# -*- mode: python ; coding: utf-8 -*-
"""Especificacao PyInstaller --onedir do MediaForge (conformidade LGPLv3 PySide6 / py7zr)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"

datas = [
    (str(SRC / "mediaforge" / "resources"), "mediaforge/resources"),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "THIRD_PARTY_NOTICES.md"), "."),
    (str(ROOT / "licenses"), "licenses"),
    (str(ROOT / "installer" / "mediaforge.spec"), "installer"),
]
datas += collect_data_files("certifi")
datas += collect_data_files("yt_dlp_ejs")
datas += collect_data_files("pypdfium2_raw")

hiddenimports = [
    "yt_dlp_ejs",
    "pillow_heif",
    "pypdfium2",
    "pyzipper",
    "py7zr",
    "pysubs2",
    "charset_normalizer",
    "defusedxml.ElementTree",
    "reportlab.graphics.barcode",
]
hiddenimports += collect_submodules("yt_dlp.extractor")

# Exclui modulos pesados do Qt6 nao utilizados para manter o pacote enxuto
excludes = [
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DExtras",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuick3D",
    "PySide6.QtQml",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtPositioning",
    "PySide6.QtSensors",
    "PySide6.QtSerialPort",
    "PySide6.QtSql",
    "PySide6.QtTest",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "tkinter",
    "pytest",
    "mypy",
    "ruff",
    "bandit",
]

a = Analysis(
    [str(SRC / "mediaforge" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MediaForge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(SRC / "mediaforge" / "resources" / "icons" / "mediaforge.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MediaForge",
)
