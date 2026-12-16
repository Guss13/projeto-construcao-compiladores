import unittest

import analise_semantica
import interpretador
from apoio_testes import analisa, exemplos_enunciado


class TestesInterpretador(unittest.TestCase):
    def interpreta(self, texto):
        programa = analisa(texto)
        analise_semantica.verifica_programa(programa)
        return interpretador.avaliar_programa(programa)

    def test_exemplos_enunciado(self):
        programas = exemplos_enunciado()
        esperados = [42, 8, 45, 2, 6]
        self.assertEqual(len(programas), len(esperados))
        for texto, esperado in zip(programas, esperados):
            with self.subTest(esperado=esperado):
                self.assertEqual(self.interpreta(texto), esperado)

    def test_atribuicoes_em_ordem(self):
        texto = "x=1; x=x+1; y=x; { x=x+3; y=x+y; return y; }"
        self.assertEqual(self.interpreta(texto), 7)

    def test_comparacoes_retornam_inteiros(self):
        casos = [("1<2", 1), ("2<1", 0), ("2>1", 1), ("1>2", 0),
                 ("2==2", 1), ("2==3", 0), ("(0-2)<1", 1), ("1+2*3==7", 1)]
        for exp, esperado in casos:
            with self.subTest(exp=exp):
                valor = self.interpreta("{ return " + exp + "; }")
                self.assertIs(type(valor), int)
                self.assertEqual(valor, esperado)

    def test_condicoes_inteiras_e_ramos_nao_executados(self):
        casos = [
            ("x=0; { if 2 { x=7; } else { x=1/0; } return x; }", 7),
            ("x=0; { if 0-1 { x=8; } else { x=1/0; } return x; }", 8),
            ("x=0; { if 0 { x=1/0; } else { x=9; } return x; }", 9),
            ("x=3; { while 0 { x=1/0; } return x; }", 3),
            ("x=0-3; { while x { x=x+1; } return x; }", 0),
            ("{ if 1 {} else {} while 0 {} return 42; }", 42),
        ]
        for texto, esperado in casos:
            with self.subTest(texto=texto):
                self.assertEqual(self.interpreta(texto), esperado)

    def test_comandos_aninhados(self):
        texto = """i=0; j=0; soma=0;
        {
            while i<3 {
                j=0;
                while j<2 {
                    if i==1 { soma=soma+10; } else { soma=soma+1; }
                    j=j+1;
                }
                i=i+1;
            }
            return soma;
        }"""
        self.assertEqual(self.interpreta(texto), 24)

    def test_divisao_trunca_em_direcao_a_zero(self):
        for exp, esperado in [("7/3", 2), ("(0-7)/3", -2),
                              ("7/(0-3)", -2), ("(0-7)/(0-3)", 2)]:
            with self.subTest(exp=exp):
                self.assertEqual(self.interpreta("{ return " + exp + "; }"), esperado)

    def test_divisao_por_zero(self):
        casos = ["x=1/0; { return x; }", "{ return 1/0; }",
                 "x=0; { if 1 { x=1/0; } else {} return x; }",
                 "x=1; { while x { x=1/0; } return x; }"]
        for texto in casos:
            with self.subTest(texto=texto):
                with self.assertRaises(interpretador.ErroExecucao) as erro:
                    self.interpreta(texto)
                self.assertEqual(erro.exception.mensagem, "divisao por zero")

    def test_inteiros_python_e_ambientes_independentes(self):
        self.assertEqual(self.interpreta("{ return 9223372036854775807+1; }"), 9223372036854775808)
        texto = "x=1; { x=x+1; return x; }"
        self.assertEqual(self.interpreta(texto), 2)
        self.assertEqual(self.interpreta(texto), 2)


if __name__ == "__main__":
    unittest.main()
