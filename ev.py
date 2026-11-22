import os
import sys

MINIMO = -9223372036854775808
MAXIMO = 9223372036854775807

# ----------------------------- Analise lexica ----------------------------- #

NOME_TIPO = {
    "NUMERO": "Numero",
    "IDENT": "Ident",
    "(": "ParenEsq",
    ")": "ParenDir",
    "{": "ChaveEsq",
    "}": "ChaveDir",
    "+": "Soma",
    "-": "Sub",
    "*": "Mult",
    "/": "Div",
    "=": "Igual",
    "==": "Igualdade",
    "<": "Menor",
    ">": "Maior",
    ";": "PontoVirgula",
    "if": "If",
    "else": "Else",
    "while": "While",
    "return": "Return",
}

PALAVRAS_RESERVADAS = {"if", "else", "while", "return"}


class ErroLexico(Exception):
    def __init__(self, posicao, mensagem):
        self.posicao = posicao
        self.mensagem = mensagem


class ErroSintatico(Exception):
    def __init__(self, posicao, mensagem):
        self.posicao = posicao
        self.mensagem = mensagem


class ErroSemantico(Exception):
    def __init__(self, posicao, mensagem):
        self.posicao = posicao
        self.mensagem = mensagem


class ErroExecucao(Exception):
    def __init__(self, mensagem):
        self.mensagem = mensagem


class ErroGeracao(Exception):
    def __init__(self, mensagem):
        self.mensagem = mensagem


def eh_letra(c):
    return "a" <= c <= "z" or "A" <= c <= "Z"


def eh_digito(c):
    return "0" <= c <= "9"


def tokenizar(texto):
    """Agrupa os caracteres da entrada em tokens (tipo, lexema, posicao)."""
    tokens = []
    i = 0
    n = len(texto)

    while i < n:
        c = texto[i]

        if c in " \t\n\r":
            i += 1
            continue

        if eh_digito(c):
            j = i
            while j < n and eh_digito(texto[j]):
                j += 1
            # Letras e digitos comecando por digito (ex.: 237axy) sao erro lexico.
            if j < n and eh_letra(texto[j]):
                while j < n and (eh_letra(texto[j]) or eh_digito(texto[j])):
                    j += 1
                raise ErroLexico(i, "identificador nao pode comecar com digito: '%s'" % texto[i:j])
            tokens.append(("NUMERO", texto[i:j], i))
            i = j
            continue

        if eh_letra(c):
            j = i
            while j < n and (eh_letra(texto[j]) or eh_digito(texto[j])):
                j += 1
            lexema = texto[i:j]
            tipo = lexema if lexema in PALAVRAS_RESERVADAS else "IDENT"
            tokens.append((tipo, lexema, i))
            i = j
            continue

        if c == "=" and i + 1 < n and texto[i + 1] == "=":
            tokens.append(("==", "==", i))
            i += 2
            continue

        if c in "+-*/()=;{}<>":
            tokens.append((c, c, i))
            i += 1
            continue

        raise ErroLexico(i, "caractere invalido '%s'" % c)

    return tokens


def imprime_tokens(tokens):
    print("Tokens:")
    for tipo, lexema, posicao in tokens:
        print('  <%s, "%s", %d>' % (NOME_TIPO[tipo], lexema, posicao))


# ----------------------------- Analise sintatica ---------------------------- #
#
# Arvore sintatica representada por tuplas:
#   ("programa", [declaracoes], [comandos], exp_final, texto_fonte)
#   ("decl", nome, exp, texto_fonte)
#   ("atrib", nome, exp, posicao, texto_fonte)
#   ("if", condicao, [comandos_entao], [comandos_senao])
#   ("while", condicao, [comandos])
#   ("const", valor)
#   ("var", nome, posicao)
#   ("opbin", operador, esq, dir)


