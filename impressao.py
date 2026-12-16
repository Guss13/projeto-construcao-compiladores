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


def imprime_tokens(tokens):
    print("Tokens:")
    for tipo, lexema, posicao in tokens:
        print('  <%s, "%s", %d>' % (NOME_TIPO[tipo], lexema, posicao))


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
