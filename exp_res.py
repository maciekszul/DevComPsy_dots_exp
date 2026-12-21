import numpy as np
from itertools import cycle, product

trials = 156

steps = [0.6, 0.57, 0.54, 0.51, 0.48, 0.45, 0.42, 0.39, 0.36, 0.33, 0.30 , 0.27, 0.24, 0.21, 0.18, 0.15, 0.12, 0.09, 0.06, 0.03]

coherence_list = [0.09, 0.12, 0.15, 0.21]

num = trials / 4

def generate_trials_est(coherence_list, steps, num):
    max_coh_ix = np.argmax(coherence_list)
    max_coh = coherence_list[max_coh_ix]
    coherence_list.remove(max_coh)
    tile_no = num // len(coherence_list)

    

conds = list(product(range(2), range(3)))
print(len(conds))


print(int(156 / len(conds)))