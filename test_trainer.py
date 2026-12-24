#!/usr/bin/env python3
# python3 test_trainer.py : sans écran ni Stockfish (un faux moteur répond à sa place)
import os, sys, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["XDG_DATA_HOME"] = tempfile.mkdtemp(prefix="chess-trainer-")

import chess
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
import trainer

ENGINE = f"""#!{sys.executable}
import chess
b = chess.Board()
for l in iter(input, "quit"):
    if l == "uci": print("option name MultiPV type spin default 1 min 1 max 9\\nuciok", flush=True)
    elif l == "isready": print("readyok", flush=True)
    elif l.startswith("position fen"): b = chess.Board(" ".join(l.split()[2:8]))
    elif l == "position startpos": b = chess.Board()
    elif l.startswith("go"):
        ms = sorted(b.legal_moves, key=lambda m: not m.promotion)
        mate = [m for m in ms if b.gives_check(m) and (b.push(m), b.is_checkmate(), b.pop())[1]]
        lines = [("mate 1", m) for m in mate] or list(zip(("cp 40", "cp 20", "cp -200"), ms))
        for i, (s, m) in enumerate(lines[:3]):
            print(f"info depth 1 multipv {{i + 1}} score {{s}} pv {{m.uci()}}")
        print("bestmove", lines[0][1].uci(), flush=True)
"""
MATE = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4"
BLACK = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2"
PROMO = "7k/P7/8/8/8/8/8/K7 w - - 0 1"

app = QApplication([])


class Review(unittest.TestCase):
    def setUp(self):
        trainer.THINK = 0.1
        trainer.SAVE.unlink(missing_ok=True)
        f = Path(os.environ["XDG_DATA_HOME"]) / "moteur"
        f.write_text(ENGINE)
        f.chmod(0o755)
        self.ov = trainer.Overlay(str(f))

    def tearDown(self):
        self.ov.w.wait()
        if self.ov.w.engine:
            self.ov.w.engine.quit()

    def show(self, fen):
        app.clipboard().setText(fen)
        self.ov.show()
        self.ov.reload()
        for _ in range(100):
            if self.ov.infos is None:
                QTest.qWait(50)
        self.assertIsNotNone(self.ov.infos)

    def key(self, k):
        QTest.keyClick(self.ov, k)

    def click(self, name):
        sq = chess.parse_square(name)
        x, y = chess.square_file(sq), 7 - chess.square_rank(sq)
        if not (self.ov.board.turn ^ self.ov.flip):
            x, y = 7 - x, 7 - y
        at = [round((15 + 45 * v + 22) * trainer.SIZE / 390) for v in (x, y)]
        QTest.mouseClick(self.ov, Qt.MouseButton.LeftButton, pos=self.ov.svg.pos() + QPoint(*at))

    def make_due(self):
        for p in self.ov.todo.values():
            p["date"] = date.today().isoformat()

    def only(self):
        (p,) = trainer.load().values()
        return p

    def in_days(self, n):
        return (date.today() + timedelta(n)).isoformat()

    def test_1_3_7_then_done(self):
        self.show(MATE)
        self.key(Qt.Key.Key_A)
        self.assertEqual(self.only()["date"], self.in_days(1))
        self.assertEqual(trainer.due(self.ov.todo), [])
        for days in (3, 7, None):
            self.make_due()
            self.key(Qt.Key.Key_E)
            self.click("h5"); self.click("f7")
            self.assertEqual(self.only()["date"], days and self.in_days(days))
        self.assertIn("acquise", self.ov.info.text())

    def test_wrong_goes_back_to_one_day(self):
        self.show(MATE)
        self.key(Qt.Key.Key_A)
        self.make_due()
        self.ov.todo[self.ov.board.epd()]["etape"] = 2
        self.key(Qt.Key.Key_E)
        self.click("h5"); self.click("h8")          # coup impossible : rien ne compte
        self.assertIsNone(self.ov.answer)
        self.click("g1"); self.click("f3")
        self.assertEqual((self.only()["etape"], self.only()["date"]), (0, self.in_days(1)))
        self.assertIn("Raté", self.ov.info.text())

    def test_answer_hidden_until_played(self):
        self.show(MATE)
        self.key(Qt.Key.Key_A)
        self.make_due()
        self.ov.w.board = self.ov.board.copy()
        self.ov.w.start()                           # analyse encore en route
        self.key(Qt.Key.Key_E)
        QTest.qWait(500)
        self.assertIsNone(self.ov.infos)
        self.assertNotIn("Qxf7", self.ov.info.text())

    def test_black_board_and_flip(self):
        self.show(BLACK)
        self.key(Qt.Key.Key_A)
        for flip in (False, True):
            self.ov.flip = flip
            self.make_due()
            self.key(Qt.Key.Key_E)
            self.click("d8"); self.click("h4")
            self.assertIn("Bien vu", self.ov.info.text())

    def test_promotion(self):
        self.show(PROMO)
        self.key(Qt.Key.Key_A)
        self.make_due()
        self.key(Qt.Key.Key_E)
        self.click("a7"); self.click("a8")
        self.assertIn("Bien vu", self.ov.info.text())

    def test_equal_moves(self):
        self.show(chess.STARTING_FEN)
        self.assertEqual(len(trainer.good_moves(self.ov.board, self.ov.infos)), 2)

    def test_normal_use_unchanged(self):
        self.show(MATE)
        self.assertIn("1. Qxf7#", self.ov.info.text())
        self.assertFalse(trainer.SAVE.exists())
        self.key(Qt.Key.Key_E)
        self.assertIsNone(self.ov.quiz)
        self.assertIn("Rien à revoir", self.ov.left.text())


if __name__ == "__main__":
    unittest.main()
