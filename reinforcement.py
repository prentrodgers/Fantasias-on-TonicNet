import numpy as np
import random

# Assume atu.load_chorale_in_cents returns:
#   _,_, chorale, root, mode, keys = atu.load_chorale_in_cents(version, numpy_dir)
#   chorale:  A numpy array of chord tones in cents
#   root:     The root of the chorale in cents
#   mode:     The mode of the chorale (major, minor, etc.)
#   keys:     A list of the keys used in the chorale



def calculate_interval_ratios(chorale, root):
    """
    Calculates the ratios of the six intervals (perfect 4ths, perfect 5ths, major 3rds,
    minor 3rds, major 6ths, minor 6ths) in each chord.

    Args:
        chorale: A numpy array of chord tones in cents.
        root: The root of the chorale in cents.

    Returns:
        A dictionary where keys are the chord tones and values are the ratios
        of the intervals relative to the root.
    """
    ratios = {}
    for i, tone in enumerate(chorale):
        for j, other_tone in enumerate(chorale):
            if i != j:
                interval = abs(tone - other_tone)
                ratio = interval / abs(tone - root)
                ratios[tone] = ratio
    return ratios



def calculate_total_ratio(ratios):
    """
    Calculates the size of the numerator and denominator of the ratios
    of the six intervals in every chord in the chorale.

    Args:
        ratios: A dictionary of intervals in cents

    Returns:
        A tuple of the numerator and denominator
    """

    numerator = 0
    denominator = 1
    for key in ratios:
        numerator += ratios[key]
        denominator += 1
    return numerator, denominator



def reinforce_tuning(ratios, root, mode, learning_rate=0.1, exploration_rate=0.1):
    """
    Uses reinforcement learning to adjust the root note to minimize the
    size of the numerator and denominator of the ratios of the six intervals.

    Args:
        ratios: A dictionary of intervals in cents.
        root: The current root note in cents.
        mode: The current mode (major, minor, etc.)
        learning_rate: The learning rate for adjusting the root.
        exploration_rate: The probability of exploring a new root.

    Returns:
        The new root note in cents.
    """

    new_root = root
    if random.random() < exploration_rate:
        # Explore:  Choose a new root randomly
        new_root = random.uniform(root - 100, root + 100) #Explore a small range
    else:
        # Exploit:  Move the root slightly towards a better value
        best_root = root
        best_ratio = float('inf') # Start with a high value

        for i in range(10): #Test different values
            temp_root = root + (random.gauss(0, 10))
            temp_ratios = calculate_interval_ratios(chorale, temp_root)
            total_ratio = calculate_total_ratio(temp_ratios)
            if total_ratio < best_ratio:
                best_ratio = total_ratio
                best_root = temp_root

        new_root = best_root

    return new_root


# Example Usage (assuming you've loaded the chorale):
# _ , _ , chorale, root, mode, keys = atu.load_chorale_in_cents(version, numpy_dir)

# Replace these with your actual data!
# Generate some dummy data for testing:
import numpy as np
np.random.seed(42) # for reproducibility
version = "1.0"
numpy_dir = "temp_data"

# Create dummy chorale data (replace with your actual data!)
chorale = np.random.randint(60, 120, size=(8, 6))  # 8 chords, 6 tones per chord
root = np.random.randint(60, 120)
mode = "major"
keys = []  # Empty list for keys

# Now we have the data:
# _ ,_ , chorale, root, mode, keys = atu.load_chorale_in_cents(version, numpy_dir)

# Initialize the reinforcement learning process
# Set the initial root to the root of the chorale
root = chorale[0,0] # Initial root based on the first chord

# Run the reinforcement learning algorithm for a certain number of steps
num_steps = 100
for i in range(num_steps):
    root = reinforce_tuning(calculate_interval_ratios(chorale, root), root)
    print(f"Step {i+1}: Root = {root:.2f}")