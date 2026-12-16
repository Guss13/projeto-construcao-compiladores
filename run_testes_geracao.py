import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import geracao_codigo
import interpretador
from apoio_testes import DIR, analisa, compila, exemplos_enunciado


ASSEMBLY = (sys.platform == "linux" and platform.machine() == "x86_64"
            and shutil.which("as") and shutil.which("ld"))


def executa_assembly(texto):
    with tempfile.TemporaryDirectory() as pasta:
        fonte = os.path.join(pasta, "programa.s")
        objeto = os.path.join(pasta, "programa.o")
        executavel = os.path.join(pasta, "programa")
        with open(fonte, "w", encoding="utf-8") as arquivo:
            arquivo.write(compila(texto))
        for comando in (["as", "--64", "-I", DIR, "-o", objeto, fonte],
                        ["ld", "-o", executavel, objeto]):
            resultado = subprocess.run(comando, capture_output=True, text=True, timeout=10)
            if resultado.returncode != 0:
                raise AssertionError(resultado.stdout + resultado.stderr)
        return subprocess.run([executavel], capture_output=True, text=True, timeout=10)


def numero_cmd(valor):
    return str(valor) if valor >= 0 else "(0-%d)" % -valor


class TestesGeracao(unittest.TestCase):
    @unittest.skipUnless(ASSEMBLY, "requer Linux x86-64 com as e ld")
    def test_print_compilado(self):
        caminho = os.path.join(DIR, "testes", "fun", "impressao.fun")
        with open(caminho, encoding="utf-8") as arquivo:
            resultado = executa_assembly(arquivo.read())
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stderr, "")
        self.assertEqual(resultado.stdout, "-7\n29\n20\n42\n")

    def test_compilacao_nao_executa_programa(self):
        texto = "{ while 1 {} return 1/0; }"
        with mock.patch.object(interpretador, "avaliar_programa", side_effect=AssertionError("executou o programa")):
            codigo = compila(texto)
        self.assertIn(".Lcmd_inicio", codigo)
        self.assertIn("idiv %rbx", codigo)

    def test_constantes_grandes_em_toda_arvore(self):
        grande = "9223372036854775808"
        casos = [
            "{ return %s; }",
            "x=%s; { return x; }",
            "x=0; { x=%s; return x; }",
            "{ if %s {} else {} return 0; }",
            "{ while %s {} return 0; }",
            "x=0; { if 0 { x=%s; } else {} return x; }",
            "x=0; { if 1 {} else { x=1+%s; } return x; }",
            "x=0; { while 0 { x=%s; } return x; }",
        ]
        for formato in casos:
            with self.subTest(formato=formato):
                with self.assertRaises(geracao_codigo.ErroGeracao):
                    compila(formato % grande)

    def test_rotulos_unicos_e_reinicio_por_programa(self):
        texto = "x=0; { while x<2 { if x==0 { while 0 {} } else {} x=x+1; } if x>0 {} else {} return x; }"
        codigo = compila(texto)
        rotulos = re.findall(r"^(\.Lcmd_\w+):$", codigo, re.MULTILINE)
        destinos = re.findall(r"^  j(?:z|mp) (\.Lcmd_\w+)$", codigo, re.MULTILINE)
        self.assertEqual(len(rotulos), 8)
        self.assertEqual(len(rotulos), len(set(rotulos)))
        self.assertTrue(set(destinos).issubset(rotulos))
        self.assertEqual(codigo, compila(texto))

    def test_uma_reserva_por_variavel(self):
        codigo = compila("x=1; x=x+1; { x=3; return x; }")
        self.assertEqual(codigo.count(".lcomm x, 8"), 1)

    @unittest.skipUnless(ASSEMBLY, "requer Linux x86-64 com as e ld")
    def test_execucao_assembly(self):
        exemplos = exemplos_enunciado()
        self.assertEqual(len(exemplos), 5)
        casos = [(texto, valor, None) for texto, valor in zip(exemplos, [42, 8, 45, 2, 6])]
        minimo = "(0-9223372036854775807-1)"
        casos.extend([
            ("{ return 9223372036854775807; }", geracao_codigo.MAXIMO, None),
            ("{ return %s; }" % minimo, geracao_codigo.MINIMO, None),
            ("{ return 9223372036854775807+1; }", None, "overflow"),
            ("{ return %s-1; }" % minimo, None, "overflow"),
            ("{ return 9223372036854775807*2; }", None, "overflow"),
            ("{ return %s/(0-1); }" % minimo, None, "overflow"),
            ("{ return %s/1; }" % minimo, geracao_codigo.MINIMO, None),
            ("{ return (0-7)/3; }", -2, None),
            ("{ return 7/(0-3); }", -2, None),
            ("{ return (0-7)/(0-3); }", 2, None),
            ("{ return 1/0; }", None, "divisao por zero"),
            ("{ return %s/0; }" % minimo, None, "divisao por zero"),
            ("x=0; { if 0 { x=9223372036854775807+1; } else { x=4; } return x; }", 4, None),
            ("x=0; { if 1 { x=5; } else { x=1/0; } return x; }", 5, None),
            ("x=3; { while 0 { x=1/0; } return x; }", 3, None),
            ("x=0-3; { while x { x=x+1; } return x; }", 0, None),
            ("{ if 1 {} else {} return 42; }", 42, None),
            ("{ return %s < 9223372036854775807; }" % minimo, 1, None),
            ("{ return 9223372036854775807 > %s; }" % minimo, 1, None),
            ("{ return (0-2) == (0-2); }", 1, None),
            ("{ return 2 < 1; }", 0, None),
            ("{ return 1 > 2; }", 0, None),
            ("{ return 1 == 2; }", 0, None),
            ("{ return (8/2)+(9/3); }", 7, None),
            ("buffer=40; sair=2; { buffer=buffer+sair; return buffer; }", 42, None),
        ])
        for texto, valor, erro in casos:
            with self.subTest(texto=texto):
                resultado = executa_assembly(texto)
                if erro:
                    self.assertEqual(resultado.returncode, 1)
                    self.assertEqual(resultado.stdout, "")
                    self.assertIn("Erro em tempo de execucao: " + erro, resultado.stderr)
                else:
                    self.assertEqual(resultado.returncode, 0, resultado.stderr)
                    self.assertEqual(resultado.stdout, "%d\n" % valor)
                    self.assertEqual(resultado.stderr, "")

    @unittest.skipUnless(ASSEMBLY, "requer Linux x86-64 com as e ld")
    def test_expressoes_geradas(self):
        sorteio = random.Random(20261121)

        def expressao(nivel):
            if nivel == 0 or sorteio.randrange(4) == 0:
                valor = sorteio.randint(-50, 50)
                return numero_cmd(valor), valor
            esq, a = expressao(nivel - 1)
            dir_, b = expressao(nivel - 1)
            op = sorteio.choice(["+", "-", "*", "/", "<", ">", "=="])
            if op == "/" and b == 0:
                dir_, b = "1", 1
            if op == "+":
                valor = a + b
            elif op == "-":
                valor = a - b
            elif op == "*":
                valor = a * b
            elif op == "/":
                valor = (abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1)
            elif op == "<":
                valor = int(a < b)
            elif op == ">":
                valor = int(a > b)
            else:
                valor = int(a == b)
            if not geracao_codigo.MINIMO <= valor <= geracao_codigo.MAXIMO:
                return "0", 0
            return "(%s %s %s)" % (esq, op, dir_), valor

        for _ in range(150):
            exp, esperado = expressao(5)
            texto = "{ return %s; }" % exp
            with self.subTest(texto=texto):
                self.assertEqual(interpretador.avaliar_programa(analisa(texto)), esperado)
                resultado = executa_assembly(texto)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(resultado.stderr, "")
                self.assertEqual(resultado.stdout, "%d\n" % esperado)

    @unittest.skipUnless(ASSEMBLY, "requer Linux x86-64 com as e ld")
    def test_programas_gerados(self):
        sorteio = random.Random(8)
        for _ in range(30):
            limite = sorteio.randint(0, 8)
            interno = sorteio.randint(0, 4)
            corte = sorteio.randint(-1, 9)
            a, b = sorteio.randint(-5, 5), sorteio.randint(-5, 5)
            esperado = 0
            for i in range(limite):
                for j in range(interno):
                    if i < corte:
                        esperado += a * i + j
                    else:
                        esperado -= b + j
            texto = """i=0; j=0; soma=0;
            {
                while i<%d {
                    j=0;
                    while j<%d {
                        if i<%s { soma=soma+%s*i+j; }
                        else { soma=soma-(%s+j); }
                        j=j+1;
                    }
                    i=i+1;
                }
                return soma;
            }""" % (limite, interno, numero_cmd(corte), numero_cmd(a), numero_cmd(b))
            with self.subTest(texto=texto):
                self.assertEqual(interpretador.avaliar_programa(analisa(texto)), esperado)
                resultado = executa_assembly(texto)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(resultado.stderr, "")
                self.assertEqual(resultado.stdout, "%d\n" % esperado)


if __name__ == "__main__":
    unittest.main()
