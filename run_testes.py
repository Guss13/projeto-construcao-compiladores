import os
import platform
import shutil
import subprocess
import sys
import tempfile

DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(DIR, "ev.py")
TESTES = os.path.join(DIR, "testes")

# (arquivo, valor_esperado, erro_esperado)
# erro_esperado: None, "lexico", "sintatico", "semantico", "execucao" ou "geracao"
CASOS = [
    ("t1_perimetro.ev", 140, None),
    ("t2_exemplo_pdf.ev", 60467, None),
    ("t3_exemplo_codigo.ev", 18172, None),
    ("t4_exemplo_tabela.ev", 33577, None),
    ("t5_sem_declaracoes.ev", 14, None),
    ("t6_precedencia.ev", 1420, None),
    ("t7_associatividade.ev", 80, None),
    ("t8_nomes_longos.ev", 225, None),
    ("t9_redeclaracao.ev", 11, None),
    ("t10_negativo.ev", -10, None),
    ("t11_maiusculas.ev", 34, None),
    ("t12_sem_espacos.ev", 12, None),
    ("t13_nomes_runtime.ev", 92, None),
    ("erro_semantico_pdf.ev", None, "semantico"),
    ("erro_semantico_final.ev", None, "semantico"),
    ("erro_semantico_autorreferencia.ev", None, "semantico"),
    ("erro_semantico_maiuscula.ev", None, "semantico"),
    ("erro_semantico_sem_decl.ev", None, "semantico"),
    ("erro_semantico_aninhado.ev", None, "semantico"),
    ("erro_lexico_ident_digito.ev", None, "lexico"),
    ("erro_lexico_caractere.ev", None, "lexico"),
    ("erro_sintatico_sem_ponto_virgula.ev", None, "sintatico"),
    ("erro_sintatico_sem_igual_final.ev", None, "sintatico"),
    ("erro_sintatico_sem_resultado.ev", None, "sintatico"),
    ("erro_sintatico_decl_sem_exp.ev", None, "sintatico"),
    ("erro_sintatico_extra.ev", None, "sintatico"),
    ("erro_sintatico_sem_fecha.ev", None, "sintatico"),
    ("erro_div_zero.ev", None, "execucao"),
    # Interpretaveis em Python, mas fora dos limites de 64 bits do assembly.
    ("erro_overflow.ev", 9223372036854775808, "geracao"),
    ("erro_constante_grande.ev", 9223372036854775808, "geracao"),
]

MENSAGEM = {
    "lexico": "Erro lexico",
    "sintatico": "Erro sintatico",
    "semantico": "Erro semantico",
    "execucao": "Erro em tempo de execucao",
    "geracao": "Erro na geracao de codigo",
}


def roda(args):
    return subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True)


def testa_interpretador(caminho, valor_esperado, erro):
    resultado = roda([caminho, "--interpretar"])
    if erro in (None, "geracao"):
        linha = next((l for l in resultado.stdout.splitlines() if l.startswith("Valor:")), None)
        ok = resultado.returncode == 0 and linha is not None and int(linha[6:]) == valor_esperado
    else:
        ok = resultado.returncode == 1 and MENSAGEM[erro] in resultado.stderr
    if not ok:
        print(resultado.stdout + resultado.stderr)
    return ok


def testa_compilador(caminho, valor_esperado, erro, executar):
    deve_compilar = erro in (None, "execucao")

    with tempfile.TemporaryDirectory() as pasta:
        saida = os.path.join(pasta, "programa.s")
        resultado = roda([caminho, saida])
        if (resultado.returncode == 0) != deve_compilar or resultado.stdout:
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
            resultado = subprocess.run(comando, capture_output=True, text=True)
            if resultado.returncode != 0:
                print(resultado.stdout + resultado.stderr)
                return False

        resultado = subprocess.run([executavel], capture_output=True, text=True, timeout=10)
        if erro == "execucao":
            return (resultado.returncode == 1 and not resultado.stdout
                    and "divisao por zero" in resultado.stderr)
        ok = (resultado.returncode == 0 and resultado.stdout == "%d\n" % valor_esperado
              and not resultado.stderr)
        if not ok:
            print(resultado.stdout + resultado.stderr)
        return ok


def testa_modelo_assembly():
    """Confere o assembly do exemplo do enunciado: secao BSS, .lcomm e MOVs das variaveis."""
    resultado = roda([os.path.join(TESTES, "t3_exemplo_codigo.ev"), "-"])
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
    resultado = roda([os.path.join(TESTES, "t9_redeclaracao.ev"), "-"])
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
    for nome, valor_esperado, erro in CASOS:
        caminho = os.path.join(TESTES, nome)
        ok = (testa_interpretador(caminho, valor_esperado, erro)
              and testa_compilador(caminho, valor_esperado, erro, executar))
        print("%-38s %s" % (nome, "OK" if ok else "FALHOU"))
        falhas += not ok

    ok = testa_modelo_assembly()
    print("%-38s %s" % ("modelo do assembly (.bss/.lcomm)", "OK" if ok else "FALHOU"))
    falhas += not ok

    # Entradas longas sao criadas durante o teste para manter os arquivos pequenos.
    cadeia = "v0 = 1;\n" + "".join("v%d = v%d + 1;\n" % (i, i - 1) for i in range(1, 500)) + "= v499\n"
    casos_longos = [
        ("cadeia de 500 variaveis", cadeia, 500),
        ("aninhamento (1200 parenteses)", "= " + "(1 + " * 1200 + "1" + ")" * 1200, 1201),
    ]
    for nome, texto, valor_esperado in casos_longos:
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "entrada.ev")
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            ok = (testa_interpretador(caminho, valor_esperado, None)
                  and testa_compilador(caminho, valor_esperado, None, executar))
            print("%-38s %s" % (nome, "OK" if ok else "FALHOU"))
            falhas += not ok

    print()
    if falhas:
        print("%d teste(s) falharam" % falhas)
        sys.exit(1)
    print("todos os testes passaram")
    if not executar:
        print("montagem e execucao do assembly nao verificadas: requer Linux x86-64 com as e ld")


if __name__ == "__main__":
    main()
