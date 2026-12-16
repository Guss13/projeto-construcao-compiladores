var chamadas;
var minimo = -9223372036854775807 - 1;
var resultado;

fun valor(n) {
    chamadas += 1;
    return n;
}

main {
    if valor(17 % 5) != valor(3) && 1 + 17 % 5 * 2 == 5 {
        if -17 % 5 == -2 && 17 % -5 == 2 && -17 % -5 == -2 {
            if minimo % -1 == 0 && (2 != 2) == 0 && chamadas == 2 {
                resultado = 42;
            }
        }
    }
    return resultado;
}
