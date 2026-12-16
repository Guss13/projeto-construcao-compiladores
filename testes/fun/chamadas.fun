var ordem = 0;
var resultado = 0;

fun sair(x) {
    ordem = ordem * 10 + x;
    return x;
}

fun junta(a, b, c, d, e, f, g) {
    return a + b + c + d + e + f + g;
}

fun buffer() {
    return junta(sair(1), 2, sair(3), 4, 5, 6, sair(7));
}

main {
    resultado = buffer();
    return ordem + resultado + sair(8);
}
