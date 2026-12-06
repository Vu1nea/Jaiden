import pytest
from fastapi.testclient import TestClient

from api.main import app
from build_tags import FLAGS


@pytest.fixture(scope='module')
def client():
    with TestClient(app) as c:
        yield c


def post(client, **body):
    return client.post('/api/search', json=body)


def test_flags_shape(client):
    data = client.get('/api/flags').json()
    names = [f for g in data['groups'] for f in g['flags']]
    assert sorted(names) == sorted(FLAGS)
    vegan = next(p for p in data['presets'] if p['label'] == 'Vegan')
    assert {'dairy', 'egg'} <= set(vegan['flags'])


def test_browse_default_page(client):
    r = post(client)
    assert r.status_code == 200
    data = r.json()
    assert len(data['results']) == 10
    assert data['has_more'] is True
    for rec in data['results']:
        assert 'vector' not in rec
        assert rec['score'] is None


def test_pages_dont_overlap(client):
    a = {r['id'] for r in post(client, offset=0).json()['results']}
    b = {r['id'] for r in post(client, offset=10).json()['results']}
    assert a and b and not (a & b)


def test_exclude_is_honoured_and_deduped(client):
    r = post(client, exclude=['dairy', 'dairy'])
    assert r.status_code == 200
    for rec in r.json()['results']:
        assert 'dairy' not in rec['flags']


def test_semantic_scores(client):
    results = post(client, query='creamy pasta').json()['results']
    assert results
    assert all(isinstance(r['score'], float) for r in results)


def test_whitespace_query_is_browse(client):
    results = post(client, query='   ').json()['results']
    assert results and all(r['score'] is None for r in results)


def test_semantic_cap(client):
    r = post(client, query='pasta', offset=100).json()
    assert r == {'results': [], 'has_more': False}
    assert post(client, query='pasta', offset=90).json()['has_more'] is False


def test_unknown_flag_422(client):
    assert post(client, exclude=['bogus']).status_code == 422


@pytest.mark.parametrize('limit', [0, 51])
def test_limit_bounds_422(client, limit):
    assert post(client, limit=limit).status_code == 422


def test_negative_offset_422(client):
    assert post(client, offset=-1).status_code == 422


def test_ingredients_are_lists(client):
    for rec in post(client).json()['results']:
        for key in ('ingredients', 'directions'):
            assert isinstance(rec[key], list) and rec[key]
            assert all(isinstance(s, str) for s in rec[key])
