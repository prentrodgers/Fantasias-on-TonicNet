# Create oscillating density mask that varies from sparse to dense multiple times
from random import seed
import numpy as np
# from argon2 import Parameters
rng = np.random.default_rng()

def create_oscillating_density_probs(n_notes, num_cycles=3, min_prob=0.05, max_prob=0.35, noise_level=0.015, smooth_kernel_size=None):
    """
    Create probability values that oscillate from sparse (low prob) to dense (high prob) 
    multiple times over the course of the piece.

    Args:
        n_notes: Total number of notes/time steps
        num_cycles: How many sparse→dense→sparse cycles
        min_prob: Minimum probability (sparse sections)
        max_prob: Maximum probability (dense sections)
        noise_level: Uniform noise to add to probs (reduce for less randomness)
        smooth_kernel_size: If provided (>1), smooth probs using a moving average of this size

    Returns:
        Array of shape (n_notes,) with oscillating probability values
    """
    # Create a sine wave that oscillates num_cycles times
    t = np.linspace(0, num_cycles * 2 * np.pi, n_notes)
    # Sine goes from -1 to 1, normalize to go from 0 to 1
    oscillation = (np.sin(t) + 1) / 2
    # Scale to go from min_prob to max_prob
    probs = min_prob + oscillation * (max_prob - min_prob)
    # Add some randomness to avoid being too predictable
    if noise_level and noise_level > 0:
        noise = rng.uniform(-noise_level, noise_level, n_notes)
        probs = np.clip(probs + noise, min_prob, max_prob)
    # Optional smoothing to extend dense/sparse runs
    if smooth_kernel_size and smooth_kernel_size > 1:
        kernel = np.ones(smooth_kernel_size) / smooth_kernel_size
        probs = np.convolve(probs, kernel, mode='same')
        probs = np.clip(probs, min_prob, max_prob)
    return probs


def create_oscillating_density_mask(voices, n_notes, num_cycles=3, min_prob=0.05, max_prob=0.35,
                                    noise_level=0.015, min_active=2, correlated=False,
                                    per_voice_bias=None, smooth_kernel_size=None):
    """
    Create a density mask that varies from sparse to dense multiple times.
    Uses the oscillating probability function to generate 0/1 masks.

    New features added:
      - noise_level: control randomness magnitude
      - min_active: ensure at least this many voices are active per time-step
      - correlated: if True, choose exactly k voices per time-step instead of independent Bernoulli draws
      - per_voice_bias: array-like (voices,) to bias some voices to be more/less likely
      - smooth_kernel_size: passed to probs for temporal smoothing

    Args:
        voices: Number of voices
        n_notes: Number of notes/time steps  
        num_cycles: How many sparse→dense→sparse cycles
        min_prob, max_prob: probability range

    Returns:
        Array of shape (voices, n_notes) with 0s and 1s
    """
    probs = create_oscillating_density_probs(n_notes, num_cycles, min_prob, max_prob, noise_level, smooth_kernel_size)

    # Prepare per-voice bias (1.0 means no bias)
    if per_voice_bias is None:
        per_voice_bias = np.ones(voices)
    else:
        per_voice_bias = np.array(per_voice_bias)
        if per_voice_bias.shape[0] != voices:
            # Broadcast or trim/pad to voices
            if per_voice_bias.shape[0] < voices:
                per_voice_bias = np.pad(per_voice_bias, (0, voices - per_voice_bias.shape[0]), 'constant', constant_values=1.0)
            else:
                per_voice_bias = per_voice_bias[:voices]

    density_mask = np.zeros((voices, n_notes), dtype=int)

    for t, p_t in enumerate(probs):
        if correlated:
            # decide how many voices should play at time t
            k = max(min_active, int(round(p_t * voices)))
            k = min(k, voices)
            chosen = rng.choice(np.arange(voices), size=k, replace=False)
            density_mask[chosen, t] = 1
        else:
            # Independent Bernoulli per voice but with per-voice bias applied
            ps = np.clip(p_t * per_voice_bias, min_prob, max_prob)
            draws = rng.random(voices) < ps
            density_mask[:, t] = draws.astype(int)
            # enforce minimum active voices
            active = np.sum(density_mask[:, t])
            if active < min_active:
                need = int(min_active - active)
                candidates = np.where(density_mask[:, t] == 0)[0]
                if candidates.size > 0:
                    add = rng.choice(candidates, size=min(need, candidates.size), replace=False)
                    density_mask[add, t] = 1
    return density_mask

