from collections import ChainMap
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
    "%": "Resto",
    "=": "Igual",
    "==": "Igualdade",
    "!=": "Diferente",
    "<": "Menor",
    ">": "Maior",
    ";": "PontoVirgula",
    ",": "Virgula",
    "fun": "Fun",
    "var": "Var",
    "main": "Main",
    "for": "For",
    "+=": "SomaIgual",
    "-=": "SubIgual",
    "*=": "MultIgual",
    "/=": "DivIgual",
    "<=": "MenorIgual",
    ">=": "MaiorIgual",
    "++": "Incremento",
    "--": "Decremento",
    "&&": "ELogico",
    "||": "OuLogico",
    "!": "NegacaoLogica",
    "if": "If",
    "else": "Else",
    "while": "While",
    "return": "Return",
}

PALAVRAS_FUN = {"fun", "var", "main", "for"}
PALAVRAS_RESERVADAS = {"if", "else", "while", "return"} | PALAVRAS_FUN
ATRIBUICOES_COMPOSTAS = {"+=", "-=", "*=", "/="}
ATUALIZACOES = {"++", "--"}
COMPARACOES_FUN = {"<=": ">", ">=": "<", "!=": "=="}
OPERADORES_DUPLOS = ({"==", "&&", "||"} | ATRIBUICOES_COMPOSTAS |
                     ATUALIZACOES | COMPARACOES_FUN.keys())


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

        operador = texto[i:i + 2]
        if operador in OPERADORES_DUPLOS:
            tokens.append((operador, operador, i))
            i += 2
            continue

        if c in "+-*/%()=;{}<>,!":
            tokens.append((c, c, i))
            i += 1
            continue

        raise ErroLexico(i, "caractere invalido '%s'" % c)

    # Em Cmd, as novas palavras-chave ainda podem ser nomes de variavel.
    if tokens and (tokens[0][0] in ("IDENT", "{") or
                   (tokens[0][0] in PALAVRAS_FUN and len(tokens) > 1 and tokens[1][0] == "=")):
        return [("IDENT" if tipo in PALAVRAS_FUN else tipo, lexema, pos)
                for tipo, lexema, pos in tokens]
    return tokens


def imprime_tokens(tokens):
    print("Tokens:")
    for tipo, lexema, posicao in tokens:
        print('  <%s, "%s", %d>' % (NOME_TIPO[tipo], lexema, posicao))


# ----------------------------- Analise sintatica ---------------------------- #
#
# Arvore sintatica representada por tuplas:
#   ("programa", [declaracoes], [comandos], exp_final, texto_fonte)
#   ("decl", nome, exp, texto_fonte, posicao)
#   ("fun", nome, posicao, parametros, declaracoes_locais, comandos, exp_final)
#   ("chamada", nome, posicao, argumentos)
#   ("atrib", nome, exp, posicao, texto_fonte)
#   ("if", condicao, [comandos_entao], [comandos_senao])
#   ("while", condicao, [comandos])
#   ("const", valor)
#   ("var", nome, posicao)
#   ("opbin", operador, esq, dir)


