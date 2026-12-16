# Fun — Projeto final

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

## Extensões

O projeto final acrescenta três recursos a Fun:

- `a != b` retorna `1` quando os valores são diferentes e `0` quando são iguais.
  Tem a mesma precedência das demais comparações.
- `a % b` calcula o resto da divisão inteira, com a mesma precedência de
  `*` e `/`. O quociente é truncado em direção a zero, então `-17 % 5`
  devolve `-2`. Um divisor zero provoca erro de execução.
- `print(x)` imprime um inteiro por linha e devolve o próprio valor.
  Use a chamada em uma expressão, como `x = print(x);` ou
  `return print(42);`. O nome `print` é reservado para a função primitiva.

### Extensões da atividade 10

O parser converte as extensões em atribuições, expressões, condicionais e
laços já suportados pelo interpretador e pelo gerador de assembly.

- `x += E`, `x -= E`, `x *= E` e `x /= E` usam o valor da expressão inteira.
- `x++` e `x--` são comandos e também podem aparecer no cabeçalho de um `for`.
- `var x;` inicializa `x` com zero. Um `if` pode omitir o bloco `else`.
- `<=` e `>=` compartilham a precedência de `<`, `>` e `==`. Cada
  comparação avalia seus operandos uma vez.
- `-` unário e `!` têm precedência sobre a aritmética. Depois da aritmética
  vêm as comparações, `&&` e `||`, em ordem decrescente de precedência.
  Zero é falso e qualquer outro inteiro é verdadeiro. Operadores lógicos
  retornam `0` ou `1` e avaliam ambos os lados, da direita para a esquerda.
- `for (I; E; P) { C }` executa `I` uma vez e depois testa `E` antes de cada
  iteração. Após `C`, executa `P`. A inicialização e o passo atualizam
  variáveis já declaradas, e as três partes do cabeçalho são obrigatórias.

A sintaxe Cmd da atividade 8 continua disponível para seus programas.

## Estrutura do compilador

[main.py](main.py) é o ponto de entrada. Ele lê o código-fonte, chama as
etapas de análise e encaminha a árvore sintática para o interpretador ou
para o gerador de assembly, conforme os argumentos da linha de comando.

| Arquivo | Responsabilidade |
| --- | --- |
| [analise_lexica.py](analise_lexica.py) | Converte o texto em tokens com tipo, lexema e posição. |
| [analise_sintatica.py](analise_sintatica.py) | Contém o parser, que monta a árvore sintática a partir dos tokens. |
| [analise_semantica.py](analise_semantica.py) | Verifica declarações, escopos e número de argumentos nas chamadas. |
| [impressao.py](impressao.py) | Formata os tokens e a árvore exibidos com `--interpretar`. |
| [interpretador.py](interpretador.py) | Executa o programa a partir da árvore sintática. |
| [geracao_codigo.py](geracao_codigo.py) | Traduz a árvore sintática em assembly para Linux x86-64. |

O assembly gerado inclui [runtime.s](runtime.s), que fornece rotinas de
impressão, saída do programa e tratamento de erros de execução. O GNU
`as` monta o arquivo `.s` e produz um objeto `.o`. O GNU `ld` faz a
linkedição e produz o executável.

## Execução

Na raiz do repositório, use `--interpretar` para exibir tokens, árvore
sintática e resultado. O exemplo abaixo produz `Valor: 89`.

```sh
python3 main.py testes/fun/fibonacci.fun --interpretar
```

Para gerar assembly, montar e executar no Linux x86-64, use GNU `as` e `ld`.
Execute a montagem na raiz para que o montador encontre `runtime.s`.

```sh
python3 main.py testes/fun/fibonacci.fun programa.s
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

Execute os comandos a partir da raiz do repositório. O
[run_testes.py](run_testes.py) roda os casos de integração de Cmd e Fun em
`testes/cmd/` e `testes/fun/` e carrega todas as suítes da tabela abaixo.

```sh
python3 run_testes.py
```

Em Linux x86-64 com GNU `as` e `ld`, o executor também verifica os
binários. Use `--assembly` para exigir esse ambiente e receber um erro se
ele estiver indisponível.

```sh
python3 run_testes.py --assembly
```

### Rodar uma etapa

Cada suíte pode ser executada diretamente. Por exemplo, para rodar apenas
os testes do parser, use `python3 run_testes_parser.py`.

| Etapa | Comando |
| --- | --- |
| Análise léxica e tokenização | `python3 run_testes_lexica.py` |
| Parser e análise sintática | `python3 run_testes_parser.py` |
| Análise semântica | `python3 run_testes_semantica.py` |
| Formatação de tokens e da árvore | `python3 run_testes_impressao.py` |
| Interpretação | `python3 run_testes_interpretador.py` |
| Geração de assembly e execução de binários | `python3 run_testes_geracao.py` |
| Interface de linha de comando | `python3 run_testes_interface.py` |

Na execução direta da suíte de geração, os testes que montam e executam
binários são pulados quando o ambiente de assembly está indisponível.
[apoio_testes.py](apoio_testes.py) reúne as funções compartilhadas pelas
suítes, como carregar exemplos do enunciado e preparar o código-fonte
para análise ou geração de assembly.

## Uso de LLMs

Nas atividades 04, 05 e 07, o grupo usou Claude e/ou Codex conforme as
declarações anteriores. Na atividade 08, o Codex auxiliou na implementação
de Cmd, nos testes e na documentação. Na atividade 09, o Codex auxiliou na
leitura do enunciado, na implementação de Fun, nos testes com o interpretador
e o assembly e na atualização desta documentação.
Na atividade 10, o Codex auxiliou na leitura do enunciado, na implementação
das transformações sintáticas, na criação e execução dos testes e na atualização
da documentação.
No projeto final, o Codex auxiliou na implementação de `!=`, `%` e
`print(x)`, nos testes e na documentação.
