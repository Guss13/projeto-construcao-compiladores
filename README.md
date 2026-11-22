# Cmd — Comandos (Atividade 08)

Compilador em Python para Cmd, com análise léxica, sintática e semântica,
interpretador e geração de assembly x86-64 para Linux. Evolui a linguagem EV da
Atividade 07, mantendo o script `ev.py`. Requer Python 3, sem dependências
externas; o compilador é executado diretamente, sem etapa de compilação.

## Grupo

- GUSTAVO CAMINHA DA SILVA JUNIOR — 20210114817
- JOAO VITOR CARDOSO BELTRAO — 20220006134
- MATEUS LIMA CAVALCANTI DE ALBUQUERQUE — 20230147243
- PEDRO HENRIQUE CHAGAS VIEIRA MENDES — 20210026429

## Linguagem

A sintaxe segue Cmd do [enunciado](CC-Atividade08_x86_linux.md), sem as extensões
opcionais da seção 7:

```text
<programa> ::= <decl>* '{' <cmd>* 'return' <exp> ';' '}'
<decl>     ::= <id> '=' <exp> ';'
<cmd>      ::= <if> | <while> | <atrib>
<if>       ::= 'if' <exp> '{' <cmd>* '}' 'else' '{' <cmd>* '}'
<while>    ::= 'while' <exp> '{' <cmd>* '}'
<atrib>    ::= <id> '=' <exp> ';'
<exp>      ::= <exp_a> (('<' | '>' | '==') <exp_a>)*
<exp_a>    ::= <exp_m> (('+' | '-') <exp_m>)*
<exp_m>    ::= <prim> (('*' | '/') <prim>)*
<prim>     ::= <num> | <id> | '(' <exp> ')'
<id>       ::= <letra><letra_digito>*
<num>      ::= <digito><digito>*
```

Declarações ficam antes do corpo. Atribuições alteram somente variáveis já
declaradas. Usar uma variável não declarada é erro, inclusive em blocos que não
seriam executados. Redeclarações antes do corpo são permitidas, como em EV:
o inicializador pode usar o valor anterior e a variável reutiliza seu espaço.

O `if` exige `else`; as chaves são obrigatórias e os blocos podem estar vazios.
O único `return` fica no final do corpo principal. Zero representa falso e qualquer
inteiro diferente de zero representa verdadeiro. Comparações produzem `0` ou `1`,
têm precedência menor que a aritmética e associam à esquerda: `a < b < c` equivale
a `(a < b) < c`. A produção de comparação acima resolve o `*` adicional presente
no enunciado, exigindo um operando após cada operador.

Identificadores usam letras ASCII e dígitos, começam por letra e distinguem
maiúsculas de minúsculas. `if`, `else`, `while` e `return` são reservadas.
Não há menos unário: um negativo pode ser escrito como `0 - 1`.

## Execução

Na raiz do projeto, para obter tokens, árvore em notação prefixada e valor:

```sh
python3 ev.py testes/cmd/soma.cmd --interpretar
```

O exemplo termina com `Valor: 45`. Para gerar assembly, montar, ligar e executar,
use Linux x86-64 com GNU `as` e `ld` (no Windows, pode usar Ubuntu via WSL):

```sh
python3 ev.py testes/cmd/soma.cmd programa.s
as --64 -o programa.o programa.s
ld -o programa programa.o
./programa
```

A saída do binário é `45`. Execute a montagem na raiz para localizar `runtime.s`.
Sem o segundo argumento, o compilador salva `testes/cmd/soma.s`; com `-`, imprime
somente assembly em stdout. A entrada não pode ser usada como arquivo de saída.
Erros são enviados a stderr com código 1; erros léxicos, sintáticos e semânticos
incluem a posição no arquivo.

## Limites numéricos

O interpretador usa inteiros Python, sem o limite de 64 bits do assembly. Na
compilação, literais devem estar entre `0` e `9223372036854775807`, mesmo em ramos
não executados. Valores negativos são obtidos por expressões. O assembly usa
inteiros com sinal entre `-9223372036854775808` e `9223372036854775807`.

Overflow em soma, subtração, multiplicação ou divisão (`-2^63 / -1`) e divisão por
zero são detectados durante a execução do binário, com mensagem em stderr e
código 1. Ramos não executados não provocam esses erros aritméticos. A divisão
inteira trunca em direção a zero. A compilação percorre a árvore sem executar
o programa, inclusive quando ele contém um laço infinito.

## Testes

```sh
python3 run_testes.py
python3 run_testes.py --assembly
```

A suíte verifica 58 programas em `testes/cmd/`, o modelo de assembly, programas
longos e 44 testes unitários. Inclui delta (`8`), soma (`45`), resto (`2`), MDC
(`6`), comandos aninhados, comparações e erros. Em Linux x86-64 com `as` e `ld`,
também monta e executa os binários; sem essas ferramentas, informa a etapa não
verificada. `--assembly` exige essa etapa e falha se o ambiente não a suporta.
Dois testes geram 180 casos adicionais com semente fixa, comparando resultados
calculados em Python, o interpretador e o assembly. Os subprocessos têm timeout
de 10 segundos.

Validação realizada no Ubuntu via WSL: suíte completa com `--assembly` aprovada
e comportamento sem ferramentas de assembly conferido. As 30 fontes `.ev` em
`testes/` foram preservadas como referência; a sintaxe antiga não é aceita.

## Uso de LLMs

As atividades 04 e 05 tiveram auxílio de Claude e Codex, conforme as declarações
anteriores. Na Atividade 07, Claude auxiliou na adaptação para EV, nos testes e
na documentação. Na Atividade 08, Codex auxiliou na análise do enunciado,
planejamento das tarefas, implementação de Cmd, criação e execução dos testes
e atualização da documentação.
