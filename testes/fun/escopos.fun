var x = 4;
var y = 2;
var total = 0;

fun xglobal() {
    return x;
}

fun calcula(y) {
    var x = x + y;
    var x = x + 1;
    y = y + 3;
    total = xglobal() + x;
    return x + y;
}

var parcial = calcula(5);

main {
    return parcial + total + x * y + calcula(1);
}
