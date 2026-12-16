import contextlib
import io
import unittest

import analise_lexica
import impressao
from apoio_testes import analisa


class TestesImpressao(unittest.TestCase):
    def test_impressao_tokens(self):
        tokens = analise_lexica.tokenizar("a==10")
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            impressao.imprime_tokens(tokens)
        self.assertIn('<Igualdade, "==", 1>', saida.getvalue())

    def test_impressao_blocos_aninhados(self):
        texto = "x=0; { while x<1 { if x==0 { x=1; } else {} } return x; }"
        esperada = "\n".join([
            "(programa",
            "  (decl x 0)",
            "  (while (< x 1)",
            "    (if (== x 0)",
            "      (entao",
            "        (atrib x 1)",
            "      )",
            "      (senao",
            "      )",
            "    )",
            "  )",
            "  (resultado x))",
        ])
        self.assertEqual(impressao.imprime_arvore(analisa(texto)), esperada)


if __name__ == "__main__":
    unittest.main()
