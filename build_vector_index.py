"""Step 5: scalar indexes on flags + vector index.

    python build_vector_index.py validate   # build on a 200k subset in a scratch db, measure recall@10
    python build_vector_index.py build      # build on the full table in lancedb_data/
"""
import shutil
import sys
import tempfile
import time
from pathlib import Path

import lancedb
import numpy as np

from build_tags import ALL_FLAGS, FLAGS

ROOT = Path(__file__).parent
STRICT = ['dairy', 'maybe_dairy', 'gluten', 'maybe_gluten', 'egg', 'maybe_egg', 'tree_nut', 'maybe_tree_nut']
HNSW = dict(index_type='IVF_HNSW_SQ', metric='cosine')


def add_indexes(table, vector_kwargs):
    t = time.time()
    for f in ALL_FLAGS:
        table.create_scalar_index(f, index_type='BITMAP', replace=True)
    table.create_index(vector_column_name='vector', replace=True, **vector_kwargs)
    print(f'indexes built in {time.time() - t:.0f}s')


def recall(table, queries, where, k=10):
    """Mean recall@k of the indexed search vs exact (no-index) search; also the mean number of results."""
    hits = counts = 0
    for v in queries:
        def run(exact):
            q = table.search(v).metric('cosine').limit(k)
            if where:
                q = q.where(where, prefilter=True)
            if exact:
                q = q.bypass_vector_index()
            return [r['id'] for r in q.to_list()]
        truth, got = run(True), run(False)
        hits += len(set(truth) & set(got)) / max(len(truth), 1)
        counts += len(got)
    return hits / len(queries), counts / len(queries)


def validate():
    src = lancedb.connect(str(ROOT / 'lancedb_data')).open_table('recipes')
    tmp = tempfile.mkdtemp()
    try:
        sub = lancedb.connect(tmp).create_table('recipes', data=src.search().limit(200_000).to_arrow())
        rng = np.random.default_rng(0)
        vecs = np.stack(sub.search().limit(2000).to_arrow()['vector'].to_pylist())
        queries = vecs[rng.choice(len(vecs), 100, replace=False)]
        add_indexes(sub, HNSW)
        for label, where in (('unfiltered', None), ('strict filter', ' AND '.join(f'NOT {c}' for c in STRICT))):
            r, n = recall(sub, queries, where)
            print(f'IVF_HNSW_SQ {label}: recall@10={r:.3f}  mean results={n:.1f}')
    finally:
        shutil.rmtree(tmp)


def build():
    table = lancedb.connect(str(ROOT / 'lancedb_data')).open_table('recipes')
    add_indexes(table, HNSW)


if __name__ == '__main__':
    {'validate': validate, 'build': build}[sys.argv[1]]()
