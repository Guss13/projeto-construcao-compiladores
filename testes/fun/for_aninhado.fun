fun soma() {
    var i;
    var j;
    var total;
    for (i = 0; i < 3; i++) {
        for (j = 2; j >= 1; j--) {
            if i > 0 {
                total += i * j;
            }
        }
    }
    for (i = 10; i < 0; i += 1) {
        total = 999;
    }
    return total * 10 + i;
}

main {
    return soma();
}
