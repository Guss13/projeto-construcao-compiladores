i = 0;
j = 0;
soma = 0;
{
    while i < 3 {
        j = 0;
        while j < 2 {
            if i == 1 {
                soma = soma + 10;
            } else {
                soma = soma + 1;
            }
            j = j + 1;
        }
        i = i + 1;
    }
    return soma;
}
