// +build ignore
# comentario acima para evitar que o arquivo seja processado por go build

  #
  # funcoes de apoio para o codigo compilado
  #

imprime_num:
  xor %r9, %r9            # rcx indice, r9 contagem
  mov $20, %rcx
  movb $10, buffer(%rcx)  # \n no final da string
  dec %rcx
  inc %r9

  mov $10, %r8
  or %rax, %rax
  jz printzero_L0
  jl mark_neg
  mov $0, %r10            # r10 flag p/ negativo
  jmp loop_L0

mark_neg:
  mov $1, %r10
  neg %rax

loop_L0:
  xor %rdx, %rdx          # magnitude sem sinal, inclusive para -2^63
  div %r8
  addb $0x30, %dl
  movb %dl, buffer(%rcx)
  dec %rcx
  inc %r9
  or %rax, %rax
  jnz loop_L0
  test %r10, %r10
  jz print_L0
  movb $45, buffer(%rcx)
  dec %rcx
  inc %r9                # inclui o sinal no tamanho da string
  jmp print_L0

printzero_L0:
  movb $0x30, buffer(%rcx)
  dec %rcx
  inc %r9

print_L0:
  mov $1, %rax            # sys_write
  mov $1, %rdi            # stdout
  mov $buffer, %rsi       # dados
  inc %rcx
  add %rcx, %rsi
  mov %r9, %rdx           # tamanho
  syscall
  ret

# Primitiva Fun: o argumento permanece na pilha enquanto imprime_num roda.
.Lfun_print:
  mov 8(%rsp), %rax
  call imprime_num
  mov 8(%rsp), %rax
  ret

sair:
  mov $60, %rax     # sys_exit
  xor %rdi, %rdi    # codigo de saida (0)
  syscall

erro_div_zero:
  mov $1, %rax                    # sys_write
  mov $2, %rdi                    # stderr
  mov $mensagem_div_zero, %rsi     # dados
  mov $tamanho_div_zero, %rdx      # tamanho
  syscall
  mov $60, %rax                   # sys_exit
  mov $1, %rdi                    # codigo de saida (1)
  syscall


erro_overflow:
  mov $1, %rax                    # sys_write
  mov $2, %rdi                    # stderr
  mov $mensagem_overflow, %rsi     # dados
  mov $tamanho_overflow, %rdx      # tamanho
  syscall
  mov $60, %rax                   # sys_exit
  mov $1, %rdi                    # codigo de saida (1)
  syscall


  .section .bss
  .lcomm buffer, 21

  .section .rodata
mensagem_div_zero:
  .ascii "Erro em tempo de execucao: divisao por zero\n"
  .set tamanho_div_zero, . - mensagem_div_zero

mensagem_overflow:
  .ascii "Erro em tempo de execucao: overflow de inteiros de 64 bits\n"
  .set tamanho_overflow, . - mensagem_overflow

  .section .note.GNU-stack,"",@progbits
