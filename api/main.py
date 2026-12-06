"""FastAPI wrapper around embedding/search.py."""
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'embedding'))

from fastapi import FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

import search as search_mod  # noqa: E402
from build_tags import FLAGS  # noqa: E402

MAX_SEMANTIC = 100

VEGETARIAN = ['meat', 'pork', 'beef', 'fish', 'shellfish']
GROUPS = [
    {'label': 'Allergens', 'flags': ['tree_nut', 'peanut', 'dairy', 'gluten', 'egg', 'soy', 'fish', 'shellfish', 'sesame']},
    {'label': 'Meats', 'flags': ['meat', 'pork', 'beef']},
]
PRESETS = [
    {'label': 'Vegetarian', 'flags': VEGETARIAN},
    {'label': 'Vegan', 'flags': VEGETARIAN + ['dairy', 'egg']},
]

Flag = Literal[tuple(FLAGS)]


class SearchRequest(BaseModel):
    query: str = ''
    exclude: list[Flag] = []
    strict: bool = True
    limit: int = Field(10, ge=1, le=50)
    offset: int = Field(0, ge=0)


class Recipe(BaseModel):
    id: int
    title: str
    ner: list[str]
    ingredients: list[str]
    directions: list[str]
    flags: list[str]
    score: Optional[float]


class SearchResponse(BaseModel):
    results: list[Recipe]
    has_more: bool


@asynccontextmanager
async def lifespan(app):
    search_mod._model()
    search_mod._table()
    yield


app = FastAPI(lifespan=lifespan)


def to_recipe(row):
    dist = row.get('_distance')
    return Recipe(
        id=row['id'],
        title=row['title'],
        ner=list(row['NER']),
        ingredients=json.loads(row['ingredients']),
        directions=json.loads(row['directions']),
        flags=[f for f in FLAGS if row[f]],
        score=None if dist is None else 1 - float(dist),
    )


@app.get('/api/flags')
def flags():
    return {'groups': GROUPS, 'presets': PRESETS}


@app.post('/api/search', response_model=SearchResponse)
def run_search(req: SearchRequest):
    semantic = bool(req.query.strip())
    if semantic and req.offset >= MAX_SEMANTIC:
        return SearchResponse(results=[], has_more=False)
    limit = min(req.limit, MAX_SEMANTIC - req.offset) if semantic else req.limit
    try:
        rows = search_mod.search(
            req.query, exclude=sorted(set(req.exclude)), strict=req.strict,
            k=limit + 1, offset=req.offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    has_more = len(rows) > limit
    if semantic:
        has_more = has_more and req.offset + req.limit < MAX_SEMANTIC
    return SearchResponse(results=[to_recipe(r) for r in rows[:limit]], has_more=has_more)
