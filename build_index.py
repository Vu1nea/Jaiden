"""Steps 3-4: embed recipes.parquet and load into LanceDB. Resumable: skips ids already written.

usage: python build_index.py [--limit N] [--db PATH]
"""
import argparse
import time
from pathlib import Path

import lancedb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from sentence_transformers import SentenceTransformer

from build_tags import ALL_FLAGS

ROOT = Path(__file__).parent
MODEL = 'all-MiniLM-L6-v2'
DIM = 384
BATCH = 10_000

SCHEMA = pa.schema(
    [('id', pa.int64()), ('title', pa.string()), ('ingredients', pa.string()), ('directions', pa.string()),
     ('NER', pa.list_(pa.string())), ('n_unclear', pa.int16())]
    + [(f, pa.bool_()) for f in ALL_FLAGS]
    + [('vector', pa.list_(pa.float32(), DIM))]
)


def embed_text(title, ner):
    return title + '. ' + ', '.join(ner)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, help='only embed the first N recipes (benchmarks)')
    ap.add_argument('--db', default=str(ROOT / 'lancedb_data'))
    args = ap.parse_args()

    db = lancedb.connect(args.db)
    if db.table_exists(['recipes']):
        table = db.open_table('recipes')
        ids = table.search().select(['id']).limit(table.count_rows()).to_arrow()['id']
        done = pc.max(ids).as_py()
    else:
        table = db.create_table('recipes', schema=SCHEMA)
        done = -1
    print(f'resuming after id {done}')

    model = SentenceTransformer(MODEL, device='mps')
    pf = pq.ParquetFile(ROOT / 'recipes.parquet')
    written = 0
    t0 = time.time()
    for batch in pf.iter_batches(batch_size=BATCH):
        t = pa.Table.from_batches([batch])
        t = t.filter(pc.greater(t['id'], done))  # ids ascend in the parquet, so this is the resume point
        if args.limit:
            t = t.slice(0, args.limit - written)
        if t.num_rows == 0:
            if args.limit and written >= args.limit:
                break
            continue
        texts = [embed_text(a, b) for a, b in zip(t['title'].to_pylist(), t['NER'].to_pylist())]
        vecs = model.encode(texts, batch_size=256, normalize_embeddings=True, convert_to_numpy=True)
        flat = pa.array(vecs.ravel(), type=pa.float32())
        t = t.append_column('vector', pa.FixedSizeListArray.from_arrays(flat, DIM))
        table.add(t.cast(SCHEMA))
        written += t.num_rows
        rate = written / (time.time() - t0)
        print(f'{written:>9,} written  {rate:,.0f} rows/s', flush=True)
        if args.limit and written >= args.limit:
            break
    print('done')


if __name__ == '__main__':
    main()
