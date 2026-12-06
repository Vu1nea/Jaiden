# Embedding plan: LanceDB recipe search

**Goal:** semantic search over the deduplicated RecipeNLG recipes, with hard allergen and diet filters from
`ingredient_categorization/labeled_ingredients.csv`, running locally and free.

## Decisions

- **Vector store:** LanceDB (embedded, on disk, no server).
- **Embedding model:** `all-MiniLM-L6-v2` (384-d) via `sentence-transformers`.
- **Scope:** deduplicated recipes only, not the raw 2.2M.
- **Interface:** CLI/function only for now. A web UI comes later, not part of this plan.

Note: All this done locally

## Architecture

```
RecipeNLG_dataset.csv ─(stream in chunks)─► tag ─► dedup/trim ─► embed ─► LanceDB table ─► index ─► search
                                             ▲
                         labeled_ingredients.csv
```

## Steps

### 0. Shared parsing refactor
- Create `ingredient_categorization/ner.py` with `parse_ner(cell)`. It uses `ast.literal_eval`, drops NaN cells and
  NaN items, and does no other normalization. That matches what `export.py` does today.
- `export.py` and the tagging script both import it, so their strings can't diverge.
- **Check:** re-run `export.py` into a temp file and require it to be byte-identical to the existing
  `unique_values.csv`. Batch numbers in `labeled/` and `labeled_manual/` depend on that row order. If it differs,
  revert the change.

### 1. Tagging (`build_tags.py`)
- Read the CSV in chunks of ~50k rows, so the 2.3 GB file never sits in memory.
- Look up each recipe's NER items in `labeled_ingredients.csv`, loaded as a dict. Exact match, no similarity.
- Per recipe, OR the flags across ingredients, separately for the 12 definite flags and the 12 `maybe_*` flags.
  Also count `unclear` ingredients.
- Output: parquet with `id`, `title`, `ingredients`, `directions`, `NER`, and the flags.
- **Check:** the lookup miss rate should be 0%, since both sides come from the same parse. Anything else is a bug.
  Also spot-check how often a flagged word appears in `ingredients` but not in NER.

### 2. Dedup and trim
- Drop exact duplicates on normalized title plus sorted NER set.
- Drop recipes with empty NER or empty directions.
- Report the remaining count. This is the set that gets embedded.

### 3. Embedding
- Text: `title + ". " + ", ".join(NER)`. Directions are left out as noise.
- Model: `all-MiniLM-L6-v2` on Apple's MPS GPU.
- Benchmark on 10k rows first to get the real speed before running the full set.

### 4. Load into LanceDB (`build_index.py`)
- Write in batches of ~10k with `table.add()`, resumable by checking the max id already written.
- Schema: `id`, `title`, `ingredients`, `directions`, `vector` (384), plus boolean flag columns. Separate boolean
  columns, not a list column, because filtering on them is the most reliable path.

### 5. Indexes
- Scalar (bitmap) indexes on the flag columns.
- Vector index `IVF_HNSW_SQ`, validated before the full build:
  1. Build on a 200k subset and time it.
  2. Measure recall@10 against exact search on ~100 queries, unfiltered and with strict filters.
  3. Pass bar: >=95% unfiltered, and a full 10 results when filtered. If it fails, raise `ef`, or fall back to
     `IVF_FLAT`.
  4. Then build on the full table.

### 6. Search (`search.py` rewritten)
- `search(query, exclude=[...], strict=True, k=10)`. It embeds the query and pre-filters with
  `WHERE NOT dairy AND NOT tree_nut ...`.
- `strict=True` also excludes the `maybe_*` twins.
- The old regex logic and the stale `RECIPENLG_dataset.csv` filename casing go away.

### 7. Verification
- ~20 test queries (for example "creamy pasta, no dairy"). Confirm none of the returned recipes contain an excluded
  ingredient, by reading their NER lists.
- Time a filtered query on the full table. Target under ~100 ms.
- Sanity-check overall tag counts, such as the share flagged `dairy`.

## Housekeeping
- `.gitignore`: `lancedb_data/`, the parquet intermediates, any embedding cache.
- `requirements.txt`: `lancedb`, `sentence-transformers`, `pandas`, `pyarrow`.
