MINIMO = -9223372036854775808
MAXIMO = 9223372036854775807


class ErroGeracao(Exception):
    def __init__(self, mensagem):
        self.mensagem = mensagem


# Nomes ja usados como simbolos em runtime.s; o '_' nao e valido em EV,
# entao o prefixo nao colide com outras variaveis.
SIMBOLOS_RUNTIME = {"buffer", "sair"}


def simbolo(nome):
    return "var_" + nome if nome in SIMBOLOS_RUNTIME else nome


def rotulo_funcao(nome):
    if nome == "print":
        return ".Lfun_print"
    return "fun_" + nome if nome in SIMBOLOS_RUNTIME else nome


def endereco(nome, locais):
    if nome in locais:
        return "%d(%%rbp)" % locais[nome]
    return simbolo(nome)


def verifica_constantes_exp(no):
    if no[0] == "const":
        if not MINIMO <= no[1] <= MAXIMO:
            raise ErroGeracao("constante fora do intervalo de inteiros de 64 bits")
    elif no[0] == "opbin":
        verifica_constantes_exp(no[2])
        verifica_constantes_exp(no[3])
    elif no[0] == "chamada":
        for argumento in no[3]:
            verifica_constantes_exp(argumento)


def verifica_constantes_comandos(comandos):
    for no in comandos:
        if no[0] == "atrib":
            verifica_constantes_exp(no[2])
        elif no[0] == "if":
            verifica_constantes_exp(no[1])
            verifica_constantes_comandos(no[2])
            verifica_constantes_comandos(no[3])
        elif no[0] == "while":
            verifica_constantes_exp(no[1])
            verifica_constantes_comandos(no[2])


def verifica_constantes(programa):
    """Valida os literais sem executar expressoes, condicoes ou lacos."""
    _, declaracoes, comandos, exp_final, _ = programa
    for no in declaracoes:
        if no[0] == "fun":
            _, _, _, _, locais, corpo, resultado = no
            for _, _, exp, _, _ in locais:
                verifica_constantes_exp(exp)
            verifica_constantes_comandos(corpo)
            verifica_constantes_exp(resultado)
        else:
            verifica_constantes_exp(no[2])
    verifica_constantes_comandos(comandos)
    verifica_constantes_exp(exp_final)


def gerar_codigo(no, codigo, locais):
    """Acrescenta o assembly do no, deixando seu resultado em RAX."""
    if no[0] == "const":
        codigo.append("  movabs $%d, %%rax" % no[1])
        return

    if no[0] == "var":
        codigo.append("  mov %s, %%rax" % endereco(no[1], locais))
        return

    if no[0] == "chamada":
        _, nome, _, argumentos = no
        for argumento in reversed(argumentos):
            gerar_codigo(argumento, codigo, locais)
            codigo.append("  push %rax")
        codigo.append("  call " + rotulo_funcao(nome))
        if argumentos:
            codigo.append("  add $%d, %%rsp" % (8 * len(argumentos)))
        return

    _, op, esq, dir_ = no

    # Salva o lado direito para manter a ordem da subtracao e da divisao.
    gerar_codigo(dir_, codigo, locais)
    codigo.append("  push %rax")
    gerar_codigo(esq, codigo, locais)
    codigo.append("  pop %rbx")

    if op == "+":
        codigo.append("  add %rbx, %rax")
        codigo.append("  jo erro_overflow")
    elif op == "-":
        codigo.append("  sub %rbx, %rax")
        codigo.append("  jo erro_overflow")
    elif op == "*":
        codigo.append("  imul %rbx, %rax")
        codigo.append("  jo erro_overflow")
    elif op in ("/", "%"):
        codigo.append("  cmp $0, %rbx")
        codigo.append("  je erro_div_zero")
        if op == "/":
            # IDIV tambem falha quando MINIMO / -1 nao cabe em 64 bits com sinal.
            codigo.append("  movabs $%d, %%rcx" % MINIMO)
            codigo.append("  cmp %rcx, %rax")
            codigo.append("  sete %cl")
            codigo.append("  cmp $-1, %rbx")
            codigo.append("  sete %dl")
            codigo.append("  and %cl, %dl")
            codigo.append("  jnz erro_overflow")
        else:
            # Todo resto por -1 e zero, inclusive quando o quociente estouraria.
            codigo.extend(["  cmp $-1, %rbx", "  jne 1f", "  xor %eax, %eax",
                           "  jmp 2f", "1:"])
        codigo.append("  cqo")
        codigo.append("  idiv %rbx")
        if op == "%":
            codigo.extend(["  mov %rdx, %rax", "2:"])
    elif op in ("<", ">", "=="):
        instrucao = {"<": "setl", ">": "setg", "==": "setz"}[op]
        codigo.append("  xor %rcx, %rcx")
        codigo.append("  cmp %rbx, %rax")
        codigo.append("  %s %%cl" % instrucao)
        codigo.append("  mov %rcx, %rax")


