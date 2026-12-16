import os

import analise_lexica
import analise_semantica
import analise_sintatica
import geracao_codigo


DIR = os.path.dirname(os.path.abspath(__file__))


def analisa(texto):
    return analise_sintatica.parsear(analise_lexica.tokenizar(texto))


def compila(texto):
    programa = analisa(texto)
    analise_semantica.verifica_programa(programa)
    return geracao_codigo.gerar_programa(programa)


def exemplos_enunciado():
    pasta = os.path.join(DIR, "testes", "cmd")
    exemplos = []
    for nome in ("minimo", "delta", "soma", "resto", "mdc"):
        with open(os.path.join(pasta, nome + ".cmd"), encoding="utf-8") as arquivo:
            exemplos.append(arquivo.read())
    return exemplos
