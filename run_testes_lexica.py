import unittest

import analise_lexica


class TestesLexica(unittest.TestCase):
    def test_tokens_cmd(self):
        tokens = analise_lexica.tokenizar("a==10 a=10 { } < > if else while return")
        self.assertEqual(
            [tipo for tipo, _, _ in tokens],
            ["IDENT", "==", "NUMERO", "IDENT", "=", "NUMERO", "{", "}",
             "<", ">", "if", "else", "while", "return"],
        )
        self.assertEqual(tokens[:3], [("IDENT", "a", 0), ("==", "==", 1), ("NUMERO", "10", 3)])

    def test_palavras_reservadas(self):
        texto = "while1 ifx else2 returnValue IF While"
        self.assertTrue(all(tipo == "IDENT" for tipo, _, _ in analise_lexica.tokenizar(texto)))

    def test_erros_lexicos(self):
        for texto, posicao in [("a 12abc", 2), ("a @", 2)]:
            with self.subTest(texto=texto):
                with self.assertRaises(analise_lexica.ErroLexico) as erro:
                    analise_lexica.tokenizar(texto)
                self.assertEqual(erro.exception.posicao, posicao)


if __name__ == "__main__":
    unittest.main()
