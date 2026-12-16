var chamadas;

fun marca(x) {
    chamadas++;
    return x;
}

var a = 0 && marca(9);
var b = -2 || marca(0);
var c = !0 || 1 && 0;
var d = !-7;

main {
    return chamadas * 1000 + a * 100 + b * 10 + c + d;
}
