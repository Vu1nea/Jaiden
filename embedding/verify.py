"""Step 7: filtered searches must return no recipe with an excluded ingredient; time them."""
import time

import pandas as pd

from build_tags import ALL_FLAGS, LABELS
from search import search

QUERIES = [
    ('creamy pasta', ['dairy']), ('chocolate chip cookies', ['egg', 'dairy']),
    ('pad thai', ['peanut', 'shellfish', 'fish']), ('chicken noodle soup', ['gluten']),
    ('vegan lasagna', ['dairy', 'egg', 'meat']), ('pesto', ['tree_nut', 'dairy']),
    ('beef stew', ['gluten']), ('birthday cake', ['egg', 'dairy', 'gluten']),
    ('sushi', ['fish', 'shellfish', 'soy']), ('banana bread', ['tree_nut', 'egg']),
    ('barbecue ribs', ['pork']), ('breakfast casserole', ['egg', 'pork']),
    ('mac and cheese', ['dairy', 'gluten']), ('tahini dressing', ['sesame']),
    ('shrimp scampi', ['shellfish']), ('peanut butter pie', ['dairy']),
    ('vegetarian chili', ['meat']), ('pancakes', ['dairy', 'egg']),
    ('salmon dinner', ['fish']), ('brownies', ['tree_nut', 'peanut', 'egg']),
]

labels = pd.read_csv(LABELS, keep_default_na=False, dtype={'ingredient': str}).set_index('ingredient')[ALL_FLAGS]


def violations(rows, exclude, strict):
    cols = exclude + ['maybe_' + f for f in exclude if strict]
    return [(r['title'], i, c) for r in rows for i in r['NER'] for c in cols if labels.at[i, c]]


bad = 0
for q, ex in QUERIES:
    for strict in (True, False):
        rows = search(q, exclude=ex, strict=strict)
        v = violations(rows, ex, strict)
        bad += len(v)
        if len(rows) != 10 or v:
            print(f'FAIL {q!r} {ex} strict={strict}: {len(rows)} rows, violations {v[:3]}')
print(f'violations across {len(QUERIES) * 2} searches: {bad}')

for r in search('creamy pasta', exclude=['dairy', 'gluten'])[:3]:
    print(r['title'], '--', ', '.join(r['NER']))

search('warmup')
times = []
for q, ex in QUERIES:
    t = time.perf_counter()
    search(q, exclude=ex)
    times.append((time.perf_counter() - t) * 1000)
times.sort()
print(f'filtered query ms: median {times[len(times) // 2]:.0f}, p90 {times[int(len(times) * .9)]:.0f}, max {times[-1]:.0f} (includes query embedding)')