def texto_tokens(tokens):
    """Reconstroi o texto de uma sequencia de tokens (usado nos comentarios do assembly)."""
    texto = " ".join(lexema for _, lexema, _ in tokens)
    return texto.replace("( ", "(").replace(" )", ")").replace(" ;", ";").replace(" ,", ",")


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.modo_fun = self.tipo_atual() not in ("IDENT", "{")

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

    def tipo_atual(self):
        tok = self.espia()
        return tok[0] if tok is not None else None

    # Fun: <decl>* 'main' '{' <cmd>* 'return' <exp> ';' '}'
    def analisa_programa(self):
        declaracoes = []
        if not self.modo_fun:
            # Mantem a entrada Cmd para os programas da atividade anterior.
            while self.tipo_atual() == "IDENT":
                declaracoes.append(self.analisa_decl())
        else:
            while self.tipo_atual() in ("var", "fun"):
                if self.tipo_atual() == "fun":
                    declaracoes.append(self.analisa_funcao())
                else:
                    declaracoes.append(self.analisa_decl(com_var=True))
            self.consome("main", "'main'")

        self.consome("{", "'{'")
        comandos, exp_final = self.analisa_corpo()

        extra = self.espia()
        if extra is not None:
            raise ErroSintatico(
                extra[2], "tokens extras apos o programa, encontrado '%s'" % extra[1]
            )
        return ("programa", declaracoes, comandos, exp_final, texto_tokens(self.tokens))

    def analisa_corpo(self):
        comandos = self.analisa_comandos()
        self.consome("return", "'return'")
        exp_final = self.analisa_exp()
        self.consome(";", "';'")
        self.consome("}", "'}'")
        return comandos, exp_final

    def analisa_lista(self, analisa_item):
        self.consome("(", "'('")
        itens = []
        if self.tipo_atual() != ")":
            itens.append(analisa_item())
            while self.tipo_atual() == ",":
                self.avanca()
                itens.append(analisa_item())
        self.consome(")", "')'")
        return itens

    def analisa_funcao(self):
        self.consome("fun", "'fun'")
        _, nome, posicao = self.consome("IDENT", "nome de funcao")
        parametros = self.analisa_lista(lambda: self.consome("IDENT", "nome de parametro"))
        self.consome("{", "'{'")
        locais = []
        while self.tipo_atual() == "var":
            locais.append(self.analisa_decl(com_var=True))
        comandos, exp_final = self.analisa_corpo()
        return ("fun", nome, posicao, parametros, locais, comandos, exp_final)

    def analisa_decl(self, com_var=False):
        inicio = self.pos
        if com_var:
            self.consome("var", "'var'")
        _, nome, posicao = self.consome("IDENT", "nome de variavel")
        if com_var and self.tipo_atual() == ";":
            exp = ("const", 0)
        else:
            self.consome("=", "'='")
            exp = self.analisa_exp()
        self.consome(";", "';'")
        return ("decl", nome, exp, texto_tokens(self.tokens[inicio:self.pos]), posicao)

    # <cmd> ::= <if> | <while> | <atrib>
    def analisa_comandos(self):
        comandos = []
        while self.tipo_atual() in ("if", "while", "for", "IDENT"):
            tipo = self.tipo_atual()
            if tipo == "if":
                comandos.append(self.analisa_if())
            elif tipo == "while":
                comandos.append(self.analisa_while())
            elif tipo == "for":
                comandos.extend(self.analisa_for())
            else:
                comandos.append(self.analisa_atrib())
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
        comandos_senao = []
        if self.tipo_atual() == "else" or not self.modo_fun:
            self.consome("else", "'else'")
            comandos_senao = self.analisa_bloco()
        return ("if", condicao, comandos_entao, comandos_senao)

    # <while> ::= 'while' <exp> '{' <cmd>* '}'
    def analisa_while(self):
        self.consome("while", "'while'")
        condicao = self.analisa_exp()
        comandos = self.analisa_bloco()
        return ("while", condicao, comandos)

    def analisa_for(self):
        self.consome("for", "'for'")
        self.consome("(", "'('")
        inicializacao = self.analisa_atrib()
        condicao = self.analisa_exp()
        self.consome(";", "';'")
        passo = self.analisa_atrib(terminador=")")
        corpo = self.analisa_bloco()
        corpo.append(passo)
        return inicializacao, ("while", condicao, corpo)

    def analisa_atrib(self, terminador=";"):
        inicio = self.pos
        _, nome, posicao = self.consome("IDENT", "nome de variavel")
        tipo = self.tipo_atual()
        if self.modo_fun and tipo in ATUALIZACOES:
            self.avanca()
            exp = ("opbin", tipo[0], ("var", nome, posicao), ("const", 1))
        elif self.modo_fun and tipo in ATRIBUICOES_COMPOSTAS:
            self.avanca()
            exp = ("opbin", tipo[0], ("var", nome, posicao), self.analisa_exp())
        else:
            self.consome("=", "'='")
            exp = self.analisa_exp()
        fim = self.pos
        self.consome(terminador, repr(terminador))
        if terminador == ";":
            fim = self.pos
        return ("atrib", nome, exp, posicao, texto_tokens(self.tokens[inicio:fim]))

    def analisa_exp(self):
        if self.modo_fun:
            return self.analisa_logica(self.analisa_e, "||", ">", 0)
        return self.analisa_comparacao()

    def analisa_e(self):
        return self.analisa_logica(self.analisa_comparacao, "&&", "==", 2)

    def analisa_logica(self, operando, operador, comparacao, limite):
        esq = operando()
        while self.tipo_atual() == operador:
            self.avanca()
            dir_ = operando()
            # Cada lado e avaliado uma vez e convertido em 0 ou 1.
            soma = ("opbin", "+", teste_zero(teste_zero(esq)), teste_zero(teste_zero(dir_)))
            esq = ("opbin", comparacao, soma, ("const", limite))
        return esq

    def analisa_comparacao(self):
        esq = self.analisa_exp_a()
        operadores = {"<", ">", "=="}
        if self.modo_fun:
            operadores |= COMPARACOES_FUN.keys()
        while self.tipo_atual() in operadores:
            op, _, _ = self.avanca()
            dir_ = self.analisa_exp_a()
            if op in COMPARACOES_FUN:
                # Uma comparacao invertida evita duplicar chamadas nos operandos.
                esq = teste_zero(("opbin", COMPARACOES_FUN[op], esq, dir_))
            else:
                esq = ("opbin", op, esq, dir_)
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

    # <exp_m> ::= <unario> (('*' | '/' | '%') <unario>)*
    def analisa_exp_m(self):
        esq = self.analisa_unario()
        tok = self.espia()
        operadores = ("*", "/", "%") if self.modo_fun else ("*", "/")
        while tok is not None and tok[0] in operadores:
            self.avanca()
            dir_ = self.analisa_unario()
            esq = ("opbin", tok[0], esq, dir_)
            tok = self.espia()
        return esq

    def analisa_unario(self):
        if self.modo_fun and self.tipo_atual() in ("-", "!"):
            op, _, _ = self.avanca()
            exp = self.analisa_unario()
            if op == "!":
                return teste_zero(exp)
            return ("opbin", "-", ("const", 0), exp)
        return self.analisa_prim()

    # <prim> ::= <num> | <ident> | '(' <exp> ')' | <chamada>
    def analisa_prim(self):
        tok = self.espia()
        if tok is not None and tok[0] == "NUMERO":
            self.avanca()
            return ("const", int(tok[1]))
        if tok is not None and tok[0] == "IDENT":
            self.avanca()
            if self.modo_fun and self.tipo_atual() == "(":
                return ("chamada", tok[1], tok[2], self.analisa_lista(self.analisa_exp))
            return ("var", tok[1], tok[2])
        if tok is not None and tok[0] == "(":
            self.avanca()
            exp = self.analisa_exp()
            self.consome(")", "')'")
            return exp
        self.erro("numero, variavel ou '('")


