def add_numbers(a: float, b: float) -> float:
    if (
        not isinstance(a, (int, float))
        or not isinstance(b, (int, float))
        or isinstance(a, bool)
        or isinstance(b, bool)
    ):
        raise TypeError("a and b must be a number")
    return float(a + b)
