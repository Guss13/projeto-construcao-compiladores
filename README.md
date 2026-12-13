# Fun — Funções (Atividade 09)

Compilador em Python 3 para Fun, com interpretador e geração de assembly para
Linux x86-64. O compilador roda diretamente, sem instalação de dependências ou
etapa de compilação.

## Grupo

- GUSTAVO CAMINHA DA SILVA JUNIOR — 20210114817
- JOAO VITOR CARDOSO BELTRAO — 20220006134
- MATEUS LIMA CAVALCANTI DE ALBUQUERQUE — 20230147243
- PEDRO HENRIQUE CHAGAS VIEIRA MENDES — 20210026429

## Linguagem

Declare globais com `var` e funções com `fun` antes do bloco `main`.
Cada função pode receber zero ou mais parâmetros e declarar variáveis locais
no início do corpo. O corpo termina em `return expressão;`, como o de `main`.

```text
var base = 40;

fun soma(a, b) {
    var resultado = a + b;
    return resultado;
}

main {
    return soma(base, 2);
}
```

Parâmetros são passados por valor. Parâmetros e locais têm precedência sobre
globais ao ler ou atribuir variáveis. Chamadas buscam funções no escopo global.
As declarações entram em escopo na ordem do fonte. Uma função pode chamar a
si própria e funções já declaradas. Globais e locais podem ser redeclaradas,
reutilizando o valor anterior no inicializador. Nomes de parâmetros e nomes
globais de funções precisam ser únicos em seus respectivos escopos.

Os dois modos avaliam argumentos do último ao primeiro e operandos binários
da direita para a esquerda. No assembly, cada chamada reserva seu espaço na
pilha, usa `RBP` para acessar parâmetros e locais e devolve o resultado em
`RAX`. O chamador remove os argumentos após o retorno. Os nomes `buffer` e
`sair` recebem prefixos no assembly quando usados no fonte, para evitar
colisões com as rotinas de apoio.

A sintaxe Cmd da atividade 8 continua disponível para seus programas. Em Fun,
as comparações mantêm a precedência e a associação de Cmd, com um operando
obrigatório após cada operador. Listas de parâmetros e argumentos rejeitam
vírgula final.

## Execução

Na raiz do repositório, use `--interpretar` para exibir tokens, árvore
sintática e resultado. O exemplo abaixo produz `Valor: 89`.

```sh
python3 ev.py testes/fun/fibonacci.fun --interpretar
```

Para gerar assembly, montar e executar no Linux x86-64, use GNU `as` e `ld`.
Execute a montagem na raiz para que o montador encontre `runtime.s`.

```sh
python3 ev.py testes/fun/fibonacci.fun programa.s
as --64 -o programa.o programa.s
ld -o programa programa.o
./programa
```

O binário imprime `89`. Com `-` no lugar de `programa.s`, o compilador
imprime o assembly na saída padrão. Sem o segundo argumento, grava um
arquivo `.s` ao lado do fonte. O interpretador usa inteiros de precisão
arbitrária. O assembly usa inteiros com sinal de 64 bits e detecta overflow
e divisão por zero.

## Testes

```sh
python3 run_testes.py
python3 run_testes.py --assembly
```

A suíte executa os testes de Fun em `testes/fun/` e os de Cmd em
`testes/cmd/`. Cobre recursão direta, chamadas aninhadas, escopo local,
alteração de globais, funções com e sem argumentos e erros de sintaxe e
semântica. A opção `--assembly` exige Linux x86-64 com `as` e `ld` e
verifica o resultado dos binários.

## Uso de LLMs

Nas atividades 04, 05 e 07, o grupo usou Claude e/ou Codex conforme as
declarações anteriores. Na atividade 08, o Codex auxiliou na implementação
de Cmd, nos testes e na documentação. Na atividade 09, o Codex auxiliou na
leitura do enunciado, na implementação de Fun, nos testes com o interpretador
e o assembly e na atualização desta documentação.
