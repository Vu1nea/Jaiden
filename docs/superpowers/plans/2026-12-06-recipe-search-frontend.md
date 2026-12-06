# Recipe Search Frontend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web page with semantic recipe search, hard allergen/diet tag exclusion, starter queries, and a browsable, paginated recipe list (10 per page, "Show more").

**Architecture:** A thin FastAPI app (`api/main.py`) wraps `embedding/search.py`, which gains `offset` and a no-query browse branch so all filter logic stays in one function. A Vite + Vue 3 + TS single page (`frontend/`) talks to it through one composable, `useSearch()`; Vite proxies `/api` to FastAPI. Styling is plain CSS using `DESIGN.md` tokens.

**Tech Stack:** Python (FastAPI, uvicorn, pytest, httpx, existing lancedb/sentence-transformers), Node 24 (Vite, Vue 3, TypeScript, vitest).

**Spec:** `docs/superpowers/specs/2026-12-06-recipe-search-frontend-design.md` (visual reference: `DESIGN.md`)

## Global Constraints

- Page size is 10 (`limit=10`); frontend never requests more than 10 at once.
- Semantic search results cap at 100 total (`MAX_SEMANTIC = 100`); browse has no cap.
- Browse order is LanceDB's default scan order, which was verified to be ascending `id` and stable across offsets (`where('NOT dairy AND NOT maybe_dairy')` gave ids 8,10,12 then 25,26,30 at offsets 0,10). Do not add an `order_by`.
- `ingredients` and `directions` are stored as JSON-encoded strings; the API returns them as `list[str]`.
- Valid flags are exactly `build_tags.FLAGS`; unknown flag -> HTTP 422.
- Diet presets: vegetarian = `meat, pork, beef, fish, shellfish`; vegan = vegetarian + `dairy, egg`.
- No Tailwind, Vue Router or Pinia. No new frontend dependency beyond `vue`, `vite`, `@vitejs/plugin-vue`, `typescript`, `vue-tsc`, `vitest`.
- Design tokens (from `DESIGN.md`): ink `#1c1d1f`, support `#707781`, rule `#e4e7ec`, control edge `#cad0d9`, stage `#f3f4f5`, charcoal button `#1f2125`, label wash `#edf2ff`, label ink `#2458b3`, signal blue `#386be5`; control radius 10px, panel radius 12px; fonts Inter / interDisplay fallback Inter; headline 64px/0.95 weight 600 tracking -0.02em; buttons 36px high, 14px/20px; 24px outer gutters; no Tailwind blue buttons, no shadows on list rows.
- Copy tone: short declarative, no superlatives, no exclamation marks.
- `embedding/*.py` uses bare imports (`from build_tags import FLAGS`), so anything importing `search` must have `embedding/` on `sys.path`.

## Review Focus

1. Whitespace-only query (`"   "`) -> treated as browse, not a vector search of an empty string.
2. Request past the semantic cap (`query` set, `offset >= 100`) -> empty `results`, `has_more: false`, not an error.
3. Out-of-range paging (`limit` 0 or > 50, negative `offset`) -> 422.
4. Tags that exclude nearly everything -> empty results with the "No recipes match" state, and no "Show more" button.
5. Stale responses: user toggles a tag while a previous request is in flight -> old response must not overwrite or append to the new list.
6. Same recipe `id` arriving on two pages -> shown once.

---

## File Structure

| File | Responsibility |
| --- | --- |
| `embedding/search.py` (modify) | `search(..., offset=0)`; empty query -> filter-only browse |
| `api/main.py` (create) | FastAPI app: `/api/flags`, `/api/search`; request/response models |
| `tests/conftest.py`, `tests/test_search.py`, `tests/test_api.py` (create) | Python tests against the real `lancedb_data` |
| `requirements.txt` (modify) | add `fastapi`, `uvicorn`, `pytest`, `httpx` |
| `frontend/` (create) | Vite + Vue app |
| `frontend/src/api.ts` | typed `fetchFlags()`, `postSearch()` |
| `frontend/src/useSearch.ts` | all page state, pagination, dedupe, stale-response guard |
| `frontend/src/useSearch.test.ts` | vitest for the composable |
| `frontend/src/style.css` | tokens and base styles |
| `frontend/src/components/*.vue` | `SearchStage`, `TagChip`, `SuggestionTabs`, `ResultList`, `RecipePanel` |
| `frontend/src/App.vue` | page composition |
| `.gitignore` (modify) | `node_modules/`, `frontend/dist/` |

---

### Task 1: `search()` gains `offset` and browse mode

**Files:**
- Modify: `embedding/search.py`
- Create: `tests/conftest.py`, `tests/test_search.py`
- Modify: `requirements.txt` (add `pytest`)

