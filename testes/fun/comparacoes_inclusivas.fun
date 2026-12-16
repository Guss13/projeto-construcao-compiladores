var chamadas;

fun marca(x) {
    chamadas++;
    return x;
}

var iguais = marca(-2) <= marca(-2);
var maior = marca(3) >= marca(2);
var menor = -3 >= -2;

main {
    return chamadas * 1000 + iguais * 100 + maior * 10 + menor;
}
