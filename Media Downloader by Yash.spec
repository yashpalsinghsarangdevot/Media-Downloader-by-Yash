# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all, collect_data_files

ejs_datas, ejs_binaries, ejs_hiddenimports = collect_all('yt_dlp_ejs')
certifi_datas = collect_data_files('certifi')

a = Analysis(
    ['launch.py'],
    pathex=[],
    binaries=[
        ('ffmpeg.exe', '.'),
        ('ffprobe.exe', '.'),
        ('deno.exe', '.'),
    ] + ejs_binaries,
    datas=[
        ('assets/logo.png', 'assets'),
        ('assets/logo.ico', 'assets'),
    ] + ejs_datas + certifi_datas,
    hiddenimports=ejs_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'unittest', 'pydoc', 'test', 'tests',
        'matplotlib', 'numpy', 'pandas', 'scipy', 'playwright',
        'PyQt6.QtWebEngine', 'PyQt6.QtWebEngineCore', 'PyQt6.QtWebEngineWidgets',
        'PyQt6.QtQml', 'PyQt6.QtQuick', 'PyQt6.QtSql', 'PyQt6.QtMultimedia',
        'PyQt6.QtBluetooth', 'PyQt6.QtNfc', 'PyQt6.QtPositioning', 'PyQt6.QtSensors',
        'PyQt6.QtSerialPort', 'PyQt6.QtTest', 'PyQt6.QtXml', 'PyQt6.QtDesigner',
        'PyQt6.QtHelp', 'PyQt6.QtOpenGL', 'PyQt6.QtPdf', 'PyQt6.QtPrintSupport',
        'PyQt6.QtSvg', 'PyQt6.QtNetwork',
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Media Downloader by Yash',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\logo.ico'],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Media Downloader by Yash',
)