def texto_tokens(tokens):
    """Reconstroi o texto de uma sequencia de tokens (usado nos comentarios do assembly)."""
    texto = " ".join(lexema for _, lexema, _ in tokens)
    return texto.replace("( ", "(").replace(" )", ")").replace(" ;", ";")


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def espia(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def avanca(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def erro(self, esperado):
        tok = self.espia()
        if tok is None:
            posicao = self.tokens[-1][2] + len(self.tokens[-1][1]) if self.tokens else 0
            raise ErroSintatico(posicao, "%s esperado, encontrado fim de entrada" % esperado)
        raise ErroSintatico(tok[2], "%s esperado, encontrado '%s'" % (esperado, tok[1]))

    def consome(self, tipo, esperado):
        tok = self.espia()
        if tok is None or tok[0] != tipo:
            self.erro(esperado)
        return self.avanca()

    # <programa> ::= <decl>* '{' <cmd>* 'return' <exp> ';' '}'
    def analisa_programa(self):
        declaracoes = []
        tok = self.espia()
        while tok is not None and tok[0] == "IDENT":
            declaracoes.append(self.analisa_decl())
            tok = self.espia()

        self.consome("{", "'{'")
        comandos = self.analisa_comandos()
        self.consome("return", "'return'")
        exp_final = self.analisa_exp()
        self.consome(";", "';'")
        self.consome("}", "'}'")

        extra = self.espia()
        if extra is not None:
            raise ErroSintatico(
                extra[2], "tokens extras apos o programa, encontrado '%s'" % extra[1]
            )
        return ("programa", declaracoes, comandos, exp_final, texto_tokens(self.tokens))

    # <decl> ::= <ident> '=' <exp> ';'
    def analisa_decl(self):
        inicio = self.pos
        _, nome, _ = self.consome("IDENT", "nome de variavel")
        self.consome("=", "'='")
        exp = self.analisa_exp()
        self.consome(";", "';'")
        return ("decl", nome, exp, texto_tokens(self.tokens[inicio:self.pos]))

    # <cmd> ::= <if> | <while> | <atrib>
    def analisa_comandos(self):
        comandos = []
        tok = self.espia()
        while tok is not None and tok[0] in ("if", "while", "IDENT"):
            if tok[0] == "if":
                comandos.append(self.analisa_if())
            elif tok[0] == "while":
                comandos.append(self.analisa_while())
            else:
                comandos.append(self.analisa_atrib())
            tok = self.espia()
        return comandos

    def analisa_bloco(self):
        self.consome("{", "'{'")
        comandos = self.analisa_comandos()
        self.consome("}", "'}'")
        return comandos

    # <if> ::= 'if' <exp> '{' <cmd>* '}' 'else' '{' <cmd>* '}'
    def analisa_if(self):
        self.consome("if", "'if'")
        condicao = self.analisa_exp()
        comandos_entao = self.analisa_bloco()
        self.consome("else", "'else'")
        comandos_senao = self.analisa_bloco()
        return ("if", condicao, comandos_entao, comandos_senao)

    # <while> ::= 'while' <exp> '{' <cmd>* '}'
    def analisa_while(self):
        self.consome("while", "'while'")
        condicao = self.analisa_exp()
        comandos = self.analisa_bloco()
        return ("while", condicao, comandos)

    # <atrib> ::= <ident> '=' <exp> ';'
    def analisa_atrib(self):
        inicio = self.pos
        _, nome, posicao = self.consome("IDENT", "nome de variavel")
        self.consome("=", "'='")
        exp = self.analisa_exp()
        self.consome(";", "';'")
        return ("atrib", nome, exp, posicao, texto_tokens(self.tokens[inicio:self.pos]))

    # <exp> ::= <exp_a> (('<' | '>' | '==') <exp_a>)*
    def analisa_exp(self):
        esq = self.analisa_exp_a()
        tok = self.espia()
        while tok is not None and tok[0] in ("<", ">", "=="):
            self.avanca()
            dir_ = self.analisa_exp_a()
            esq = ("opbin", tok[0], esq, dir_)
            tok = self.espia()
        return esq

    # <exp_a> ::= <exp_m> (('+' | '-') <exp_m>)*
    def analisa_exp_a(self):
        esq = self.analisa_exp_m()
        tok = self.espia()
        while tok is not None and tok[0] in ("+", "-"):
            self.avanca()
            dir_ = self.analisa_exp_m()
            esq = ("opbin", tok[0], esq, dir_)
            tok = self.espia()
        return esq

    # <exp_m> ::= <prim> (('*' | '/') <prim>)*
    def analisa_exp_m(self):
        esq = self.analisa_prim()
        tok = self.espia()
        while tok is not None and tok[0] in ("*", "/"):
            self.avanca()
            dir_ = self.analisa_prim()
            esq = ("opbin", tok[0], esq, dir_)
            tok = self.espia()
        return esq

    # <prim> ::= <num> | <ident> | '(' <exp> ')'
    def analisa_prim(self):
        tok = self.espia()
        if tok is not None and tok[0] == "NUMERO":
            self.avanca()
            return ("const", int(tok[1]))
        if tok is not None and tok[0] == "IDENT":
            self.avanca()
            return ("var", tok[1], tok[2])
        if tok is not None and tok[0] == "(":
            self.avanca()
            exp = self.analisa_exp()
            self.consome(")", "')'")
            return exp
        self.erro("numero, variavel ou '('")


def parsear(tokens):
    # Permite converter e imprimir constantes com qualquer quantidade de digitos.
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    # Expressoes aninhadas podem ultrapassar o limite padrao do Python.
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 4 * len(tokens) + 100))
    return Parser(tokens).analisa_programa()


