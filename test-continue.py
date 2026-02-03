# write a python program to demonstrate the use of the 'continue' statement in a loop.
def demonstrate_continue():
    print("Demonstrating the 'continue' statement in a loop:")
    for i in range(1, 11):
        if i % 2 == 0:
            continue  # Skip even numbers
        print(i)  # This will only print odd numbers
        
if __name__ == "__main__":
      demonstrate_continue()
      
      