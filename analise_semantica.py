class ErroSemantico(Exception):
    def __init__(self, posicao, mensagem):
        self.posicao = posicao
        self.mensagem = mensagem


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
