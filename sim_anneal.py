# This came from here: https://gist.github.com/mandalbiswadip/59dfdd5d1138a6d83e0f6c3b52a46920
# Basic implementation of Simulated Annealing in Tensorflow
# Algorithms like gradient descent can get stuck in a local minima depending on the initial guess
# But simulated Annealing helps reaching the global meaning irrespective of the initial guess.
# The current implementation is for Himmelblau Function
# Just change the function if you want to optimize anything else

from __future__ import print_function
from __future__ import unicode_literals

import tensorflow as tf

# Constants
INITIAL_TEMPERATURE = 200
MINIMUM_TEMPERATURE = 10  # stopping criterion(one of the criterion)
EPSILON = 0.01  # stop when difference between x less than EPSILON (and temp less than MINIMUM_TEMPERATURE)
TEMP_REDUCTION_FACTOR = 2  # temperature reduces by this factor
NO_OF_ITERATION = 10  # no of iteration per temperature
RANGE = (-10, 10)  # where to look for solution


# define function to optimize
def f(x):
    # y = 4 * x ** 4 - 3 * x ** 3 - 3 * x ** 2
    y = (x[0] ** 2 + x[1] - 11) ** 2 + (x[0] + x[1] ** 2 - 7) ** 2  # Himmelblau Function
    return y


# iteration variables
iteration_counter = 0
xt = tf.Variable([10., 10.])  # initial guess

temperature = INITIAL_TEMPERATURE

while True:
    xt_1 = tf.random.normal(
        shape=xt.shape, mean=xt,
        stddev=(RANGE[1] - RANGE[0]) / 6.,
        dtype=tf.dtypes.float32, seed=None
    )  # randomly choose from normal distribution of mean of xt(neighbourhood of xt) and standard deviation 20/6

    Et = f(xt)  # objective at xt
    Et_1 = f(xt_1)  # objective value at guessed solution

    delta_x = tf.norm(xt_1 - xt)  # |xt - xt_1|     # norm
    delta_E = Et_1 - Et  # difference in objective

#     print("=====================================\n\n")
#     print("Counter: {}".format(iteration_counter))
#     print("Temperature: {}".format(temperature))
#     print("Difference: {}".format(xt_1 - xt))
#     print("X value: {}".format(xt))
#     print("Guessed X value: {}".format(xt_1))
#     print("Function value: {}".format(Et_1))
#     print(delta_x)
    print('.',end='')

    if delta_E <= 0:
        xt = xt_1  # accept solution is objective decreased
    else:
        # if the energy increased
        # pick from uniform distribution from (0,1)
        u = tf.random.uniform(
            shape=[],
            minval=0,
            maxval=1
        )


        def probability(delta, temp):  # ignoring the boltzmann's constant
            return tf.math.exp(-delta / temp)


        if u <= probability(delta_E, temp=temperature):  # if probability greater than u
            xt = xt_1  # if probability is good(which means delta E is low and temperature is high)
            if delta_x.numpy() < EPSILON and temperature < MINIMUM_TEMPERATURE:
                break
            else:
                if iteration_counter % NO_OF_ITERATION == 0:
                    temperature = temperature / TEMP_REDUCTION_FACTOR

    iteration_counter += 1

print("Minima found at: {}".format(xt))
print("Value of function at Minima: {}".format(f(xt)))

# SOLUTION FOR HIMMELBLAU FUNCTION
# Counter: 313616
# Temperature: 0.048828125
# Difference: [-0.00349092 -0.00102925]
# X value: [ 3.568818  -1.8162793]
# Guessed X value: [ 3.5653272 -1.8173085]
# Function value: 0.02862376905977726
# tf.Tensor(0.003639494, shape=(), dtype=float32)
# Minima found at: [ 3.5653272 -1.8173085]
# Value of function at Minima: 0.02862376905977726