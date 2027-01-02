#!/bin/sh
# Builds dist/chess-trainer-<version>-x86_64.AppImage with Python, PyQt6 and Stockfish inside.
# DL=/folder/with/downloads sh packaging/appimage.sh   (after dist.sh)
# DL holds cpython-*-install_only_stripped.tar.gz, the Linux wheels of PyQt6, PyQt6-Qt6 and PyQt6-sip,
# chess-*.tar.gz, stockfish-linux-x86-64-universal.tar.gz, appimagetool-x86_64.AppImage and runtime-x86_64.
set -eu
cd "$(dirname "$0")/.."
: "${DL:?the folder with the downloaded files}"
v=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' trainer.py)
mkdir -p dist
rm -rf dist/AppDir
mkdir -p dist/AppDir/app/stockfish

python3 -I - "$DL" dist/AppDir <<'PY'
import pathlib, shutil, sys, tarfile, zipfile

dl, app = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
work = app.parent / "unpacked"


def one(pattern):
    (f,) = dl.glob(pattern)
    return f


def untar(pattern, where):
    with tarfile.open(one(pattern)) as t:
        t.extractall(where, filter="tar")


untar("cpython-*.tar.gz", app)
site = app / "python/lib/python3.13/site-packages"
for w in ("pyqt6-*manylinux*.whl", "pyqt6_qt6-*manylinux*.whl", "pyqt6_sip-*manylinux*.whl"):
    zipfile.ZipFile(one(w)).extractall(site)

qt = site / "PyQt6/Qt6"
for d in ("qml", "translations"):
    shutil.rmtree(qt / d, ignore_errors=True)
for pat in ("libQt6Quick*", "libQt6Qml*", "libQt6Designer*", "libQt6Pdf*", "libQt6Multimedia*",
            "libQt6ShaderTools*", "libQt63D*", "libav*", "libsw*"):
    for f in (qt / "lib").glob(pat):
        f.unlink()

untar("chess-*.tar.gz", work)
(src,) = work.glob("chess-*")
shutil.copytree(src / "chess", site / "chess")
shutil.copy(src / "LICENSE.txt", site / "chess/LICENSE.txt")

untar("stockfish-linux-*.tar.gz", work / "sf")
(exe,) = [f for f in (work / "sf").rglob("stockfish*") if f.is_file() and f.open("rb").read(4) == b"\x7fELF"]
shutil.copy(exe, app / "app/stockfish/stockfish")
(app / "app/stockfish/stockfish").chmod(0o755)
for f in (work / "sf").rglob("*"):
    if f.name in ("Copying.txt", "AUTHORS"):
        shutil.copy(f, app / "app/stockfish" / f.name)
(app / "app/stockfish/SOURCE.txt").write_text("Stockfish is GPL-3. Source: https://github.com/official-stockfish/Stockfish\n")
shutil.rmtree(work)
PY

cp trainer.py LICENSE dist/AppDir/app/
cp packaging/chess-trainer.desktop packaging/chess-trainer.png dist/AppDir/
cat > dist/AppDir/AppRun <<'EOF'
#!/bin/sh
here=${APPDIR:-$(dirname "$(readlink -f "$0")")}
unset PYTHONHOME PYTHONPATH
exec "$here/python/bin/python3" -I -B "$here/app/trainer.py" "$@"
EOF
chmod 755 dist/AppDir/AppRun
cp "$DL/appimagetool-x86_64.AppImage" dist/appimagetool
chmod 755 dist/appimagetool
ARCH=x86_64 VERSION=$v dist/appimagetool --appimage-extract-and-run --no-appstream \
    --runtime-file "$DL/runtime-x86_64" dist/AppDir "dist/chess-trainer-$v-x86_64.AppImage"
rm -rf dist/AppDir dist/appimagetool
