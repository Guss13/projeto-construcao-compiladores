import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(DIR, "main.py")
TESTES = os.path.join(DIR, "testes", "cmd")

# (arquivo, valor_esperado, erro_esperado)
# erro_esperado: None, "lexico", "sintatico", "semantico", "execucao", "overflow" ou "geracao"
CASOS = [
    ("t1_perimetro.cmd", 140, None),
    ("t2_exemplo_pdf.cmd", 60467, None),
    ("t3_exemplo_codigo.cmd", 18172, None),
    ("t4_exemplo_tabela.cmd", 33577, None),
    ("t5_sem_declaracoes.cmd", 14, None),
    ("t6_precedencia.cmd", 1420, None),
    ("t7_associatividade.cmd", 80, None),
    ("t8_nomes_longos.cmd", 225, None),
    ("t9_redeclaracao.cmd", 11, None),
    ("t10_negativo.cmd", -10, None),
    ("t11_maiusculas.cmd", 34, None),
    ("t12_sem_espacos.cmd", 12, None),
    ("t13_nomes_runtime.cmd", 92, None),
    ("erro_semantico_pdf.cmd", None, "semantico"),
    ("erro_semantico_final.cmd", None, "semantico"),
    ("erro_semantico_autorreferencia.cmd", None, "semantico"),
    ("erro_semantico_maiuscula.cmd", None, "semantico"),
    ("erro_semantico_sem_decl.cmd", None, "semantico"),
    ("erro_semantico_aninhado.cmd", None, "semantico"),
    ("erro_lexico_ident_digito.cmd", None, "lexico"),
    ("erro_lexico_caractere.cmd", None, "lexico"),
    ("erro_sintatico_sem_ponto_virgula.cmd", None, "sintatico"),
    ("erro_sintatico_sem_return.cmd", None, "sintatico"),
    ("erro_sintatico_sem_resultado.cmd", None, "sintatico"),
    ("erro_sintatico_decl_sem_exp.cmd", None, "sintatico"),
    ("erro_sintatico_extra.cmd", None, "sintatico"),
    ("erro_sintatico_sem_fecha.cmd", None, "sintatico"),
    ("erro_div_zero.cmd", None, "execucao"),
    # Interpretaveis em Python, mas fora dos limites de 64 bits do assembly.
    ("erro_overflow.cmd", 9223372036854775808, "overflow"),
    ("erro_constante_grande.cmd", 9223372036854775808, "geracao"),
    ("minimo.cmd", 42, None),
    ("delta.cmd", 8, None),
    ("soma.cmd", 45, None),
    ("resto.cmd", 2, None),
    ("mdc.cmd", 6, None),
    ("atribuicoes.cmd", 7, None),
    ("blocos_vazios.cmd", 42, None),
    ("comandos_aninhados.cmd", 24, None),
    ("comparacoes.cmd", 111, None),
    ("condicoes_inteiras.cmd", 113, None),
    ("nomes_reservados_prefixos.cmd", 21, None),
    ("ramos_nao_executados.cmd", 3, None),
    ("erro_sintatico_sem_else.cmd", None, "sintatico"),
    ("erro_sintatico_sem_chaves.cmd", None, "sintatico"),
    ("erro_sintatico_return_if.cmd", None, "sintatico"),
    ("erro_sintatico_return_while.cmd", None, "sintatico"),
    ("erro_sintatico_sem_ponto_virgula_return.cmd", None, "sintatico"),
    ("erro_sintatico_tokens_apos_corpo.cmd", None, "sintatico"),
    ("erro_sintatico_palavra_reservada.cmd", None, "sintatico"),
    ("erro_semantico_destino.cmd", None, "semantico"),
    ("erro_semantico_atribuicao.cmd", None, "semantico"),
    ("erro_semantico_condicao_if.cmd", None, "semantico"),
    ("erro_semantico_condicao_while.cmd", None, "semantico"),
    ("erro_semantico_bloco_nao_executado.cmd", None, "semantico"),
    ("erro_overflow_subtracao.cmd", -9223372036854775809, "overflow"),
    ("erro_overflow_multiplicacao.cmd", 18446744073709551614, "overflow"),
    ("erro_overflow_divisao.cmd", 9223372036854775808, "overflow"),
    ("erro_constante_bloco_nao_executado.cmd", 0, "geracao"),
]
CASOS_FUN = [
    ("fibonacci.fun", 89, None),
    ("escopos.fun", 46, None),
    ("chamadas.fun", 7354, None),
    ("erro_aridade.fun", None, "semantico"),
    ("erro_adiantamento.fun", None, "semantico"),
    ("erro_escopo.fun", None, "semantico"),
    ("erro_tipo_simbolo.fun", None, "semantico"),
    ("erro_lista.fun", None, "sintatico"),
    ("erro_literal_em_funcao.fun", 7, "geracao"),
    ("atribuicoes_compostas.fun", 84, None),
    ("comparacoes_inclusivas.fun", 4110, None),
    ("logicos.fun", 2011, None),
    ("for_aninhado.fun", 100, None),
    ("var_e_if.fun", 40, None),
    ("erro_passo_for.fun", None, "semantico"),
    ("erro_incremento_em_expressao.fun", None, "sintatico"),
    ("erro_declaracao_no_for.fun", None, "sintatico"),
    ("erro_logico_sem_curto_circuito.fun", None, "execucao"),
    ("resto_e_diferenca.fun", 42, None),
    ("erro_resto_zero.fun", None, "execucao"),
    ("erro_aridade_print.fun", None, "semantico"),
]