def teste_zero(exp):
    return ("opbin", "==", exp, ("const", 0))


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
    if no[0] == "chamada":
        partes = ["chamada", no[1]] + [imprime_exp(arg) for arg in no[3]]
        return "(%s)" % " ".join(partes)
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
    for no in declaracoes:
        if no[0] == "decl":
            _, nome, exp, _, _ = no
            linhas.append("  (decl %s %s)" % (nome, imprime_exp(exp)))
        else:
            _, nome, _, parametros, locais, corpo, resultado = no
            linhas.append("  (fun %s (%s)" % (nome, " ".join(tok[1] for tok in parametros)))
            for _, local, exp, _, _ in locais:
                linhas.append("    (decl %s %s)" % (local, imprime_exp(exp)))
            imprime_comandos(corpo, linhas, nivel=2)
            linhas.append("    (resultado %s))" % imprime_exp(resultado))
    imprime_comandos(comandos, linhas)
    linhas.append("  (resultado %s))" % imprime_exp(exp_final))
    return "\n".join(linhas)


# ------------------------- Analise semantica (contextual) -------------------- #


class TabelaSimbolos:
    """Registra variaveis globais e a aridade das funcoes ja declaradas."""

    def __init__(self):
        self.globais = set()
        self.funcoes = {}

    def verifica_variavel(self, nome, posicao, locais):
        if nome not in locais and nome not in self.globais:
            raise ErroSemantico(posicao, "variavel '%s' nao declarada" % nome)


def verifica_exp(no, tabela, locais):
    if no[0] == "var":
        tabela.verifica_variavel(no[1], no[2], locais)
    elif no[0] == "chamada":
        _, nome, posicao, argumentos = no
        aridade = 1 if nome == "print" else tabela.funcoes.get(nome)
        if aridade is None:
            raise ErroSemantico(posicao, "funcao '%s' nao declarada" % nome)
        if len(argumentos) != aridade:
            raise ErroSemantico(
                posicao, "funcao '%s' espera %d argumento(s), recebeu %d"
                % (nome, aridade, len(argumentos))
            )
        for argumento in argumentos:
            verifica_exp(argumento, tabela, locais)
    elif no[0] == "opbin":
        verifica_exp(no[2], tabela, locais)
        verifica_exp(no[3], tabela, locais)


def verifica_comandos(comandos, tabela, locais):
    """Verifica todos os blocos sem executar as condicoes ou criar variaveis."""
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, posicao, _ = no
            tabela.verifica_variavel(nome, posicao, locais)
            verifica_exp(exp, tabela, locais)
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            verifica_exp(condicao, tabela, locais)
            verifica_comandos(comandos_entao, tabela, locais)
            verifica_comandos(comandos_senao, tabela, locais)
        elif no[0] == "while":
            _, condicao, corpo = no
            verifica_exp(condicao, tabela, locais)
            verifica_comandos(corpo, tabela, locais)