def arpeggio_mask_variable_runs(
    chords: np.ndarray,                    # shape (voices, n_chords)
    min_run: int = 3,                      # minimum run length (used only if repeats_per_chord>1)
    max_run: int = 7,                     # maximum run length (used only if repeats_per_chord>1)
    seed: int | None = None,
    verbose: bool = False,
    sparsity_min: float = 0.05,            # Minimum sparsity value
    sparsity_max: float = 0.4,             # Maximum sparsity value
    num_cycles: int = 5                    # Number of sparsity cycles over the length of the chorale
) -> np.ndarray:
    """
    Generate a dynamic mask to transform block chords into arpeggios with variety.

    Parameters:
    chords (numpy.ndarray): Input array of shape (voices, time_steps).
    min_run (int): Minimum length of a repeated pattern.
    max_run (int): Maximum length of a repeated pattern.
    seed (int, optional): Random seed for reproducibility.
    verbose (bool): If True, print debug information.
    sparsity_min (float): Minimum sparsity value (default: 0.05).
    sparsity_max (float): Maximum sparsity value (default: 0.4).
    num_cycles (int): Number of sparsity cycles over the length of the chorale (default: 5).

    Returns:
    numpy.ndarray: Mask of shape (voices, time_steps) with ones and zeros.
    """
    import numpy as np
    import random

    if seed is not None:
        np.random.seed(seed)
        random.seed(seed)

    voices, time_steps = chords.shape
    mask = np.zeros((voices, time_steps), dtype=int)

    # Generate oscillating sparsity values
    t_vals = np.linspace(0, num_cycles * 2 * np.pi, time_steps)
    sparsity_values = sparsity_min + (np.sin(t_vals) + 1) / 2 * (sparsity_max - sparsity_min)

    t = 0
    while t < time_steps:
        # Determine the length of the current pattern
        run_length = np.random.randint(min_run, max_run + 1)
        run_length = min(run_length, time_steps - t)  # Ensure it doesn't exceed time_steps

        # Use the sparsity at the start of the run
        current_sparsity = sparsity_values[t]

        # Generate a base pattern for the current run
        base_pattern = np.zeros((voices, run_length), dtype=int)
        for step in range(run_length):
            num_active = np.random.choice([0, 1, 2, 3], p=[0.1, 0.5, 0.3, 0.1])  # Probabilities for 0, 1, 2, or 3 active notes
            if num_active > 0:
                active_indices = np.random.choice(voices, size=num_active, replace=False)
                base_pattern[active_indices, step] = 1

        # Apply sparsity deterministically by calculating the exact number of ones to remove
        total_ones = np.sum(base_pattern)
        num_zeros_to_add = int(total_ones * current_sparsity)
        if num_zeros_to_add > 0:
            ones_indices = np.argwhere(base_pattern == 1)
            zero_indices = ones_indices[:num_zeros_to_add]  # Select the first `num_zeros_to_add` indices deterministically
            base_pattern[zero_indices[:, 0], zero_indices[:, 1]] = 0

        # Add the base pattern to the mask
        mask[:, t:t + run_length] = base_pattern

        # Subtle transformation for the next pattern
        if t + run_length < time_steps:
            for v in range(voices):
                if np.random.rand() < 0.2:  # 20% chance to flip a note's state
                    base_pattern[v, :] = 1 - base_pattern[v, :]

        t += run_length

    if verbose:
        print(f"Generated mask:\n{mask}")

    return mask