def novo_rotulo(contador, nome):
    rotulo = ".Lcmd_%s%d" % (nome, contador[0])
    contador[0] += 1
    return rotulo


def gerar_comandos(comandos, codigo, contador, locais):
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, _, texto = no
            codigo.append("  # " + texto)
            gerar_codigo(exp, codigo, locais)
            codigo.append("  mov %%rax, %s" % endereco(nome, locais))
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            falso = novo_rotulo(contador, "falso")
            fim = novo_rotulo(contador, "fim")
            gerar_codigo(condicao, codigo, locais)
            codigo.append("  cmp $0, %rax")
            codigo.append("  jz " + falso)
            gerar_comandos(comandos_entao, codigo, contador, locais)
            codigo.append("  jmp " + fim)
            codigo.append(falso + ":")
            gerar_comandos(comandos_senao, codigo, contador, locais)
            codigo.append(fim + ":")
        elif no[0] == "while":
            _, condicao, corpo = no
            inicio = novo_rotulo(contador, "inicio")
            fim = novo_rotulo(contador, "fim")
            codigo.append(inicio + ":")
            gerar_codigo(condicao, codigo, locais)
            codigo.append("  cmp $0, %rax")
            codigo.append("  jz " + fim)
            gerar_comandos(corpo, codigo, contador, locais)
            codigo.append("  jmp " + inicio)
            codigo.append(fim + ":")


def gerar_funcao(no, codigo, contador):
    _, nome, _, parametros, declaracoes, comandos, resultado = no
    nomes_parametros = [tok[1] for tok in parametros]
    nomes_locais = dict.fromkeys(decl[1] for decl in declaracoes
                               if decl[1] not in nomes_parametros)
    tamanho = 8 * len(nomes_locais)
    # Depois dos locais ficam o RBP salvo, o endereco de retorno e os argumentos.
    locais = {param: tamanho + 16 + 8 * i for i, param in enumerate(nomes_parametros)}
    offsets_locais = {local: 8 * i for i, local in enumerate(nomes_locais)}

    codigo.extend(["", rotulo_funcao(nome) + ":", "  push %rbp"])
    if tamanho:
        codigo.append("  sub $%d, %%rsp" % tamanho)
    codigo.append("  mov %rsp, %rbp")

    for _, local, exp, texto, _ in declaracoes:
        codigo.append("  # " + texto)
        gerar_codigo(exp, codigo, locais)
        if local in offsets_locais:
            locais[local] = offsets_locais[local]
        codigo.append("  mov %%rax, %s" % endereco(local, locais))

    gerar_comandos(comandos, codigo, contador, locais)
    gerar_codigo(resultado, codigo, locais)
    if tamanho:
        codigo.append("  add $%d, %%rsp" % tamanho)
    codigo.extend(["  pop %rbp", "  ret"])


def gerar_programa(programa):
    verifica_constantes(programa)
    _, declaracoes, comandos, exp_final, texto_fonte = programa
    globais = [no for no in declaracoes if no[0] == "decl"]
    funcoes = [no for no in declaracoes if no[0] == "fun"]
    contador = [0]
    locais = {}

    codigo = ["# Programa-fonte:", "# " + texto_fonte]

    # 1. Uma diretiva .lcomm por variavel (redeclaracoes reutilizam o espaco).
    codigo.append("")
    codigo.append("  .section .bss")
    for nome in dict.fromkeys(no[1] for no in globais):
        codigo.append("  .lcomm %s, 8" % simbolo(nome))

    codigo.append("")
    codigo.append("  .section .text")
    codigo.append("  .globl _start")
    codigo.append("")
    codigo.append("_start:")

    # 2. Codigo de cada declaracao, guardando RAX na variavel.
    for _, nome, exp, texto, _ in globais:
        codigo.append("  # " + texto)
        gerar_codigo(exp, codigo, locais)
        codigo.append("  mov %%rax, %s" % simbolo(nome))
        codigo.append("")

    # 3. Comandos do corpo, seguidos pela expressao de resultado.
    gerar_comandos(comandos, codigo, contador, locais)
    codigo.append("  # Resultado final")
    gerar_codigo(exp_final, codigo, locais)
    codigo.append("")
    codigo.append("  call imprime_num")
    codigo.append("  call sair")
    for funcao in funcoes:
        gerar_funcao(funcao, codigo, contador)
    codigo.append("")
    codigo.append('  .include "runtime.s"')
    return "\n".join(codigo) + "\n"
