import random
import numpy as np

# Define the objective function
def objective(x):
    return -np.exp(-(x[0] ** 2 + x[1] ** 2)) * (np.cos(2 * np.pi * x[0]) + np.cos(2 * np.pi * x[1])) + 1

# Define the initial guess and temperature
x = [0, 0]
temperature = 1000
switch = 0

# Set the number of iterations for simulated annealing
iterations = 1000

# Perform simulated annealing
for iter in range(iterations):
    # Generate a random neighbor solution
    x_neighbor = [x[0] + random.uniform(-1, 1), x[1] + random.uniform(-1, 1)]

    # Calculate the difference in function values
    delta_f = objective(x_neighbor) - objective(x)

    # Check if the neighbor solution is better than the current solution
    
    random_value = random.random()
    print(f'{delta_f = }, {random_value = }, {temperature = }, np(): {np.exp(-delta_f / temperature)}, {random_value < np.exp(-delta_f / temperature)}')
    if delta_f < 0 or random_value < np.exp(-delta_f / temperature):
        switch += 1
        x = x_neighbor

    # Cool down the temperature
    temperature *= 0.99

# Print the optimized solution and function value at the optimized solution
print("Optimized solution:", x)
print(f'{switch = }, {temperature = }, {iter = }')
print("Function value at the optimized solution:", objective(x))