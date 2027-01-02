#!/bin/sh
# Builds dist/: source archive and a Windows zip with Python, PyQt6 and Stockfish inside.
# ZIG=/path/to/zig DL=/folder/with/downloads sh packaging/dist.sh
# DL holds python-*-embed-amd64.zip, the Windows wheels of PyQt6, PyQt6-Qt6 and PyQt6-sip,
# chess-*.tar.gz and stockfish-windows-x86-64-universal.zip.
set -eu
cd "$(dirname "$0")/.."
: "${DL:?the folder with the downloaded files}"
ZIG=${ZIG:-$(command -v zig)}
v=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' trainer.py)
export SOURCE_DATE_EPOCH=0
rm -rf dist
mkdir -p dist/src/chess-trainer-"$v" dist/win/runtime/Lib/site-packages dist/win/stockfish

cp LICENSE Makefile README.md README.fr.md requirements.txt trainer.py test_trainer.py dist/src/chess-trainer-"$v"/
# only what "make install" needs: the recipes carry this archive's checksum
mkdir dist/src/chess-trainer-"$v"/packaging
cp packaging/chess-trainer.desktop packaging/chess-trainer.png dist/src/chess-trainer-"$v"/packaging/
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 --mode=u=rwX,go=rX -C dist/src -cf - chess-trainer-"$v" | gzip -9n > dist/chess-trainer-"$v".tar.gz

python3 -I - "$DL" dist "$v" <<'PY'
import pathlib, shutil, sys, tarfile, zipfile

dl, dist, version = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
win, work = dist / "win", dist / "unpacked"
site = win / "runtime/Lib/site-packages"


def one(pattern):
    (f,) = dl.glob(pattern)
    return f


zipfile.ZipFile(one("python-*-embed-amd64.zip")).extractall(win / "runtime")
for w in ("pyqt6-*win_amd64.whl", "pyqt6_qt6-*win_amd64.whl", "pyqt6_sip-*win_amd64.whl"):
    zipfile.ZipFile(one(w)).extractall(site)
(pth,) = (win / "runtime").glob("python*._pth")
pth.write_text(pth.read_text() + "Lib\\site-packages\n")

# the parts of Qt this window never loads
qt = site / "PyQt6/Qt6"
for d in ("qml", "translations"):
    shutil.rmtree(qt / d, ignore_errors=True)
for pat in ("Qt6Quick*", "Qt6Qml*", "Qt6Designer*", "Qt6Pdf*", "Qt6Multimedia*", "Qt6ShaderTools*",
            "Qt63D*", "av*.dll", "sw*.dll"):
    for f in (qt / "bin").glob(pat):
        f.unlink()

with tarfile.open(one("chess-*.tar.gz")) as t:
    t.extractall(work, filter="data")
(src,) = work.glob("chess-*")
shutil.copytree(src / "chess", site / "chess")
shutil.copy(src / "LICENSE.txt", site / "chess/LICENSE.txt")

zipfile.ZipFile(one("stockfish-windows-*.zip")).extractall(work / "sf")
(exe,) = (work / "sf").rglob("*.exe")
shutil.copy(exe, win / "stockfish/stockfish.exe")
for f in (work / "sf").rglob("*"):
    if f.name in ("Copying.txt", "AUTHORS"):
        shutil.copy(f, win / "stockfish" / f.name)
(win / "stockfish/SOURCE.txt").write_text("Stockfish is GPL-3. Source: https://github.com/official-stockfish/Stockfish\n")
shutil.rmtree(work)
PY

"$ZIG" rc /:no-preprocess packaging/windows/chess-trainer.rc dist/chess-trainer.res 2>/dev/null ||
    (cd packaging/windows && "$ZIG" rc chess-trainer.rc ../../dist/chess-trainer.res)
"$ZIG" cc -target x86_64-windows-gnu -mcpu=x86_64 -municode -Wl,--subsystem,windows -Os -s -o dist/win/chess-trainer.exe \
    packaging/windows/launcher.c dist/chess-trainer.res -luser32
rm -f dist/win/chess-trainer.pdb dist/chess-trainer.res
cp LICENSE README.md README.fr.md trainer.py dist/win/
{ printf 'runtime/ is the official Python distribution (runtime/LICENSE.txt).\n'
  printf 'runtime/Lib/site-packages holds PyQt6 (GPL-3), Qt 6 (LGPL-3) and python-chess (GPL-3), each with its licence.\n'
  printf 'Taken together, this download is distributed under the GPL-3. stockfish/ is Stockfish (GPL-3).\n'
  printf 'chess-trainer.exe contains the mingw-w64 runtime.\n\n'
  cat "$(dirname "$ZIG")"/lib/libc/mingw/COPYING; } > dist/win/LICENCES-TIERS.txt
python3 -I - dist/win dist/chess-trainer-"$v"-windows-x86_64.zip <<'PY'
import os, sys, zipfile

src, out = sys.argv[1:]
files = sorted(os.path.relpath(os.path.join(d, f), src) for d, _, names in os.walk(src) for f in names)
with zipfile.ZipFile(out, "w") as z:
    for f in files:
        i = zipfile.ZipInfo(f.replace(os.sep, "/"), (1980, 1, 1, 0, 0, 0))
        i.compress_type = zipfile.ZIP_DEFLATED
        i.external_attr = 0o644 << 16
        with open(os.path.join(src, f), "rb") as h:
            z.writestr(i, h.read())
PY
rm -rf dist/src