MENSAGEM = {
    "lexico": "Erro lexico",
    "sintatico": "Erro sintatico",
    "semantico": "Erro semantico",
    "execucao": "Erro em tempo de execucao",
    "overflow": "Erro em tempo de execucao",
    "geracao": "Erro na geracao de codigo",
}


def roda(args):
    return subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True, timeout=10)


def executa_teste(funcao, *args):
    try:
        return funcao(*args)
    except (subprocess.TimeoutExpired, OSError) as erro:
        print("falha ao executar teste: %s" % erro)
        return False


def testa_caso(caminho, valor_esperado, erro, executar):
    return (testa_interpretador(caminho, valor_esperado, erro)
            and testa_compilador(caminho, valor_esperado, erro, executar))


def testa_interpretador(caminho, valor_esperado, erro):
    resultado = roda([caminho, "--interpretar"])
    if erro in (None, "geracao", "overflow"):
        linha = next((l for l in resultado.stdout.splitlines() if l.startswith("Valor:")), None)
        ok = (resultado.returncode == 0 and not resultado.stderr
              and linha is not None and int(linha[6:]) == valor_esperado)
    else:
        ok = resultado.returncode == 1 and MENSAGEM[erro] in resultado.stderr
    if not ok:
        print(resultado.stdout + resultado.stderr)
    return ok


def testa_compilador(caminho, valor_esperado, erro, executar):
    deve_compilar = erro in (None, "execucao", "overflow")

    with tempfile.TemporaryDirectory() as pasta:
        saida = os.path.join(pasta, "programa.s")
        resultado = roda([caminho, saida])
        if ((resultado.returncode == 0) != deve_compilar or resultado.stdout
                or (deve_compilar and resultado.stderr)):
            print(resultado.stdout + resultado.stderr)
            return False

        if not deve_compilar:
            if os.path.exists(saida) or MENSAGEM[erro] not in resultado.stderr:
                print(resultado.stderr)
                return False
            resultado = roda([caminho, "-"])
            return resultado.returncode == 1 and not resultado.stdout and MENSAGEM[erro] in resultado.stderr

        with open(saida, "r", encoding="utf-8") as f:
            programa = f.read()
        resultado = roda([caminho, "-"])
        if resultado.returncode != 0 or resultado.stdout != programa or resultado.stderr:
            return False

        if not executar:
            return True

        objeto = os.path.join(pasta, "programa.o")
        executavel = os.path.join(pasta, "programa")
        for comando in (["as", "--64", "-I", DIR, "-o", objeto, saida],
                        ["ld", "-o", executavel, objeto]):
            resultado = subprocess.run(comando, capture_output=True, text=True, timeout=10)
            if resultado.returncode != 0:
                print(resultado.stdout + resultado.stderr)
                return False

        resultado = subprocess.run([executavel], capture_output=True, text=True, timeout=10)
        if erro in ("execucao", "overflow"):
            mensagem = "overflow" if erro == "overflow" else "divisao por zero"
            return (resultado.returncode == 1 and not resultado.stdout
                    and mensagem in resultado.stderr)
        ok = (resultado.returncode == 0 and resultado.stdout == "%d\n" % valor_esperado
              and not resultado.stderr)
        if not ok:
            print(resultado.stdout + resultado.stderr)
        return ok