**Interfaces:**
- Produces: `search(query: str, exclude=(), strict=True, k=10, offset=0) -> list[dict]`. A `query` that is empty or whitespace-only runs a filter-only scan (no vector, no `_distance` key); otherwise the existing vector search with `.offset(offset)`. Rows still contain the `vector` column in vector mode; callers strip it.

- [ ] **Step 1: Write failing tests** in `tests/test_search.py` (`conftest.py` inserts `embedding/` into `sys.path`):
  - `test_browse_respects_exclude`: `search('', exclude=['dairy','gluten'], k=10)` returns 10 rows, none with `dairy`, `gluten`, `maybe_dairy`, `maybe_gluten` true.
  - `test_whitespace_query_is_browse`: `search('   ', k=3)` rows have no `'_distance'` key.
  - `test_browse_offset_pages_dont_overlap`: ids of `search('', k=10, offset=0)` and `search('', k=10, offset=10)` are disjoint, and ids of offset 0 are ascending.
  - `test_semantic_offset_pages_dont_overlap`: `search('creamy pasta', exclude=['dairy'], k=10, offset=0)` vs `offset=10`: disjoint ids, all rows have `_distance`.
  - `test_unknown_flag_raises`: `pytest.raises(ValueError)` for `exclude=['nope']`.
- [ ] **Step 2: Run** `pytest tests/test_search.py -v` -> FAIL (`offset` not accepted).
- [ ] **Step 3: Implement** in `embedding/search.py`: add `offset=0`; build the where-clause once (shared); if `query.strip()` is empty use `_table().search().where(..., prefilter...)` with `.limit(k).offset(offset)` and no `.metric`, else existing path plus `.offset(offset)`. Keep the unknown-flag `ValueError`. Update the module docstring.
- [ ] **Step 4: Run** `pytest tests/test_search.py -v` -> PASS. Also run `cd embedding && python verify.py` -> reports 0 violations (regression guard).
- [ ] **Step 5: Commit** `feat(search): add offset paging and filter-only browse`

### Task 2: FastAPI app

**Files:**
- Create: `api/__init__.py` (empty), `api/main.py`, `tests/test_api.py`
- Modify: `requirements.txt` (add `fastapi`, `uvicorn`, `httpx`)

**Interfaces:**
- Consumes: `search(...)` from Task 1 (import after inserting `embedding/` into `sys.path`).
- Produces (JSON contract the frontend codes against):
  - `GET /api/flags` -> `{"groups": [{"label": str, "flags": [str]}], "presets": [{"label": str, "flags": [str]}]}`. Groups: `Allergens` = `tree_nut, peanut, dairy, gluten, egg, soy, fish, shellfish, sesame`; `Meats` = `meat, pork, beef`. Presets: `Vegetarian`, `Vegan` (see Global Constraints).
  - `POST /api/search` body `{query: str = "", exclude: list[str] = [], strict: bool = true, limit: int = 10 (1..50), offset: int = 0 (>=0)}` -> `{"results": Recipe[], "has_more": bool}`.
  - `Recipe` = `{id: int, title: str, ner: list[str], ingredients: list[str], directions: list[str], flags: list[str], score: float | null}`; `flags` = the non-`maybe_` flags set true on the row; `score` = `1 - _distance` in semantic mode, null in browse.

- [ ] **Step 1: Write failing tests** in `tests/test_api.py` using `fastapi.testclient.TestClient` (use as context manager so lifespan runs):
  - `test_flags_shape`: groups cover every name in `build_tags.FLAGS` exactly once; presets contain `Vegan` whose flags include `dairy` and `egg`.
  - `test_browse_default_page`: `{}` -> 10 results, `has_more` true, no result has `vector` key, `score` null.
  - `test_pages_dont_overlap`: offset 0 and offset 10 ids disjoint.
  - `test_exclude_is_honoured_and_deduped`: `exclude=['dairy','dairy']` -> 200, no result has `dairy` in `flags`.
  - `test_semantic_scores`: `query='creamy pasta'` -> results have float `score`.
  - `test_whitespace_query_is_browse`: `query='   '` -> `score` null.
  - `test_semantic_cap`: `query='pasta', offset=100` -> `results == []`, `has_more` false; `offset=90` -> `has_more` false.
  - `test_unknown_flag_422`, `test_limit_bounds_422` (limit 0 and 51), `test_negative_offset_422`.
  - `test_ingredients_are_lists`: `ingredients` and `directions` are non-empty lists of str.
