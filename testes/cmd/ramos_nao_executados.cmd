x = 1;
{
    if 0 {
        x = 1 / 0;
    } else {
        x = x + 1;
    }
    if 1 {
        x = x + 1;
    } else {
        x = 9223372036854775807 + 1;
    }
    while 0 {
        x = 1 / 0;
    }
    return x;
}
