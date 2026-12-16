import os
import subprocess
import sys
import tempfile
import unittest

import main
from apoio_testes import DIR, compila


class TestesInterface(unittest.TestCase):
    def roda(self, *args):
        return subprocess.run(
            [sys.executable, main.__file__] + list(args),
            capture_output=True, text=True, timeout=10,
        )

    def test_uso(self):
        for args in [(), ("entrada.cmd", "saida.s", "extra")]:
            with self.subTest(args=args):
                resultado = self.roda(*args)
                self.assertEqual(resultado.returncode, 1)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("<arquivo.fun>", resultado.stderr)

    def test_destinos_de_saida(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "programa com espacos.cmd")
            padrao = os.path.splitext(caminho)[0] + ".s"
            explicito = os.path.join(pasta, "saida escolhida.s")
            texto = "{ return 42; }"
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write(texto)
            for args, destino in [((caminho,), padrao), ((caminho, explicito), explicito)]:
                with self.subTest(destino=destino):
                    resultado = self.roda(*args)
                    self.assertEqual(resultado.returncode, 0, resultado.stderr)
                    self.assertEqual(resultado.stdout, "")
                    self.assertEqual(resultado.stderr, "")
                    with open(destino, encoding="utf-8") as arquivo:
                        self.assertEqual(arquivo.read(), compila(texto))
            resultado = self.roda(caminho, "-")
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(resultado.stdout, compila(texto))
            self.assertEqual(resultado.stderr, "")
            with open(caminho, encoding="utf-8") as arquivo:
                self.assertEqual(arquivo.read(), texto)

    def test_soma_cmd(self):
        caminho = os.path.join(DIR, "testes", "cmd", "soma.cmd")
        resultado = self.roda(caminho, "-")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        with open(caminho, encoding="utf-8") as arquivo:
            self.assertEqual(resultado.stdout, compila(arquivo.read()))
        resultado = self.roda(caminho, "--interpretar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertIn("Tokens:", resultado.stdout)
        self.assertIn("Arvore:", resultado.stdout)
        self.assertTrue(resultado.stdout.endswith("Valor: 45\n"))

    def test_protecao_da_entrada(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "programa.cmd")
            texto = "{ return 42; }"
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write(texto)
            for destino in [caminho, os.path.join(pasta, ".", "programa.cmd")]:
                with self.subTest(destino=destino):
                    resultado = self.roda(caminho, destino)
                    self.assertEqual(resultado.returncode, 1)
                    self.assertEqual(resultado.stdout, "")
                    self.assertIn("arquivo de saida deve ser diferente", resultado.stderr)
                    with open(caminho, encoding="utf-8") as arquivo:
                        self.assertEqual(arquivo.read(), texto)

    def test_erros_do_compilador(self):
        casos = [("{ return @; }", "Erro lexico"),
                 ("{ return 1 }", "Erro sintatico"),
                 ("{ return x; }", "Erro semantico"),
                 ("{ return 9223372036854775808; }", "Erro na geracao de codigo")]
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "erro.cmd")
            saida = os.path.join(pasta, "erro.s")
            for texto, mensagem in casos:
                with self.subTest(mensagem=mensagem):
                    with open(caminho, "w", encoding="utf-8") as arquivo:
                        arquivo.write(texto)
                    resultado = self.roda(caminho, saida)
                    self.assertEqual(resultado.returncode, 1)
                    self.assertEqual(resultado.stdout, "")
                    self.assertIn(mensagem, resultado.stderr)
                    self.assertFalse(os.path.exists(saida))

    def test_protecao_da_entrada_com_hard_link(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "entrada.cmd")
            destino = os.path.join(pasta, "alias.s")
            texto = "{ return 42; }"
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write(texto)
            try:
                os.link(caminho, destino)
            except OSError as erro:
                self.skipTest("sistema de arquivos sem suporte a hard links: %s" % erro)
            resultado = self.roda(caminho, destino)
            self.assertEqual(resultado.returncode, 1)
            self.assertIn("arquivo de saida deve ser diferente", resultado.stderr)
            with open(caminho, encoding="utf-8") as arquivo:
                self.assertEqual(arquivo.read(), texto)

    def test_erro_execucao_interpretador(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "erro.cmd")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("{ return 1/0; }")
            resultado = self.roda(caminho, "--interpretar")
        self.assertEqual(resultado.returncode, 1)
        self.assertIn("Erro em tempo de execucao: divisao por zero", resultado.stderr)
        self.assertNotIn("Valor:", resultado.stdout)

    def test_erros_entrada_saida(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "entrada.cmd")
            resultado = self.roda(caminho, "-")
            self.assertEqual(resultado.returncode, 1)
            self.assertEqual(resultado.stdout, "")
            self.assertIn("nao foi possivel abrir", resultado.stderr)
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("{ return 42; }")
            resultado = self.roda(caminho, pasta)
            self.assertEqual(resultado.returncode, 1)
            self.assertEqual(resultado.stdout, "")
            self.assertIn("nao foi possivel salvar", resultado.stderr)

    def test_interface_interpretar(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "soma.cmd")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("n=1; soma=0; { while n<10 { soma=soma+n; n=n+1; } return soma; }")
            resultado = self.roda(caminho, "--interpretar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertIn("Tokens:", resultado.stdout)
        self.assertIn("Arvore:", resultado.stdout)
        self.assertIn("(while (< n 10)", resultado.stdout)
        self.assertTrue(resultado.stdout.endswith("Valor: 45\n"))

    def test_print_interpretado(self):
        caminho = os.path.join(DIR, "testes", "fun", "impressao.fun")
        resultado = self.roda(caminho, "--interpretar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertTrue(resultado.stdout.endswith("\n-7\n29\n20\n\nValor: 42\n"))

    def test_compilacao_infinito_pela_interface(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "infinito.cmd")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("{ while 1 {} return 0; }")
            resultado = self.roda(caminho, "-")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertIn("jmp .Lcmd_inicio", resultado.stdout)

    def test_constante_invalida_nao_emite_saida(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "grande.cmd")
            saida = os.path.join(pasta, "grande.s")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write("{ return 9223372036854775808; }")
            for destino in [saida, "-"]:
                with self.subTest(destino=destino):
                    resultado = self.roda(caminho, destino)
                    self.assertEqual(resultado.returncode, 1)
                    self.assertEqual(resultado.stdout, "")
                    self.assertIn("Erro na geracao de codigo", resultado.stderr)
                    self.assertFalse(os.path.exists(saida))


if __name__ == "__main__":
    unittest.main()
