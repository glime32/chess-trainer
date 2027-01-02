class ChessTrainer < Formula
  desc "Window that shows the best Stockfish moves for the position you copied"
  homepage "https://github.com/glime32/chess-trainer"
  url "https://github.com/glime32/chess-trainer/releases/download/v1.1.0/chess-trainer-1.1.0.tar.gz"
  sha256 "@SHA256@"
  license "MIT"

  depends_on "pyqt"
  depends_on "python@3.15"
  depends_on "stockfish"

  resource "chess" do
    url "@CHESS_URL@"
    sha256 "@CHESS_SHA256@"
  end

  def install
    python = formula_opt_bin("python@3.15")/"python3.15"
    resource("chess").stage { (libexec/"lib").install "chess" }
    libexec.install "trainer.py"
    (bin/"chess-trainer").write_env_script python, libexec/"trainer.py",
      PYTHONPATH: libexec/"lib", STOCKFISH: formula_opt_bin("stockfish")/"stockfish"
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/chess-trainer --version")
  end
end
