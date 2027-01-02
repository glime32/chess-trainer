#!/usr/bin/env python3
# Overlay d'entraînement Stockfish — lit une FEN ou un PGN copié (presse-papier)
# Lancer 1x = ouvre, relancer = cache/affiche (à lier à un raccourci clavier)
import sys, io, os, re, json, shutil, subprocess
from datetime import date, timedelta
from pathlib import Path
import chess, chess.pgn, chess.svg, chess.engine
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QByteArray
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QMessageBox
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
try:
    from chess.svg import Arrow
except ImportError:                                   # python-chess 2
    from chess.pgn import Arrow

NAME = "chess-trainer"
VERSION = "1.1.0"
WINDOWS = sys.platform == "win32"
THINK = 1.5          # secondes de calcul
LINES = 3            # nb de meilleurs coups
SIZE = 380           # taille échiquier px
COLORS = ["#00e676cc", "#ffab00aa", "#ff174488"]
BOARD_COLORS = {"square light": "#c9b6d9", "square dark": "#610089",
                "square light lastmove": "#e6d36a", "square dark lastmove": "#b39b2c"}
DAYS = [1, 3, 7]     # une position ratée revient après 1, 3 puis 7 jours
EQUAL = 30           # centipions : un coup aussi bon que le meilleur est accepté
DATA = os.environ.get("XDG_DATA_HOME") or (WINDOWS and os.environ.get("LOCALAPPDATA")) or Path.home() / ".local/share"
SAVE = Path(DATA) / NAME / "a-revoir.json"


def find_engine():
    """STOCKFISH, puis le moteur livré à côté (Windows), puis le PATH."""
    here = Path(__file__).resolve().parent
    name = "stockfish.exe" if WINDOWS else "stockfish"
    for p in (os.environ.get("STOCKFISH"), here / "stockfish" / name, shutil.which("stockfish"),
              "/usr/games/stockfish"):                # Debian, Ubuntu
        if p and os.path.isfile(p):
            return str(p)
    return None


