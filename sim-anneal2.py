# this is pulled from tune-midi.py to send to granite-code:20b to optimize based on the langevin 
import numpy as np
from itertools import combinations
import adaptive_tuning_util as atu 
rng = np.random.default_rng()

def tune_chord_sim_anneal(chord, tonal_diamond, top_notes, chord_num, original_12, tolerance=1, initial_temperature=4.0,\
      cooling_rate=0.999, max_attempts=1000, max_intervals = 15, r_value=0.3, elbow_percent = 0.5):
      
      # print(f'{initial_temperature = }, {cooling_rate = }, {max_attempts = }, {max_intervals = }, {r_value=}')
      current_solution = np.copy(chord)
      current_score = chord_scorer.score_chord(current_solution, tolerance=tolerance)
      temperature = initial_temperature
      attempts = 0
      while temperature > 1 and attempts < max_attempts:
            # Generate a new solution by making a random change to the current solution
            new_solution = np.copy(current_solution)
            for inx in combinations(np.arange(4, dtype=int), 2): # (0 1),(0 2),(0 3),(1 2),(1 3),(2 3) all six intervals in a 4-note chord
                  interval = np.array([new_solution[inx[0]], new_solution[inx[1]]]) # interval to optimize
                  interval_indices, cent_moves = low_number_ratios.select_ratios(interval, tolerance) # pick valid intervals sorted by lowest number ratios
                  choose_from = np.min([len(interval_indices), max_intervals]) # how many indices are there to choose from?
                  if choose_from > 1:
                        suggested_inx = rng.choice(np.arange(choose_from)) # pick a random item
                  else:
                        suggested_inx = 0 
                  suggested_interval = tonal_diamond[interval_indices[suggested_inx], 1] * cent_moves # go up or down. 
                  new_solution[inx[1]] = (interval[0] + suggested_interval) % 1200
            new_score = chord_scorer.score_chord(new_solution, tolerance=tolerance)
            
            # Calculate the acceptance probability 
            if new_score < current_score or np.random.rand() < np.exp((current_score - new_score) / temperature):
                  current_solution = new_solution.copy()
                  current_score = new_score
                  better_and_switched += 1
            # Cool down the system
            temperature *= cooling_rate # as it cools, choose fewer random values and more optimal ones
            attempts += 1
      if temperature > 1: print(f'{attempts = }') # if temperature never reached less than 1, we need to increase max_attempts
      return current_solution, current_score