import unittest

import analise_semantica
from apoio_testes import analisa


class TestesSemantica(unittest.TestCase):
    def test_programas_validos(self):
        casos = [
            "{ return 42; }",
            "x=1; x=x+1; { x=x+2; return x; }",
            "x=0; y=x+1; { while x<3 { if x==1 { y=y+x; } else {} x=x+1; } return y; }",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                analise_semantica.verifica_programa(analisa(texto))

    def test_variavel_nao_declarada(self):
        casos = [
            "{ desconhecida=1; return 0; }",
            "x=0; { x=desconhecida+1; return x; }",
            "x=0; { if desconhecida<1 {} else {} return x; }",
            "x=0; { while desconhecida>0 {} return x; }",
            "{ return desconhecida; }",
            "x=desconhecida; { return x; }",
            "x=0; { if 0 { x=desconhecida; } else {} return x; }",
            "x=0; { if 1 {} else { x=desconhecida; } return x; }",
            "x=0; { while 0 { x=desconhecida; } return x; }",
            "x=0; { while 0 { if 0 {} else { desconhecida=1; } } return x; }",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                with self.assertRaises(analise_semantica.ErroSemantico) as erro:
                    analise_semantica.verifica_programa(analisa(texto))
                self.assertEqual(erro.exception.posicao, texto.index("desconhecida"))
                self.assertIn("variavel 'desconhecida' nao declarada", erro.exception.mensagem)

    def test_inicializador_exige_declaracao_anterior(self):
        for texto in ["x=x+1; { return x; }", "x=y; y=1; { return x; }"]:
            with self.subTest(texto=texto):
                with self.assertRaises(analise_semantica.ErroSemantico):
                    analise_semantica.verifica_programa(analisa(texto))

    def test_tabela_limpa_entre_programas(self):
        analise_semantica.verifica_programa(analisa("x=1; { x=2; return x; }"))
        with self.assertRaises(analise_semantica.ErroSemantico):
            analise_semantica.verifica_programa(analisa("{ x=3; return 0; }"))

    def test_verificacao_nao_executa_programa(self):
        # A analise deve terminar mesmo com loop infinito e divisao por zero.
        analise_semantica.verifica_programa(analisa("x=0; { while 1 { x=1/0; } return x; }"))


if __name__ == "__main__":
    unittest.main()
