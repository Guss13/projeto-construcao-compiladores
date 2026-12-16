from collections import ChainMap


class ErroExecucao(Exception):
    def __init__(self, mensagem):
        self.mensagem = mensagem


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
