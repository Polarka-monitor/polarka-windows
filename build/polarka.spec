# PyInstaller spec: one folder with Polarka.exe, the Python runtime and IronMiner next to it.
# Run from the repository root after build/fetch_ironminer.py: pyinstaller build/polarka.spec
import os

root = os.path.abspath(".")

a = Analysis(
    [os.path.join(root, "polarka_windows", "__main__.py")],
    pathex=[root, os.path.join(root, "vendor")],
    datas=[
        (os.path.join(root, "vendor", "polarka_agent", "english.txt"), "polarka_agent"),
        (os.path.join(root, "build", "ironminer"), "ironminer"),
        (os.path.join(root, "THIRD_PARTY.md"), "."),
        (os.path.join(root, "LICENSE"), "."),
        (os.path.join(root, "README.md"), "."),
    ],
    hiddenimports=["polarka_agent.keys", "polarka_agent.tx", "polarka_agent.server", "polarka_agent.wallet"],
    excludes=["unittest", "pydoc", "test"],
)
pyz = PYZ(a.pure)
# contents_directory ".": the ironminer folder, THIRD_PARTY.md and the licences sit beside Polarka.exe, as the texts say
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Polarka", console=False, upx=False, contents_directory=".")
coll = COLLECT(exe, a.binaries, a.datas, name="Polarka", upx=False)