# --------------------------------- Impressao -------------------------------- #


def imprime_exp(no):
    if no[0] == "const":
        return str(no[1])
    if no[0] == "var":
        return no[1]
    _, op, esq, dir_ = no
    return "(%s %s %s)" % (op, imprime_exp(esq), imprime_exp(dir_))


def imprime_comandos(comandos, linhas, nivel=1):
    """Acrescenta os comandos em notacao prefixada, indentando os blocos."""
    espacos = "  " * nivel
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, _, _ = no
            linhas.append("%s(atrib %s %s)" % (espacos, nome, imprime_exp(exp)))
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            linhas.append("%s(if %s" % (espacos, imprime_exp(condicao)))
            linhas.append("%s  (entao" % espacos)
            imprime_comandos(comandos_entao, linhas, nivel + 2)
            linhas.append("%s  )" % espacos)
            linhas.append("%s  (senao" % espacos)
            imprime_comandos(comandos_senao, linhas, nivel + 2)
            linhas.append("%s  )" % espacos)
            linhas.append("%s)" % espacos)
        elif no[0] == "while":
            _, condicao, corpo = no
            linhas.append("%s(while %s" % (espacos, imprime_exp(condicao)))
            imprime_comandos(corpo, linhas, nivel + 1)
            linhas.append("%s)" % espacos)


def imprime_arvore(programa):
    _, declaracoes, comandos, exp_final, _ = programa
    linhas = ["(programa"]
    for _, nome, exp, _ in declaracoes:
        linhas.append("  (decl %s %s)" % (nome, imprime_exp(exp)))
    imprime_comandos(comandos, linhas)
    linhas.append("  (resultado %s))" % imprime_exp(exp_final))
    return "\n".join(linhas)


# ------------------------- Analise semantica (contextual) -------------------- #


class TabelaSimbolos:
    """Guarda, para cada nome, se a variavel foi declarada."""

    def __init__(self):
        self.simbolos = {}

    def limpa(self):
        self.simbolos = {}

    def declara(self, nome):
        self.simbolos[nome] = True

    def declarada(self, nome):
        return self.simbolos.get(nome, False)


# Tabela de simbolos global, como sugerido no enunciado.
tabela_simbolos = TabelaSimbolos()


def verifica_exp(no):
    if no[0] == "var":
        if not tabela_simbolos.declarada(no[1]):
            raise ErroSemantico(no[2], "variavel '%s' nao declarada" % no[1])
    elif no[0] == "opbin":
        verifica_exp(no[2])
        verifica_exp(no[3])


def verifica_comandos(comandos):
    """Verifica todos os blocos sem executar as condicoes ou criar variaveis."""
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, posicao, _ = no
            if not tabela_simbolos.declarada(nome):
                raise ErroSemantico(posicao, "variavel '%s' nao declarada" % nome)
            verifica_exp(exp)
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            verifica_exp(condicao)
            verifica_comandos(comandos_entao)
            verifica_comandos(comandos_senao)
        elif no[0] == "while":
            _, condicao, corpo = no
            verifica_exp(condicao)
            verifica_comandos(corpo)


def verifica_programa(programa):
    """Verifica declaracoes na ordem, todos os comandos e a expressao final."""
    _, declaracoes, comandos, exp_final, _ = programa
    tabela_simbolos.limpa()
    for _, nome, exp, _ in declaracoes:
        verifica_exp(exp)
        tabela_simbolos.declara(nome)
    verifica_comandos(comandos)
    verifica_exp(exp_final)


# -------------------------------- Interpretador ------------------------------ #


