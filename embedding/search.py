"""Semantic recipe search with hard allergen/diet filters.

    python search.py "creamy pasta" dairy gluten

Paging: search(query, exclude, k=10, offset=0). A blank query browses with filters only.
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


def search(query, exclude=(), strict=True, k=10, offset=0):
    """Page of recipes (`k` rows starting at `offset`) containing none of the `exclude` flags (names from build_tags.FLAGS).

    A non-blank `query` runs semantic search, ranked by cosine distance (rows carry `_distance`).
    An empty or whitespace-only `query` browses: a filter-only scan in id order, with no `_distance`.
    Browse order is LanceDB's default scan order (ascending id; the table is built in id order, so never append rows out of order).
    strict=True also excludes recipes where an ingredient only *maybe* has the flag.
    """
    unknown = set(exclude) - set(FLAGS)
    if unknown:
        raise ValueError(f'unknown flags {sorted(unknown)}; choose from {FLAGS}')
    cols = list(exclude) + ['maybe_' + f for f in exclude if strict]
    where = ' AND '.join(f'NOT {c}' for c in cols)
    if query.strip():
        vec = _model().encode(query, normalize_embeddings=True)
        q = _table().search(vec).metric('cosine')
    else:
        q = _table().search()
    if where:
        q = q.where(where, prefilter=True)
    return q.limit(k).offset(offset).to_list()


if __name__ == '__main__':
    for r in search(sys.argv[1], exclude=sys.argv[2:]):
        d = r.get('_distance')
        print(f"{'-' if d is None else format(d, '.3f')}  {r['title']}  --  {', '.join(r['NER'])}")
