"""O medidor de contraste reprova de verdade (python -m unittest viewer/test_contraste.py)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contraste as c  # noqa: E402


class Contraste(unittest.TestCase):
    def test_a_formula_bate_com_a_medicao_de_13_12(self):
        t = c.tokens()
        for f, b, esperado in [("white", "obsidian", 18.37), ("slate", "graphite", 3.64), ("steel", "graphite", 1.33)]:
            self.assertAlmostEqual(c.razao(t[f], t[b]), esperado, places=2)

    def test_a_tela_de_hoje_passa(self):
        self.assertEqual(c.main(), 0)

    def test_MUTACAO_texto_secundario_em_slate_reprova(self):
        # o par mais usado do sistema, se a tela o usasse como TEXTO
        with mock.patch.object(c, "PARES", c.PARES + [("slate", "graphite", "texto", "mutacao")]):
            self.assertEqual(c.main(), 1)

    def test_MUTACAO_o_minimo_nao_se_move(self):
        self.assertEqual(c.MINIMO, {"texto": 4.5, "componente": 3.0})


if __name__ == "__main__":
    unittest.main()
