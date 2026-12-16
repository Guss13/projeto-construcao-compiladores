import os
import sys

from analise_lexica import ErroLexico, tokenizar
from analise_semantica import ErroSemantico, verifica_programa
from analise_sintatica import ErroSintatico, parsear
from geracao_codigo import ErroGeracao, gerar_programa
from impressao import imprime_arvore, imprime_tokens
from interpretador import ErroExecucao, avaliar_programa


def main():
    if len(sys.argv) not in (2, 3):
        print("uso: python3 main.py <arquivo.fun> [saida.s | - | --interpretar]", file=sys.stderr)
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
