fun fib(n) {
    var resultado = 1;
    if n > 1 {
        resultado = fib(n - 1) + fib(n - 2);
    } else {}
    return resultado;
}

main {
    return fib(10);
}
