import pytest

from search import search

BAD = ['dairy', 'gluten', 'maybe_dairy', 'maybe_gluten']


def test_browse_respects_exclude():
    rows = search('', exclude=['dairy', 'gluten'], k=10)
    assert len(rows) == 10
    for r in rows:
        assert not any(r[c] for c in BAD)


def test_whitespace_query_is_browse():
    rows = search('   ', k=3)
    assert len(rows) == 3
    assert all('_distance' not in r for r in rows)


def test_browse_offset_pages_dont_overlap():
    a = [r['id'] for r in search('', k=10, offset=0)]
    b = [r['id'] for r in search('', k=10, offset=10)]
    assert not set(a) & set(b)
    assert a == sorted(a)


def test_semantic_offset_pages_dont_overlap():
    a = search('creamy pasta', exclude=['dairy'], k=10, offset=0)
    b = search('creamy pasta', exclude=['dairy'], k=10, offset=10)
    assert not {r['id'] for r in a} & {r['id'] for r in b}
    assert all('_distance' in r for r in a + b)


def test_unknown_flag_raises():
    with pytest.raises(ValueError):
        search('x', exclude=['nope'])
