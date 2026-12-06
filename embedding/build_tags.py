"""Steps 1-2: stream RecipeNLG, tag each recipe with allergen/diet flags, dedup, write recipes.parquet."""
import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / 'ingredient_categorization'))
from ner import parse_ner  # noqa: E402

SRC = REPO / 'RecipeNLG_dataset.csv'
LABELS = REPO / 'ingredient_categorization' / 'labeled_ingredients.csv'
OUT = HERE / 'recipes.parquet'
CHUNK = 50_000

FLAGS = ['tree_nut', 'peanut', 'dairy', 'gluten', 'egg', 'soy', 'fish', 'shellfish', 'sesame', 'meat', 'pork', 'beef']
MAYBE = ['maybe_' + f for f in FLAGS]
ALL_FLAGS = FLAGS + MAYBE


def load_labels():
    # keep_default_na=False: ingredients like "nan" or "none" must stay strings, matching export.py's output.
    df = pd.read_csv(LABELS, keep_default_na=False, dtype={'ingredient': str})
    index = {ing: i for i, ing in enumerate(df['ingredient'])}
    return index, df[ALL_FLAGS].to_numpy(dtype=bool), df['unclear'].to_numpy(dtype=np.int16)


def tag_chunk(ner_lists, index, flag_matrix, unclear):
    n = len(ner_lists)
    flags = np.zeros((n, len(ALL_FLAGS)), dtype=bool)
    n_unclear = np.zeros(n, dtype=np.int16)
    looked_up = misses = 0
    for r, items in enumerate(ner_lists):
        idx = [index[x] for x in items if x in index]
        looked_up += len(items)
        misses += len(items) - len(idx)
        if idx:
            flags[r] = flag_matrix[idx].any(axis=0)
            n_unclear[r] = unclear[idx].sum()
    return flags, n_unclear, looked_up, misses


def dedup_key(title, ner):
    norm = re.sub(r'\s+', ' ', title.lower()).strip()
    raw = norm + '\x00' + '\x00'.join(sorted(set(ner)))
    return hashlib.blake2b(raw.encode(), digest_size=8).digest()


def main():
    index, flag_matrix, unclear = load_labels()
    seen = set()
    writer = None
    totals = dict(rows=0, empty=0, dup=0, kept=0, items=0, misses=0)
    flag_counts = np.zeros(len(ALL_FLAGS), dtype=np.int64)

    reader = pd.read_csv(SRC, chunksize=CHUNK, index_col=0, usecols=lambda c: c not in ('link', 'source'))
    for chunk in reader:
        ner_lists = [parse_ner(c) for c in chunk['NER']]
        flags, n_unclear, items, misses = tag_chunk(ner_lists, index, flag_matrix, unclear)
        totals['rows'] += len(chunk)
        totals['items'] += items
        totals['misses'] += misses

        titles = chunk['title'].fillna('').astype(str).tolist()
        directions = chunk['directions'].fillna('').astype(str).tolist()
        keep = np.zeros(len(chunk), dtype=bool)
        for r, (t, ner, d) in enumerate(zip(titles, ner_lists, directions)):
            if not ner or d in ('', '[]'):
                totals['empty'] += 1
                continue
            k = dedup_key(t, ner)
            if k in seen:
                totals['dup'] += 1
                continue
            seen.add(k)
            keep[r] = True
        totals['kept'] += int(keep.sum())
        flag_counts += flags[keep].sum(axis=0)

        out = pd.DataFrame({
            'id': chunk.index.to_numpy(dtype=np.int64),
            'title': titles,
            'ingredients': chunk['ingredients'].fillna('[]').astype(str).tolist(),
            'directions': directions,
            'NER': ner_lists,
            'n_unclear': n_unclear,
        })
        for j, name in enumerate(ALL_FLAGS):
            out[name] = flags[:, j]
        table = pa.Table.from_pandas(out[keep], preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(OUT, table.schema, compression='zstd')
        writer.write_table(table)
        print(f"{totals['rows']:>9,} rows read, {totals['kept']:>9,} kept", flush=True)
    writer.close()

    print(f"\nrows {totals['rows']:,}  empty NER/directions {totals['empty']:,}  duplicates {totals['dup']:,}  kept {totals['kept']:,}")
    print(f"lookup miss rate: {totals['misses']:,}/{totals['items']:,} = {totals['misses'] / max(totals['items'], 1):.4%}")
    for name, c in zip(ALL_FLAGS, flag_counts):
        print(f"  {name:<16}{c / totals['kept']:.1%}")


if __name__ == '__main__':
    main()
