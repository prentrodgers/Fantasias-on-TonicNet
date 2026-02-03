# Assisted by watsonx Code Assistant 
from decimal import Decimal, getcontext
import math

def fibonacci(n):
    fib_sequence = [Decimal(0), Decimal(1)]
    for _ in range(2, n):
        fib_sequence.append(fib_sequence[-1] + fib_sequence[-2])
    return fib_sequence

def print_fibonacci_scientific(n):
    getcontext().prec = 28  # Set precision to 28 digits
    fib_sequence = fibonacci(n)
    for num in fib_sequence:
        if num > Decimal(1.7976931348623157e+308):  # Python's maximum floating point number
            print(f"{num:e}")
        else:
            print(f"{num:f}")

print_fibonacci_scientific(10000)