def testa_modelo_assembly():
    """Confere o assembly do exemplo do enunciado: secao BSS, .lcomm e MOVs das variaveis."""
    resultado = roda([os.path.join(TESTES, "t3_exemplo_codigo.cmd"), "-"])
    linhas = [l.strip() for l in resultado.stdout.splitlines()]
    esperadas = [".section .bss", ".lcomm x, 8", ".lcomm y, 8", ".section .text",
                 ".globl _start", "_start:", "mov %rax, x", "mov x, %rax",
                 "mov %rax, y", "mov y, %rax", "call imprime_num", "call sair",
                 '.include "runtime.s"']
    if any(l not in linhas for l in esperadas):
        return False
    # A secao BSS vem antes da TEXT, e cada variavel e declarada uma unica vez.
    if linhas.index(".section .bss") > linhas.index(".section .text"):
        return False
    resultado = roda([os.path.join(TESTES, "t9_redeclaracao.cmd"), "-"])
    return resultado.stdout.count(".lcomm x, 8") == 1


def main():
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)

    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "--assembly"):
        print("uso: python3 run_testes.py [--assembly]", file=sys.stderr)
        sys.exit(1)

    executar = bool(sys.platform == "linux" and platform.machine() == "x86_64"
                    and shutil.which("as") and shutil.which("ld"))
    if len(sys.argv) == 2 and not executar:
        print("erro: os testes de assembly precisam de Linux x86-64 com as e ld", file=sys.stderr)
        sys.exit(1)

    falhas = 0
    casos = [(TESTES, CASOS), (os.path.join(DIR, "testes", "fun"), CASOS_FUN)]
    for pasta, grupo in casos:
        for nome, valor_esperado, erro in grupo:
            caminho = os.path.join(pasta, nome)
            ok = executa_teste(testa_caso, caminho, valor_esperado, erro, executar)
            print("%-38s %s" % (nome, "OK" if ok else "FALHOU"))
            falhas += not ok

    ok = executa_teste(testa_modelo_assembly)
    print("%-38s %s" % ("modelo do assembly (.bss/.lcomm)", "OK" if ok else "FALHOU"))
    falhas += not ok

    # Entradas longas sao criadas durante o teste para manter os arquivos pequenos.
    cadeia = "v0 = 1;\n" + "".join("v%d = v%d + 1;\n" % (i, i - 1) for i in range(1, 500)) + "{ return v499; }\n"
    casos_longos = [
        ("cadeia de 500 variaveis", cadeia, 500),
        ("aninhamento (1200 parenteses)", "{ return " + "(1 + " * 1200 + "1" + ")" * 1200 + "; }", 1201),
    ]
    for nome, texto, valor_esperado in casos_longos:
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "entrada.cmd")
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            ok = executa_teste(testa_caso, caminho, valor_esperado, None, executar)
            print("%-38s %s" % (nome, "OK" if ok else "FALHOU"))
            falhas += not ok

    suite = unittest.defaultTestLoader.loadTestsFromNames([
        "run_testes_lexica",
        "run_testes_parser",
        "run_testes_semantica",
        "run_testes_impressao",
        "run_testes_interpretador",
        "run_testes_geracao",
        "run_testes_interface",
    ])
    resultado = unittest.TextTestRunner(verbosity=1).run(suite)
    falhas += len(resultado.failures) + len(resultado.errors)

    print()
    if falhas:
        print("%d teste(s) falharam" % falhas)
        sys.exit(1)
    print("todos os testes passaram")
    if not executar:
        print("montagem e execucao do assembly nao verificadas: requer Linux x86-64 com as e ld")


if __name__ == "__main__":
    main()
