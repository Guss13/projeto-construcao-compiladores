import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

import ev


def analisa(texto):
    return ev.parsear(ev.tokenizar(texto))


def exemplos_enunciado():
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CC-Atividade08_x86_linux.md")
    with open(caminho, encoding="utf-8") as arquivo:
        exemplos = re.findall(r"```text\s*\n(.*?)```", arquivo.read(), re.DOTALL)
    # Exclui a gramatica e os esquemas que nao sao programas completos.
    return [texto for texto in exemplos if re.search(r"^\s*return\b", texto, re.MULTILINE)]


class TestesParser(unittest.TestCase):
    def test_tokens_cmd(self):
        tokens = ev.tokenizar("a==10 a=10 { } < > if else while return")
        self.assertEqual(
            [tipo for tipo, _, _ in tokens],
            ["IDENT", "==", "NUMERO", "IDENT", "=", "NUMERO", "{", "}",
             "<", ">", "if", "else", "while", "return"],
        )
        self.assertEqual(tokens[:3], [("IDENT", "a", 0), ("==", "==", 1), ("NUMERO", "10", 3)])
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            ev.imprime_tokens(tokens)
        self.assertIn('<Igualdade, "==", 1>', saida.getvalue())

    def test_palavras_reservadas(self):
        texto = "while1 ifx else2 returnValue IF While"
        self.assertTrue(all(tipo == "IDENT" for tipo, _, _ in ev.tokenizar(texto)))

    def test_erros_lexicos(self):
        for texto, posicao in [("a 12abc", 2), ("a @", 2)]:
            with self.subTest(texto=texto):
                with self.assertRaises(ev.ErroLexico) as erro:
                    ev.tokenizar(texto)
                self.assertEqual(erro.exception.posicao, posicao)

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
        self.assertEqual(ev.imprime_arvore(analisa(texto)), esperada)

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
                with self.assertRaises(ev.ErroSintatico):
                    analisa(texto)

    def test_posicao_erro_sintatico(self):
        for texto, posicao in [("{ return 1 }", 11), ("{ return 1;", 11)]:
            with self.subTest(texto=texto):
                with self.assertRaises(ev.ErroSintatico) as erro:
                    analisa(texto)
                self.assertEqual(erro.exception.posicao, posicao)


class TestesSemantica(unittest.TestCase):
    def test_programas_validos(self):
        casos = [
            "{ return 42; }",
            "x=1; x=x+1; { x=x+2; return x; }",
            "x=0; y=x+1; { while x<3 { if x==1 { y=y+x; } else {} x=x+1; } return y; }",
        ]
        for texto in casos:
            with self.subTest(texto=texto):
                ev.verifica_programa(analisa(texto))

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
                with self.assertRaises(ev.ErroSemantico) as erro:
                    ev.verifica_programa(analisa(texto))
                self.assertEqual(erro.exception.posicao, texto.index("desconhecida"))
                self.assertIn("variavel 'desconhecida' nao declarada", erro.exception.mensagem)
                self.assertFalse(ev.tabela_simbolos.declarada("desconhecida"))

    def test_inicializador_exige_declaracao_anterior(self):
        for texto in ["x=x+1; { return x; }", "x=y; y=1; { return x; }"]:
            with self.subTest(texto=texto):
                with self.assertRaises(ev.ErroSemantico):
                    ev.verifica_programa(analisa(texto))

    def test_tabela_limpa_entre_programas(self):
        ev.verifica_programa(analisa("x=1; { x=2; return x; }"))
        with self.assertRaises(ev.ErroSemantico):
            ev.verifica_programa(analisa("{ x=3; return 0; }"))

    def test_verificacao_nao_executa_programa(self):
        # A analise deve terminar mesmo com loop infinito e divisao por zero.
        ev.verifica_programa(analisa("x=0; { while 1 { x=1/0; } return x; }"))


class TestesInterpretador(unittest.TestCase):
    def interpreta(self, texto):
        programa = analisa(texto)
        ev.verifica_programa(programa)
        return ev.avaliar_programa(programa)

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
                with self.assertRaises(ev.ErroExecucao) as erro:
                    self.interpreta(texto)
                self.assertEqual(erro.exception.mensagem, "divisao por zero")

    def test_inteiros_python_e_ambientes_independentes(self):
        self.assertEqual(self.interpreta("{ return 9223372036854775807+1; }"), 9223372036854775808)
        texto = "x=1; { x=x+1; return x; }"
        self.assertEqual(self.interpreta(texto), 2)
        self.assertEqual(self.interpreta(texto), 2)

    def test_interface_interpretar(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "soma.cmd")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("n=1; soma=0; { while n<10 { soma=soma+n; n=n+1; } return soma; }")
            resultado = subprocess.run(
                [sys.executable, ev.__file__, caminho, "--interpretar"],
                capture_output=True, text=True, timeout=10,
            )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertIn("Tokens:", resultado.stdout)
        self.assertIn("Arvore:", resultado.stdout)
        self.assertIn("(while (< n 10)", resultado.stdout)
        self.assertTrue(resultado.stdout.endswith("Valor: 45\n"))


if __name__ == "__main__":
    unittest.main()