def avaliar(no, ambiente):
    if no[0] == "const":
        return no[1]

    if no[0] == "var":
        return ambiente[no[1]]

    _, op, esq, dir_ = no
    a = avaliar(esq, ambiente)
    b = avaliar(dir_, ambiente)

    if op == "+":
        valor = a + b
    elif op == "-":
        valor = a - b
    elif op == "*":
        valor = a * b
    elif op == "/":
        if b == 0:
            raise ErroExecucao("divisao por zero")
        q = a // b
        if a % b != 0 and (a < 0) != (b < 0):
            q += 1
        valor = q
    elif op == "<":
        valor = int(a < b)
    elif op == ">":
        valor = int(a > b)
    elif op == "==":
        valor = int(a == b)

    return valor


def executar_comandos(comandos, ambiente):
    """Executa os comandos em ordem, alterando o ambiente das variaveis."""
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, _, _ = no
            ambiente[nome] = avaliar(exp, ambiente)
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            if avaliar(condicao, ambiente) != 0:
                executar_comandos(comandos_entao, ambiente)
            else:
                executar_comandos(comandos_senao, ambiente)
        elif no[0] == "while":
            _, condicao, corpo = no
            while avaliar(condicao, ambiente) != 0:
                executar_comandos(corpo, ambiente)


def avaliar_programa(programa):
    _, declaracoes, comandos, exp_final, _ = programa
    ambiente = {}
    for _, nome, exp, _ in declaracoes:
        ambiente[nome] = avaliar(exp, ambiente)
    executar_comandos(comandos, ambiente)
    return avaliar(exp_final, ambiente)


# ----------------------------- Geracao de codigo ----------------------------- #

# Nomes ja usados como simbolos em runtime.s; o '_' nao e valido em EV,
# entao o prefixo nao colide com outras variaveis.
SIMBOLOS_RUNTIME = {"buffer", "sair"}


def simbolo(nome):
    return "var_" + nome if nome in SIMBOLOS_RUNTIME else nome


def verifica_constantes_exp(no):
    if no[0] == "const":
        if not MINIMO <= no[1] <= MAXIMO:
            raise ErroGeracao("constante fora do intervalo de inteiros de 64 bits")
    elif no[0] == "opbin":
        verifica_constantes_exp(no[2])
        verifica_constantes_exp(no[3])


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
    for _, _, exp, _ in declaracoes:
        verifica_constantes_exp(exp)
    verifica_constantes_comandos(comandos)
    verifica_constantes_exp(exp_final)


def gerar_codigo(no, codigo):
    """Acrescenta o assembly do no, deixando seu resultado em RAX."""
    if no[0] == "const":
        codigo.append("  movabs $%d, %%rax" % no[1])
        return

    if no[0] == "var":
        codigo.append("  mov %s, %%rax" % simbolo(no[1]))
        return

    _, op, esq, dir_ = no

    # Salva o lado direito para manter a ordem da subtracao e da divisao.
    gerar_codigo(dir_, codigo)
    codigo.append("  push %rax")
    gerar_codigo(esq, codigo)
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
    elif op == "/":
        codigo.append("  cmp $0, %rbx")
        codigo.append("  je erro_div_zero")
        # IDIV tambem falha quando MINIMO / -1 nao cabe em 64 bits com sinal.
        codigo.append("  movabs $%d, %%rcx" % MINIMO)
        codigo.append("  cmp %rcx, %rax")
        codigo.append("  sete %cl")
        codigo.append("  cmp $-1, %rbx")
        codigo.append("  sete %dl")
        codigo.append("  and %cl, %dl")
        codigo.append("  jnz erro_overflow")
        codigo.append("  cqo")
        codigo.append("  idiv %rbx")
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


def gerar_comandos(comandos, codigo, contador):
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, _, texto = no
            codigo.append("  # " + texto)
            gerar_codigo(exp, codigo)
            codigo.append("  mov %%rax, %s" % simbolo(nome))
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            falso = novo_rotulo(contador, "falso")
            fim = novo_rotulo(contador, "fim")
            gerar_codigo(condicao, codigo)
            codigo.append("  cmp $0, %rax")
            codigo.append("  jz " + falso)
            gerar_comandos(comandos_entao, codigo, contador)
            codigo.append("  jmp " + fim)
            codigo.append(falso + ":")
            gerar_comandos(comandos_senao, codigo, contador)
            codigo.append(fim + ":")
        elif no[0] == "while":
            _, condicao, corpo = no
            inicio = novo_rotulo(contador, "inicio")
            fim = novo_rotulo(contador, "fim")
            codigo.append(inicio + ":")
            gerar_codigo(condicao, codigo)
            codigo.append("  cmp $0, %rax")
            codigo.append("  jz " + fim)
            gerar_comandos(corpo, codigo, contador)
            codigo.append("  jmp " + inicio)
            codigo.append(fim + ":")


