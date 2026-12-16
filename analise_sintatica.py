import sys

from analise_lexica import ATRIBUICOES_COMPOSTAS, ATUALIZACOES, COMPARACOES_FUN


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


class ErroSintatico(Exception):
    def __init__(self, posicao, mensagem):
        self.posicao = posicao
        self.mensagem = mensagem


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
