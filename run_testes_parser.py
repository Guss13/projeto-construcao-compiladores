import unittest

import analise_sintatica
from apoio_testes import analisa, exemplos_enunciado


class TestesParser(unittest.TestCase):
    def test_programa_minimo(self):
        texto = "{ return 42; }"
        self.assertEqual(analisa(texto), ("programa", [], [], ("const", 42), texto))

    def test_declaracoes_e_atribuicao(self):
        texto = "x = 1; x = x + 1; { x = 3; return x; }"
        _, declaracoes, comandos, resultado, _ = analisa(texto)
        self.assertEqual([decl[1] for decl in declaracoes], ["x", "x"])
        self.assertEqual(comandos, [("atrib", "x", ("const", 3), texto.index("x = 3"), "x = 3;")])
        self.assertEqual(resultado, ("var", "x", texto.rindex("x")))

    def test_blocos_vazios(self):
        programa = analisa("{ if 1 { } else { } while 0 { } return 0; }")
        self.assertEqual(programa[2], [("if", ("const", 1), [], []), ("while", ("const", 0), [])])

    def test_comandos_aninhados(self):
        texto = "x=0; { while x<3 { if x==1 { x=x+2; } else { x=x+1; } } return x; }"
        comandos = analisa(texto)[2]
        self.assertEqual(comandos[0][0], "while")
        condicional = comandos[0][2][0]
        self.assertEqual(condicional[0], "if")
        self.assertEqual(condicional[2][0][0], "atrib")
        self.assertEqual(condicional[3][0][0], "atrib")

    def test_precedencia(self):
        resultado = analisa("{ return 1 + 2 * 3 < 8 - 1 == 0; }")[3]
        self.assertEqual(resultado, (
            "opbin", "==",
            ("opbin", "<",
             ("opbin", "+", ("const", 1), ("opbin", "*", ("const", 2), ("const", 3))),
             ("opbin", "-", ("const", 8), ("const", 1))),
            ("const", 0),
        ))

    def test_parenteses_e_associatividade(self):
        resultado = analisa("{ return (1 < 2) + 10 - 3 - 2; }")[3]
        self.assertEqual(resultado, (
            "opbin", "-",
            ("opbin", "-",
             ("opbin", "+", ("opbin", "<", ("const", 1), ("const", 2)), ("const", 10)),
             ("const", 3)),
            ("const", 2),
        ))

    def test_exemplos_enunciado(self):
        programas = exemplos_enunciado()
        self.assertEqual(len(programas), 5)
        for texto in programas:
            with self.subTest(texto=texto):
                self.assertEqual(analisa(texto)[0], "programa")

    def test_erros_sintaticos(self):
        casos = [
            "", "= 42", "return 42;", "{}", "{ return; }",
            "{ return 42 }", "{ return 42;", "{ return 42; } 1",
            "{ if 1 {} return 0; }", "{ if 1 return 0; else {} return 0; }",
            "{ if 1 {} else return 0; }", "{ while 1 return 0; }",
            "{ if 1 { return 0; } else {} return 1; }",
            "{ while 1 { return 0; } return 1; }",
            "x=0; { x=1 return x; }", "x=; { return 0; }",
            "{ return 1 < > 2; }", "{ return 1 ==; }",
            "{ return 1 2; }", "{ return 0; x=1; }",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                with self.assertRaises(analise_sintatica.ErroSintatico):
                    analisa(texto)

    def test_posicao_erro_sintatico(self):
        for texto, posicao in [("{ return 1 }", 11), ("{ return 1;", 11)]:
            with self.subTest(texto=texto):
                with self.assertRaises(analise_sintatica.ErroSintatico) as erro:
                    analisa(texto)
                self.assertEqual(erro.exception.posicao, posicao)


if __name__ == "__main__":
    unittest.main()
