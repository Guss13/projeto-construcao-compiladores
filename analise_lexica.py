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
