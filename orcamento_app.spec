# -*- mode: python ; coding: utf-8 -*-
import os

# Obtém o diretório atual
current_dir = os.path.abspath(os.getcwd())

a = Analysis(
    ['orcamento_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        (os.path.join(current_dir, 'Roboto-Regular.ttf'), '.'),
        (os.path.join(current_dir, 'Roboto-Bold.ttf'), '.'),
        (os.path.join(current_dir, 'logo.png'), '.'),
        (os.path.join(current_dir, 'whatsapp.png'), '.'),
    ],
    hiddenimports=['PIL', 'PIL._tkinter_finder'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='orcamento_app',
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
    icon=os.path.join(current_dir, 'acjlajes.ico')
) 