def verifica_funcao(no, tabela):
    _, nome, posicao, parametros, declaracoes, comandos, resultado = no
    if nome == "print" or nome in tabela.globais or nome in tabela.funcoes:
        raise ErroSemantico(posicao, "nome global '%s' ja declarado" % nome)
    tabela.funcoes[nome] = len(parametros)

    locais = set()
    for _, parametro, posicao in parametros:
        if parametro in locais:
            raise ErroSemantico(posicao, "parametro '%s' repetido" % parametro)
        locais.add(parametro)
    for _, local, exp, _, _ in declaracoes:
        verifica_exp(exp, tabela, locais)
        locais.add(local)
    verifica_comandos(comandos, tabela, locais)
    verifica_exp(resultado, tabela, locais)


def verifica_programa(programa):
    """Verifica declaracoes na ordem, todos os comandos e a expressao final."""
    _, declaracoes, comandos, exp_final, _ = programa
    tabela = TabelaSimbolos()
    locais = set()
    for no in declaracoes:
        if no[0] == "fun":
            verifica_funcao(no, tabela)
        else:
            _, nome, exp, _, posicao = no
            if nome in tabela.funcoes:
                raise ErroSemantico(posicao, "nome global '%s' ja declarado" % nome)
            verifica_exp(exp, tabela, locais)
            tabela.globais.add(nome)
    verifica_comandos(comandos, tabela, locais)
    verifica_exp(exp_final, tabela, locais)


# -------------------------------- Interpretador ------------------------------ #


def avaliar(no, ambiente, funcoes):
    if no[0] == "const":
        return no[1]

    if no[0] == "var":
        return ambiente[no[1]]

    if no[0] == "chamada":
        _, nome, _, argumentos = no
        valores = [avaliar(arg, ambiente, funcoes) for arg in reversed(argumentos)]
        if nome == "print":
            print(valores[0])
            return valores[0]
        _, _, _, parametros, declaracoes, comandos, resultado = funcoes[nome]
        locais = dict(zip((tok[1] for tok in parametros), reversed(valores)))
        escopo = ChainMap(locais, ambiente.maps[-1])
        for _, local, exp, _, _ in declaracoes:
            locais[local] = avaliar(exp, escopo, funcoes)
        executar_comandos(comandos, escopo, funcoes)
        return avaliar(resultado, escopo, funcoes)

    _, op, esq, dir_ = no
    b = avaliar(dir_, ambiente, funcoes)
    a = avaliar(esq, ambiente, funcoes)

    if op == "+":
        valor = a + b
    elif op == "-":
        valor = a - b
    elif op == "*":
        valor = a * b
    elif op in ("/", "%"):
        if b == 0:
            raise ErroExecucao("divisao por zero")
        q = a // b
        if a % b != 0 and (a < 0) != (b < 0):
            q += 1
        valor = q if op == "/" else a - q * b
    elif op == "<":
        valor = int(a < b)
    elif op == ">":
        valor = int(a > b)
    elif op == "==":
        valor = int(a == b)

    return valor


def executar_comandos(comandos, ambiente, funcoes):
    """Executa os comandos em ordem, alterando o ambiente das variaveis."""
    for no in comandos:
        if no[0] == "atrib":
            _, nome, exp, _, _ = no
            locais, globais = ambiente.maps
            destino = locais if nome in locais else globais
            destino[nome] = avaliar(exp, ambiente, funcoes)
        elif no[0] == "if":
            _, condicao, comandos_entao, comandos_senao = no
            if avaliar(condicao, ambiente, funcoes) != 0:
                executar_comandos(comandos_entao, ambiente, funcoes)
            else:
                executar_comandos(comandos_senao, ambiente, funcoes)
        elif no[0] == "while":
            _, condicao, corpo = no
            while avaliar(condicao, ambiente, funcoes) != 0:
                executar_comandos(corpo, ambiente, funcoes)


def avaliar_programa(programa):
    _, declaracoes, comandos, exp_final, _ = programa
    globais = {}
    ambiente = ChainMap({}, globais)
    funcoes = {}
    for no in declaracoes:
        if no[0] == "fun":
            funcoes[no[1]] = no
        else:
            _, nome, exp, _, _ = no
            globais[nome] = avaliar(exp, ambiente, funcoes)
    executar_comandos(comandos, ambiente, funcoes)
    return avaliar(exp_final, ambiente, funcoes)


# ----------------------------- Geracao de codigo ----------------------------- #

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


# ------------------------------------ main ----------------------------------- #


def main():
    if len(sys.argv) not in (2, 3):
        print("uso: python3 ev.py <arquivo.fun> [saida.s | - | --interpretar]", file=sys.stderr)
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
