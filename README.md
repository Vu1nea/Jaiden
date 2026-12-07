# Recipe Semantic Search

Semantic recipe search over the RecipeNLG dataset, with a FastAPI backend (LanceDB vector index) and a Vue frontend that supports diet and allergen filters.

## Install

```sh
pip install -r requirements.txt
cd frontend && npm install
```

## Run

API, from the repo root. It needs the git-ignored index at `embedding/lancedb_data`.

```sh
uvicorn api.main:app --port 8000
```

UI, in a second shell:

```sh
cd frontend && npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to port 8000.

## Test

```sh
python -m pytest tests
cd frontend && npm test
```
