{ lib, stdenv, fetchurl, python3, qt6, stockfish, makeWrapper }:

let
  python = python3.withPackages (p: [ p.pyqt6 p.chess ]);
in
stdenv.mkDerivation rec {
  pname = "chess-trainer";
  version = "1.1.0";

  src = fetchurl {
    url = "https://github.com/glime32/chess-trainer/releases/download/v${version}/chess-trainer-${version}.tar.gz";
    sha256 = "94e55a22524e5c41220b7433d6155ff192f99931bf2df3a22a6e4a32131e4d44";
  };

  nativeBuildInputs = [ qt6.wrapQtAppsHook makeWrapper ];
  buildInputs = [ qt6.qtbase qt6.qtsvg qt6.qtwayland ];
  dontBuild = true;
  makeFlags = [ "PREFIX=$(out)" ];

  postFixup = ''
    rm $out/bin/chess-trainer
    makeWrapper ${python}/bin/python3 $out/bin/chess-trainer \
      --add-flags $out/share/chess-trainer/trainer.py \
      --set-default STOCKFISH ${lib.getExe stockfish} \
      "''${qtWrapperArgs[@]}"
  '';

  meta = {
    description = "Window that shows the best Stockfish moves for the position you copied";
    homepage = "https://github.com/glime32/chess-trainer";
    license = lib.licenses.mit;
    mainProgram = "chess-trainer";
  };
}
