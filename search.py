"""Semantic recipe search with hard allergen/diet filters.

    python search.py "creamy pasta" dairy gluten
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import lancedb
from sentence_transformers import SentenceTransformer

from build_tags import FLAGS

DB = Path(__file__).parent / 'lancedb_data'


@lru_cache(maxsize=1)
def _model():
    return SentenceTransformer('all-MiniLM-L6-v2', device='cpu')


@lru_cache(maxsize=1)
def _table():
    return lancedb.connect(str(DB)).open_table('recipes')


def search(query, exclude=(), strict=True, k=10):
    """Top-k recipes for `query` that contain none of the `exclude` flags (names from build_tags.FLAGS).

    strict=True also excludes recipes where an ingredient only *maybe* has the flag.
    """
    unknown = set(exclude) - set(FLAGS)
    if unknown:
        raise ValueError(f'unknown flags {sorted(unknown)}; choose from {FLAGS}')
    cols = list(exclude) + ['maybe_' + f for f in exclude if strict]
    vec = _model().encode(query, normalize_embeddings=True)
    q = _table().search(vec).metric('cosine').limit(k)
    if cols:
        q = q.where(' AND '.join(f'NOT {c}' for c in cols), prefilter=True)
    return q.to_list()


if __name__ == '__main__':
    for r in search(sys.argv[1], exclude=sys.argv[2:]):
        print(f"{r['_distance']:.3f}  {r['title']}  --  {', '.join(r['NER'])}")
