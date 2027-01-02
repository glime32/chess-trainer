class ChessTrainer < Formula
  desc "Window that shows the best Stockfish moves for the position you copied"
  homepage "https://github.com/glime32/chess-trainer"
  url "https://github.com/glime32/chess-trainer/releases/download/v1.1.0/chess-trainer-1.1.0.tar.gz"
  sha256 "94e55a22524e5c41220b7433d6155ff192f99931bf2df3a22a6e4a32131e4d44"
  license "MIT"

  depends_on "pyqt"
  depends_on "python@3.15"
  depends_on "stockfish"

  resource "chess" do
    url "https://files.pythonhosted.org/packages/68/a9/5d6e9425b53f309629e19e88eed5ad8ec2eb640718ba21e17611f79ecb8f/chess-2.1.0.tar.gz"
    sha256 "6ab7bbe593fd7a7462b51d2e929f40bc166727204875b3fcd02cbb4d7cd0e8ea"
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
