# EV - Expressões com Variáveis (Atividade 07)

Compilador em Python para a linguagem EV, com análise léxica, sintática, semântica
(verificação de variáveis com tabela de símbolos) e geração de assembly x86-64 para Linux.
Requer Python 3; o compilador não precisa ser compilado.

## Grupo

GUSTAVO CAMINHA DA SILVA JUNIOR - 20210114817
JOAO VITOR CARDOSO BELTRAO - 20220006134
MATEUS LIMA CAVALCANTI DE ALBUQUERQUE - 20230147243
PEDRO HENRIQUE CHAGAS VIEIRA MENDES - 20210026429

## Sintaxe

Foi usada a sintaxe original da linguagem EV, sem variações:

```
<programa> ::= <decl>* '=' <exp>
<decl>     ::= <ident> '=' <exp> ';'
<exp>      ::= <exp_m> (('+' | '-') <exp_m>)*
<exp_m>    ::= <prim> (('*' | '/') <prim>)*
<prim>     ::= <num> | <ident> | '(' <exp> ')'
<ident>    ::= <letra><letra_digito>*
<num>      ::= <digito><digito>*
```

Usar uma variável antes de sua declaração é erro semântico. Uma variável pode ser
declarada novamente; a nova declaração substitui o valor anterior.

## Como compilar um programa EV

Na pasta do projeto (Linux x86-64 com `as` e `ld`):

```sh
python3 ev.py testes/t2_exemplo_pdf.ev programa.s
as --64 -o programa.o programa.s
ld -o programa programa.o
./programa
```

O resultado desse exemplo é `60467`. Sem o segundo argumento, o assembly é salvo
junto da entrada, trocando `.ev` por `.s`; com `-`, é impresso na saída padrão.
Erros léxicos, sintáticos e semânticos são exibidos com a posição no arquivo e
encerram o compilador com código 1.

## Tokens, árvore e valor

```sh
python3 ev.py testes/t2_exemplo_pdf.ev --interpretar
```

Imprime a sequência de tokens, a árvore sintática em notação prefixada e o valor
do programa calculado em Python.

## Testes

```sh
python3 run_testes.py
```

Executa os programas de `testes/` no interpretador e no compilador. Em Linux x86-64
com `as` e `ld`, também monta e executa o assembly e compara a saída com o valor
esperado (`python3 run_testes.py --assembly` torna essa etapa obrigatória).
Os testes `t*.ev` usam variáveis de formas válidas; os `erro_semantico_*.ev`
mostram a detecção de variáveis não declaradas; os demais cobrem erros léxicos,
sintáticos, divisão por zero e overflow de 64 bits.

## Uso de LLMs

As atividades 04 e 05 foram desenvolvidas com auxílio de Claude e Codex, conforme
as declarações anteriores. Na Atividade 07, Claude auxiliou na adaptação do
compilador para a linguagem EV, nos testes e nesta documentação.