- [ ] **Step 2: Run** `pytest tests/test_api.py -v` -> FAIL (module missing).
- [ ] **Step 3: Implement** `api/main.py`: Pydantic models with `Field` bounds; `lifespan` that warms `_model()` and `_table()`; plain `def` endpoints; fetch `limit + 1` rows, trim, set `has_more = len(rows) > limit` and, in semantic mode only, `and offset + limit < MAX_SEMANTIC`; for semantic `offset >= MAX_SEMANTIC` return empty without querying; dedupe `exclude` with `sorted(set(...))`; map unknown-flag `ValueError` to 422; `json.loads` the two string fields; drop `vector`, `n_unclear`, `maybe_*`.
- [ ] **Step 4: Run** `pytest tests -v` -> PASS. Smoke: `uvicorn api.main:app` then `curl -s -XPOST localhost:8000/api/search -H 'content-type: application/json' -d '{"exclude":["dairy"]}'` returns 10 recipes.
- [ ] **Step 5: Commit** `feat(api): flags and paginated search endpoints`

### Task 3: Frontend scaffold, API client and `useSearch`

**Files:**
- Create: `frontend/` (Vite Vue-TS template: `package.json`, `vite.config.ts`, `index.html`, `src/main.ts`), `frontend/src/api.ts`, `frontend/src/useSearch.ts`, `frontend/src/useSearch.test.ts`
- Modify: `.gitignore`

**Interfaces:**
- Consumes: the JSON contract in Task 2.
- Produces in `api.ts`: types `Recipe`, `FlagGroup`, `FlagsResponse`, `SearchParams`, `SearchResponse` (mirroring the contract, camelCase not used: keep API field names); `fetchFlags(): Promise<FlagsResponse>`; `postSearch(p: SearchParams, signal?: AbortSignal): Promise<SearchResponse>`; both throw `Error` on non-2xx.
- Produces in `useSearch.ts`: `useSearch()` returning refs `query`, `selected` (a `Set<string>` ref), `strict`, `recipes` (`Recipe[]`), `hasMore`, `loading`, `loadingMore`, `error` (`string | null`) and functions `submit()`, `toggleFlag(flag: string)`, `applyPreset(flags: string[])`, `setStrict(v: boolean)`, `loadMore()`, `retry()`. `PAGE_SIZE = 10`.
- Vite config: dev server proxy `/api` -> `http://localhost:8000`; vitest environment `node`.

- [ ] **Step 1: Scaffold** with `npm create vite@latest frontend -- --template vue-ts`, remove template demo files, add `vitest`, set `"test": "vitest run"`; add `node_modules/` and `frontend/dist/` to `.gitignore`.
- [ ] **Step 2: Write failing tests** in `useSearch.test.ts` with `vi.mock('./api')` (`postSearch` mocked):
  - `initial load requests offset 0, limit 10, empty query` (call `submit()`; assert params).
  - `loadMore requests the next offset and appends` (page1 ids 1..10, page2 ids 11..20 -> 20 recipes; second call `offset: 10`).
  - `duplicate ids across pages appear once` (page2 repeats id 10).
  - `toggleFlag resets to offset 0 and replaces list`.
  - `applyPreset('vegan flags') plus an already selected 'dairy' leaves dairy once` (`selected.size` correct).
  - `stale response is ignored`: first `postSearch` resolves after second; list shows the second result only.
  - `error sets message and retry re-issues the same request`.
  - `has_more false hides loadMore` (`loadMore()` is a no-op when `hasMore` false or already loading).
- [ ] **Step 3: Run** `npm test` in `frontend/` -> FAIL.
- [ ] **Step 4: Implement** `api.ts` and `useSearch.ts`. Approach: every non-append request gets an incrementing request id and aborts the previous `AbortController`; responses whose id is stale are dropped; appends merge through a `Map<number, Recipe>`; `toggleFlag` and `setStrict` call the reset-and-fetch path; `submit()` trims `query`.
- [ ] **Step 5: Run** `npm test` -> PASS; `npx vue-tsc --noEmit` -> clean.
- [ ] **Step 6: Commit** `feat(frontend): scaffold Vue app with API client and useSearch`

### Task 4: Tokens, search stage, tags, suggestions

**Files:**
- Create: `frontend/src/style.css`, `frontend/src/components/TagChip.vue`, `SearchStage.vue`, `SuggestionTabs.vue`; modify `frontend/src/App.vue`, `src/main.ts` (import CSS)

**Interfaces:**
- Consumes: `useSearch()` and `fetchFlags()` from Task 3.
- Produces: `TagChip` props `{label: string, active: boolean}` emits `toggle`; `SearchStage` props `{query, strict, selected: Set<string>, groups: FlagGroup[], presets: FlagGroup[], loading}` emits `update:query`, `submit`, `toggle-flag(flag)`, `preset(flags)`, `update:strict`; `SuggestionTabs` emits `pick(query: string)`.