def gerar_programa(programa):
    verifica_constantes(programa)
    _, declaracoes, comandos, exp_final, texto_fonte = programa
    contador = [0]

    codigo = ["# Programa-fonte:", "# " + texto_fonte]

    # 1. Uma diretiva .lcomm por variavel (redeclaracoes reutilizam o espaco).
    codigo.append("")
    codigo.append("  .section .bss")
    variaveis = []
    for _, nome, _, _ in declaracoes:
        if nome not in variaveis:
            variaveis.append(nome)
            codigo.append("  .lcomm %s, 8" % simbolo(nome))

    codigo.append("")
    codigo.append("  .section .text")
    codigo.append("  .globl _start")
    codigo.append("")
    codigo.append("_start:")

    # 2. Codigo de cada declaracao, guardando RAX na variavel.
    for _, nome, exp, texto in declaracoes:
        codigo.append("  # " + texto)
        gerar_codigo(exp, codigo)
        codigo.append("  mov %%rax, %s" % simbolo(nome))
        codigo.append("")

    # 3. Comandos do corpo, seguidos pela expressao de resultado.
    gerar_comandos(comandos, codigo, contador)
    codigo.append("  # Resultado final")
    gerar_codigo(exp_final, codigo)
    codigo.append("")
    codigo.append("  call imprime_num")
    codigo.append("  call sair")
    codigo.append("")
    codigo.append('  .include "runtime.s"')
    return "\n".join(codigo) + "\n"


# ------------------------------------ main ----------------------------------- #


def main():
    if len(sys.argv) not in (2, 3):
        print("uso: python3 ev.py <arquivo.cmd> [saida.s | - | --interpretar]", file=sys.stderr)
        sys.exit(1)

    caminho = sys.argv[1]
    interpretar = len(sys.argv) == 3 and sys.argv[2] == "--interpretar"
    saida = sys.argv[2] if len(sys.argv) == 3 else os.path.splitext(caminho)[0] + ".s"
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            texto = f.read()
    except (OSError, UnicodeError) as e:
        print("erro: nao foi possivel abrir o arquivo '%s': %s" % (caminho, e), file=sys.stderr)
        sys.exit(1)

    try:
        tokens = tokenizar(texto)
    except ErroLexico as e:
        print("Erro lexico na posicao %d: %s" % (e.posicao, e.mensagem), file=sys.stderr)
        sys.exit(1)

    if interpretar:
        imprime_tokens(tokens)

    try:
        arvore = parsear(tokens)
    except ErroSintatico as e:
        print("Erro sintatico na posicao %d: %s" % (e.posicao, e.mensagem), file=sys.stderr)
        sys.exit(1)

    if interpretar:
        print("\nArvore:\n%s" % imprime_arvore(arvore))

    try:
        verifica_programa(arvore)
    except ErroSemantico as e:
        print("Erro semantico na posicao %d: %s" % (e.posicao, e.mensagem), file=sys.stderr)
        sys.exit(1)

    if interpretar:
        try:
            valor = avaliar_programa(arvore)
        except ErroExecucao as e:
            print("Erro em tempo de execucao: %s" % e.mensagem, file=sys.stderr)
            sys.exit(1)

        print("\nValor: %d" % valor)
        return

    try:
        programa = gerar_programa(arvore)
    except ErroGeracao as e:
        print("Erro na geracao de codigo: %s" % e.mensagem, file=sys.stderr)
        sys.exit(1)

    if saida == "-":
        print(programa, end="")
        return

    mesmo_arquivo = os.path.normcase(os.path.realpath(saida)) == os.path.normcase(os.path.realpath(caminho))
    try:
        mesmo_arquivo = mesmo_arquivo or os.path.samefile(caminho, saida)
    except OSError:
        # A saida pode ainda nao existir; erros de escrita sao tratados abaixo.
        pass
    if mesmo_arquivo:
        print("erro: o arquivo de saida deve ser diferente do arquivo de entrada", file=sys.stderr)
        sys.exit(1)

    try:
        with open(saida, "w", encoding="utf-8", newline="\n") as f:
            f.write(programa)
    except OSError as e:
        print("erro: nao foi possivel salvar o arquivo '%s': %s" % (saida, e), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
