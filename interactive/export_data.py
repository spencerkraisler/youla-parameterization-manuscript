"""Export numerical data the applets draw as reference curves.

    python code/doyle_pareto.py        # writes code/doyle_pareto.npy (needs CVXPY)
    python interactive/export_data.py  # writes interactive/data/doyle_pareto.json

The JSON is committed, so the page builds without CVXPY.
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = np.load(os.path.join(ROOT, 'code', 'doyle_pareto.npy'))
# columns: rho/J*, J/J*, ||T_i||_inf, k_-, k_+   (Doyle's example, q = 100, 24-term Theta)
out = {'source': 'code/doyle_pareto.py', 'q': 100,
       'cost': [round(float(x), 6) for x in R[:, 1]], 'peak': [round(float(x), 5) for x in R[:, 2]],
       'kmin': [round(float(x), 5) for x in R[:, 3]], 'kmax': [round(float(x), 5) for x in R[:, 4]]}
with open(os.path.join(ROOT, 'interactive', 'data', 'doyle_pareto.json'), 'w') as f:
    json.dump(out, f)
print(len(out['cost']), 'points; peak at J*:', out['peak'][0])
