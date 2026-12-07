# Recipe search frontend: design

## Intent
A web page where someone searches recipes in plain language and hard-excludes allergens/diets with tags. Search bar first; starter queries and tags directly beneath; browsable recipes beneath that. Inspired by Refero's layout, styled per `DESIGN.md` (light, architectural; not Refero's dark theme).

## Goals / non-goals
- Goals: semantic search + hard tag exclusion in one UI; browse without typing; local use.
- Non-goals: auth, accounts, saving recipes, images (RecipeNLG has none), deployment, SSR.
- Anti-goal: tag filters that look soft. Excluded flags must never appear in results (backend already guarantees this).

## Approaches considered
1. **FastAPI wrapper over `embedding/search.py` + Vite/Vue SPA (chosen).** Reuses the existing search; one new module; Vite proxies `/api`.
2. Static export of results: impossible, queries are free text.
3. Streamlit/Gradio: fast, but can't follow `DESIGN.md`.

## Backend (`api/main.py`)
- `GET /api/flags` -> flags grouped as allergens / diets / meats, plus diet presets (vegetarian = meat, pork, beef, fish, shellfish; vegan adds dairy, egg).
- `POST /api/search` `{query?: string, exclude: string[], strict: bool, limit: int, offset: int}` -> `{results: Recipe[], has_more: bool}`.
  - non-empty `query`: vector search + prefilter (existing behavior). Offset capped (~100 results total) since deep vector paging is costly.
  - empty `query`: filter-only browse (LanceDB scan with the same `NOT flag` where-clause), unlimited paging via offset.
- `Recipe` = `id, title, NER, ingredients, directions, flags[] (set flags), score?` ; vector column stripped.
- Unknown flag -> 422. Model and table load once at startup; endpoints are plain `def` (blocking work runs in threadpool).
- `search()` in `embedding/search.py` gains `offset` and an empty-query browse branch, so the filter logic stays in one place.

## Frontend (`frontend/`, Vite + Vue 3 + TS, `<script setup>`)
- No router, no Pinia, no Tailwind. `useSearch()` composable holds query, selected flags, strict, results, loading/error. Plain CSS with `DESIGN.md` tokens as variables.
- Layout, top to bottom: 64px headline + support line -> `SearchStage` (input, diet/allergen chips, Strict toggle, charcoal submit) -> `SuggestionTabs` (Popular / Diets / Allergens, arrow-prefixed starter queries) -> `ResultList` (ruled rows: title, ingredient preview, "Excluded:" badges, "Load more") -> `RecipePanel` side panel for directions.
- Behavior: on load, browse mode shows recipes. Toggling a tag refreshes the list immediately. Typing and submitting switches to search mode; clearing returns to browse. Starter query click fills the input and submits.
- States: loading skeleton, empty ("No recipes match. Try removing a tag."), error with retry.
- Verify at desktop and mobile widths against `DESIGN.md` Don'ts.

## Pagination
- Page size 10. Page load requests `limit=10, offset=0`; "Show more" requests the next offset and appends. Any change to query, tags or Strict resets offset to 0 and replaces the list.
- Stateless: `limit`/`offset` map to LanceDB `.limit()/.offset()`. `has_more` comes from fetching `limit+1` rows and trimming.
- Semantic search re-runs per page and is capped at ~100 results (10 pages). Browse scans past earlier rows, which is fine at this depth; a keyset cursor on `id` is the fix if it slows.
- Browse order must be stable across calls (sort by `id`; verify LanceDB supports it cheaply, else rely on default scan order).

## Duplicates
- Exact duplicate recipes are already removed at index build (`build_tags.py` dedup on title + sorted NER). Near-duplicates (same title, slightly different ingredients) are accepted for now; fix later by collapsing on normalized title in the API if results look repetitive.
- Cross-page repeats: backend keeps order stable (browse sorted by `id`); frontend merges pages into a `Map` keyed by `id`.
- Tags: selected flags held in a `Set` (diet presets and allergen chips overlap, e.g. vegan + dairy-free); backend applies `set(exclude)` before building the filter.

## Left to the builder
Exact starter-query copy, chip grouping labels, panel animation, visual detail of ruled rows.

## Assumptions (my calls)
Browse order is by id (stable paging). No dependency beyond Vue/Vite on the frontend; FastAPI + uvicorn on the backend.