def parse(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        return chess.Board(text)                      # FEN
    except ValueError:
        pass
    g = chess.pgn.read_game(io.StringIO(text))        # PGN
    if g is None or g.errors:
        return None
    if g.next() is None and "FEN" not in g.headers:
        return None
    return g.end().board()


def svg_alpha(svg):
    """QtSvg ne lit pas les couleurs #RRGGBBAA de python-chess (flèches noires) :
    on les sépare en couleur + opacité."""
    return re.sub(r'(stroke|fill)="#([0-9a-fA-F]{6})([0-9a-fA-F]{2})"',
                  lambda m: f'{m[1]}="#{m[2]}" {m[1]}-opacity="{int(m[3], 16) / 255:.2f}"', svg)


def fmt(score):
    s = score.white()
    return f"#{s.mate()}" if s.is_mate() else f"{s.score() / 100:+.2f}"


def load():
    return json.loads(SAVE.read_text(encoding="utf-8")) if SAVE.exists() else {}


def save(todo):
    SAVE.parent.mkdir(parents=True, exist_ok=True)
    tmp = SAVE.with_suffix(".tmp")
    tmp.write_text(json.dumps(todo, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SAVE)


def due(todo):
    today = date.today().isoformat()
    return [k for k, p in todo.items() if p["date"] and p["date"] <= today]


def plan(p, step):
    """Range la position à l'étape donnée ; après la dernière, elle ne revient plus."""
    p["etape"] = step
    p["date"] = (date.today() + timedelta(DAYS[step])).isoformat() if step < len(DAYS) else None


def good_moves(b, infos):
    infos = [i for i in infos if i.get("pv")]
    val = [i["score"].pov(b.turn).score(mate_score=100000) for i in infos]
    return [i["pv"][0].uci() for i, v in zip(infos, val) if v >= val[0] - EQUAL]


class Worker(QThread):
    done = pyqtSignal(object, object)

    def __init__(self, path):
        super().__init__()
        self.path, self.board, self.engine = path, None, None

    def run(self):
        if self.engine is None:
            # sans ça, Windows ouvre une console noire pour le moteur
            extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}
            self.engine = chess.engine.SimpleEngine.popen_uci(self.path, **extra)
        b = self.board
        infos = self.engine.analyse(b, chess.engine.Limit(time=THINK), multipv=LINES)
        self.done.emit(b, infos)


class Overlay(QWidget):
    def __init__(self, engine_path):
        super().__init__()
        self.setWindowTitle("Chess Trainer")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("QWidget{background:#000;color:#eee;font:13px monospace}"
                           "#turn{font:bold 16px monospace;color:#d68cff}")
        self.board = self.infos = self.pending = None
        self.flip = False
        self.todo = load()
        self.quiz = self.src = self.answer = None     # position posée, case cliquée, coup joué

        lay = QVBoxLayout(self)
        lay.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)   # la fenêtre suit la longueur du texte
        self.turn = QLabel("…"); self.turn.setObjectName("turn")
        self.svg = QSvgWidget(); self.svg.setFixedSize(SIZE, SIZE)
        self.info = QLabel(""); self.info.setWordWrap(True); self.info.setFixedWidth(SIZE)
        hint = QLabel("Esc cacher · R relire · F retourner · Q quitter\n"
                      "A à revoir · E m'entraîner · glisser = bouger")
        hint.setStyleSheet("color:#777;font-size:11px")
        self.left = QLabel(""); self.left.setStyleSheet("color:#d68cff")
        for w in (self.turn, self.svg, self.info, self.left, hint):
            lay.addWidget(w)
        self.count()

        self.w = Worker(engine_path)
        self.w.done.connect(self.on_done)
        self.w.finished.connect(self.on_fin)

    # --- affichage ---
    def toggle(self):
        if self.isVisible():
            self.hide()
        else:
            self.show(); self.raise_(); self.activateWindow()
            QTimer.singleShot(150, self.reload)

    def reload(self):
        self.quiz = self.src = self.answer = None
        self.count()
        b = parse(QApplication.clipboard().text())
        if b is None:
            self.turn.setText("Presse-papier : pas de FEN/PGN")
            return
        self.board, self.infos = b, None
        self.draw()
        if b.is_game_over():
            self.info.setText(f"Partie finie : {b.result()}")
        else:
            self.pending = b.copy()
            if not self.w.isRunning():
                self.start()

    def start(self):
        self.w.board, self.pending = self.pending, None
        self.info.setText("Analyse…")
        self.w.start()

    def on_fin(self):
        if self.pending is not None:
            self.start()

    def on_done(self, b, infos):
        if self.quiz is None and self.board is not None and b.fen() == self.board.fen():
            self.infos = infos
            self.draw()

    # --- positions ratées ---
    def count(self):
        n = len(due(self.todo))
        self.left.setText(f"{n} position{'s' if n > 1 else ''} à revoir : E" if n else "")
        self.left.setVisible(n > 0)

    def add(self):
        if self.quiz or not self.infos:
            return
        b = self.board
        good = good_moves(b, self.infos)
        if not good:
            return
        p = {"bons": good, "suite": b.variation_san(self.infos[0]["pv"][:6])}
        plan(p, 0)
        self.todo[b.epd()] = p
        save(self.todo)
        self.count()
        self.draw()
        self.info.setText(self.info.text() + "\n\nNotée : elle revient demain.")

    def train(self):
        if self.quiz and not self.answer:
            return
        keys = due(self.todo)
        if not keys:
            self.left.setText("Rien à revoir aujourd'hui")
            self.left.show()
            return
        self.quiz, self.src, self.answer = keys[0], None, None
        self.board, self.infos, self.pending = chess.Board(self.quiz), None, None
        self.count()
        self.info.setText("Trouve le meilleur coup.\nClique la pièce, puis sa case.")
        self.draw()

    def square_at(self, pos):
        p = self.svg.mapFrom(self, pos)
        if not self.svg.rect().contains(p):
            return None
        box = self.svg.renderer().viewBoxF().width()
        edge = (box - 8 * chess.svg.SQUARE_SIZE) / 2
        x, y = (int((v * box / SIZE - edge) // chess.svg.SQUARE_SIZE) for v in (p.x(), p.y()))
        if not (0 <= x < 8 and 0 <= y < 8):
            return None
        white = self.board.turn ^ self.flip
        return chess.square(x, 7 - y) if white else chess.square(7 - x, y)

    def click(self, sq):
        b = self.board
        if sq is not None and b.color_at(sq) == b.turn:
            self.src = sq
        elif sq is not None and self.src is not None:
            m = next((m for m in b.legal_moves if (m.from_square, m.to_square) == (self.src, sq)), None)
            if m:
                self.check(m)
            self.src = None
        self.draw()

    def check(self, m):
        p = self.todo[self.quiz]
        # la pièce de promotion n'est pas demandée
        ok = m.uci()[:4] in [u[:4] for u in p["bons"]]
        self.answer = m
        plan(p, p["etape"] + 1 if ok else 0)
        save(self.todo)
        if not ok:
            back = "Raté : elle revient demain."
        elif p["date"]:
            back = f"Bien vu : elle revient dans {DAYS[p['etape']]} jours."
        else:
            back = "Bien vu : elle est acquise."
        self.info.setText(f"{back}\n{p['suite']}")
        self.count()

    def draw(self):
        b = self.board
        txt = "Trait : " + ("BLANCS" if b.turn else "NOIRS")
        if b.is_check():
            txt += "  — ÉCHEC"
        self.turn.setText(txt)

        arrows, lines, fill = [], [], {}
        if self.src is not None:
            fill[self.src] = COLORS[1]
        if self.answer:
            best = chess.Move.from_uci(self.todo[self.quiz]["bons"][0])
            if self.answer.uci()[:4] not in [u[:4] for u in self.todo[self.quiz]["bons"]]:
                arrows.append(Arrow(self.answer.from_square, self.answer.to_square, color=COLORS[2]))
            else:
                best = self.answer
            arrows.append(Arrow(best.from_square, best.to_square, color=COLORS[0]))
        for i, inf in enumerate(self.infos or []):
            pv = inf.get("pv")
            if not pv:
                continue
            m = pv[0]
            arrows.append(Arrow(m.from_square, m.to_square, color=COLORS[i % len(COLORS)]))
            lines.append(f"{i + 1}. {b.san(m):<7} {fmt(inf['score']):>7}   {b.variation_san(pv[:6])}")

        svg = chess.svg.board(b, orientation=b.turn ^ self.flip, arrows=arrows, fill=fill,
                              lastmove=b.peek() if b.move_stack else None,
                              size=SIZE, colors=BOARD_COLORS)
        self.svg.load(QByteArray(svg_alpha(svg).encode()))
        if self.infos is not None:
            self.info.setText("\n".join(lines) or "Aucun coup")

    # --- entrées ---
    def keyPressEvent(self, e):
        k, mod = e.key(), e.modifiers()
        if k == Qt.Key.Key_Escape:
            self.hide()
        elif k == Qt.Key.Key_R or (k == Qt.Key.Key_V and mod & Qt.KeyboardModifier.ControlModifier):
            self.reload()
        elif k == Qt.Key.Key_F and self.board:
            self.flip = not self.flip
            self.draw()
        elif k == Qt.Key.Key_A:
            self.add()
        elif k == Qt.Key.Key_E:
            self.train()
        elif k == Qt.Key.Key_Q:
            QApplication.quit()

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return
        if self.quiz and not self.answer and self.svg.geometry().contains(e.position().toPoint()):
            self.click(self.square_at(e.position().toPoint()))
        elif self.windowHandle():
            self.windowHandle().startSystemMove()   # marche sous Wayland


def main():
    if "--version" in sys.argv:
        print(NAME, VERSION)
        return
    app = QApplication(sys.argv)
    app.setDesktopFileName(NAME)

    # déjà lancé ? -> toggle et sortir
    s = QLocalSocket()
    s.connectToServer(NAME)
    if s.waitForConnected(300):
        s.disconnectFromServer()
        return

    path = find_engine()
    if not path:
        msg = "Stockfish introuvable : installe le paquet stockfish."
        QMessageBox.critical(None, NAME, msg)
        sys.exit(msg)

    QLocalServer.removeServer(NAME)
    srv = QLocalServer()
    srv.listen(NAME)
    ov = Overlay(path)

    def on_conn():
        c = srv.nextPendingConnection()
        if c:
            c.disconnectFromServer()
        ov.toggle()

    srv.newConnection.connect(on_conn)

    def cleanup():
        if ov.w.isRunning():
            ov.w.wait()
        if ov.w.engine:
            ov.w.engine.quit()

    app.aboutToQuit.connect(cleanup)
    ov.toggle()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
