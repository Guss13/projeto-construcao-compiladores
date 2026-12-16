var x;

fun conta(n) {
    var total;
    if n {
        if n > 2 {
            total += 3;
        } else {
            total++;
        }
    }
    return total + x;
}

main {
    if 0 {
        x = 99;
    }
    return (conta(3) + conta(1)) * 10 + conta(0);
}