- [ ] **Step 1: `style.css`**: CSS variables for every token in Global Constraints, Inter font stack, base reset, the 64px headline recipe, 36px button and 10px control styles, `:focus-visible` outline in signal blue.
- [ ] **Step 2: Build components** per `DESIGN.md`: page shell with 24px gutters and 1px rails; centered headline "Cook around what you can't eat." with gray continuation and a support line (one sentence, concrete verbs); `SearchStage` = white 12px panel on `--stage` with the text input, chips (Presets row, then Allergens, Meats), a labelled Strict checkbox ("Also exclude 'maybe'"), and the charcoal "Search" button; `SuggestionTabs` = tabs Popular / Diets / Allergens, each listing 6 arrow-prefixed starter queries (static array in the component, e.g. "creamy pasta", "high-protein breakfast", "no-bake dessert"). Chips and tabs are real `<button>`s with `aria-pressed` / `role="tab"`.
- [ ] **Step 3: Wire `App.vue`**: call `fetchFlags()` on mount, render `SearchStage` + `SuggestionTabs`; `pick` sets the query and calls `submit()`.
- [ ] **Step 4: Verify** `npm run build` and `npx vue-tsc --noEmit` clean; with API running (`uvicorn api.main:app`) and `npm run dev`, confirm chips render from `/api/flags` and clicking a starter query fires a `POST /api/search` (browser network tab or `curl` against the Vite proxy: `curl -s localhost:5173/api/flags`).
- [ ] **Step 5: Commit** `feat(frontend): search stage, tag chips and starter queries`

### Task 5: Results, recipe panel, states

**Files:**
- Create: `frontend/src/components/ResultList.vue`, `RecipePanel.vue`; modify `frontend/src/App.vue`

**Interfaces:**
- Consumes: `Recipe` from `api.ts`; `recipes`, `hasMore`, `loading`, `loadingMore`, `error`, `loadMore`, `retry` from `useSearch`.
- Produces: `ResultList` props `{recipes, hasMore, loading, loadingMore, error}` emits `open(recipe)`, `more`, `retry`; `RecipePanel` props `{recipe: Recipe | null}` emits `close`.

- [ ] **Step 1: `ResultList`**: ruled rows (1px `--rule` between, no shadows, square edges): title in `card-title`, first 5 `ner` joined by commas in `--support`, small "Free of: ..." badges (label-wash/label-ink) listing the currently selected flags (pass `selected` through as a prop). States: 10 skeleton rows when `loading` and empty; "No recipes match. Try removing a tag." when empty and not loading; error row with a "Try again" secondary button; secondary "Show more" button at the bottom only when `hasMore` (disabled with "Loading…" while `loadingMore`).
- [ ] **Step 2: `RecipePanel`**: right-side panel (12px radius, hairline border), ingredients list, numbered directions, close button; closes on Escape; focus moves into the panel on open and returns on close. Full-width sheet below 768px.
- [ ] **Step 3: Compose in `App.vue`**: list sits under the suggestions; initial `submit()` on mount so browse shows 10 recipes at load.
- [ ] **Step 4: Verify manually** against the real API: (a) load shows 10 recipes; (b) "Show more" appends 10 more, 20 total, no repeats; (c) toggling Vegan refreshes to a new first page; (d) a query like "creamy pasta" plus Dairy shows results with no dairy badge conflict; (e) selecting every allergen shows the empty state; (f) page through to the semantic cap (10 clicks on a query) and confirm the button disappears; (g) stop the API and confirm the error row and retry work. Check at 1440px and 390px widths against the `DESIGN.md` Don'ts (no blue buttons, no heavy shadows, gray heading continuation).
- [ ] **Step 5: Commit** `feat(frontend): paginated results and recipe panel`

### Task 6: Run instructions

**Files:**
- Create: `README.md` (short; none exists)

- [ ] **Step 1: Write README** with exactly: install (`pip install -r requirements.txt`, `cd frontend && npm install`), run API (`uvicorn api.main:app --port 8000` from repo root, requires `embedding/lancedb_data`), run UI (`cd frontend && npm run dev`), test (`pytest tests`, `cd frontend && npm test`).
- [ ] **Step 2: Verify** by following the README commands from a clean shell: both servers start and the page loads at `http://localhost:5173`.
- [ ] **Step 3: Commit** `docs: add run instructions`

---

## Self-review

- **Spec coverage:** flags/presets endpoint (T2), optional-query search with browse (T1, T2), 10-per-page load-more and caps (T1-T3, T5), tags-refresh-list and Strict toggle (T3, T4), starter queries/tabs (T4), results with badges and side panel (T5), loading/empty/error states (T5), duplicates: exact dedup already done, cross-page `Map` (T3), `Set` for tags and `set(exclude)` backend (T2, T3), `DESIGN.md` tokens and mobile check (T4, T5).
- **Spec deviation to note:** the spec said "sort by `id`"; verified LanceDB's default scan is already ascending `id`, so no `order_by` is added.
- **Types:** `Recipe.ner` (lowercase) is used consistently in T2 contract, T3 `api.ts` and T5 `ResultList`.
