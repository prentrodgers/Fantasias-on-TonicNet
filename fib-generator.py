def fib():
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b


if __name__ == '__main__':
    fib_gen = fib()
    next(fib_gen)
    print('Press enter to get the next element in the Fibonacci sequence:')

    while True:
        input()
        print(next(fib_gen))
        