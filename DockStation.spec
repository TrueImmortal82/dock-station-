# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['dock_windows.py'],
    pathex=[],
    binaries=[],
    datas=[("phone/" + f, "phone") for f in (
        "handler.sh", "apps.tsv", "apps_enabled", "head.html", "tail.html", "home.html",
        "empty.html", "404.html", "Ubuntu-R.ttf", "pixel.ttf")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DockStation',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
