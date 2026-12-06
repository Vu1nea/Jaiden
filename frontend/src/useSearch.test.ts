import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { Recipe, SearchResponse } from './api'
import { postSearch } from './api'
import { PAGE_SIZE, useSearch } from './useSearch'

vi.mock('./api')

const mock = vi.mocked(postSearch)

function recipe(id: number): Recipe {
  return { id, title: `r${id}`, ner: [], ingredients: [], directions: [], flags: [], score: null }
}
function page(ids: number[], has_more = false): SearchResponse {
  return { results: ids.map(recipe), has_more }
}
const range = (a: number, b: number) => Array.from({ length: b - a + 1 }, (_, i) => a + i)
const ids = (s: ReturnType<typeof useSearch>) => s.recipes.value.map((r) => r.id)

beforeEach(() => {
  mock.mockReset()
})

describe('useSearch', () => {
  it('initial load requests offset 0, limit 10, empty query', async () => {
    mock.mockResolvedValue(page([1]))
    const s = useSearch()
    await s.submit()
    expect(PAGE_SIZE).toBe(10)
    expect(mock.mock.calls[0][0]).toEqual({
      query: '', exclude: [], strict: true, limit: 10, offset: 0,
    })
    expect(ids(s)).toEqual([1])
  })

  it('loadMore requests the next offset and appends', async () => {
    mock.mockResolvedValueOnce(page(range(1, 10), true))
    mock.mockResolvedValueOnce(page(range(11, 20)))
    const s = useSearch()
    await s.submit()
    await s.loadMore()
    expect(mock.mock.calls[1][0].offset).toBe(10)
    expect(s.recipes.value).toHaveLength(20)
    expect(s.hasMore.value).toBe(false)
  })

  it('duplicate ids across pages appear once', async () => {
    mock.mockResolvedValueOnce(page(range(1, 10), true))
    mock.mockResolvedValueOnce(page(range(10, 19)))
    const s = useSearch()
    await s.submit()
    await s.loadMore()
    expect(ids(s)).toEqual(range(1, 19))
  })

  it('toggleFlag resets to offset 0 and replaces list', async () => {
    mock.mockResolvedValueOnce(page(range(1, 10), true))
    mock.mockResolvedValueOnce(page(range(11, 12)))
    const s = useSearch()
    await s.submit()
    await s.toggleFlag('dairy')
    expect(mock.mock.calls[1][0].offset).toBe(0)
    expect(mock.mock.calls[1][0].exclude).toEqual(['dairy'])
    expect(ids(s)).toEqual([11, 12])
    mock.mockResolvedValueOnce(page([1]))
    await s.toggleFlag('dairy')
    expect(s.selected.value.size).toBe(0)
  })

  it('applyPreset with an already selected dairy leaves dairy once', async () => {
    mock.mockResolvedValue(page([1]))
    const s = useSearch()
    await s.toggleFlag('dairy')
    await s.applyPreset(['meat', 'dairy', 'egg'])
    expect(s.selected.value.size).toBe(3)
    expect([...s.selected.value].filter((f) => f === 'dairy')).toHaveLength(1)
    expect(mock.mock.calls.at(-1)![0].exclude.sort()).toEqual(['dairy', 'egg', 'meat'])
  })

  it('stale response is ignored', async () => {
    let resolveFirst!: (r: SearchResponse) => void
    mock.mockImplementationOnce(() => new Promise((res) => { resolveFirst = res }))
    mock.mockResolvedValueOnce(page([2]))
    const s = useSearch()
    const first = s.submit()
    await s.toggleFlag('egg')
    resolveFirst(page([1]))
    await first
    expect(ids(s)).toEqual([2])
    expect(s.loading.value).toBe(false)
  })

  it('error sets message and retry re-issues the same request', async () => {
    mock.mockRejectedValueOnce(new Error('boom'))
    mock.mockResolvedValueOnce(page([1]))
    const s = useSearch()
    s.query.value = 'soup'
    await s.submit()
    expect(s.error.value).toBe('boom')
    await s.retry()
    expect(mock.mock.calls[1][0]).toEqual(mock.mock.calls[0][0])
    expect(s.error.value).toBeNull()
    expect(ids(s)).toEqual([1])
  })

  it('has_more false makes loadMore a no-op', async () => {
    mock.mockResolvedValue(page([1], false))
    const s = useSearch()
    await s.submit()
    await s.loadMore()
    expect(mock).toHaveBeenCalledTimes(1)
  })

  it('loadMore is a no-op while loading', async () => {
    let resolve!: (r: SearchResponse) => void
    mock.mockImplementationOnce(() => new Promise((res) => { resolve = res }))
    const s = useSearch()
    const p = s.submit()
    await s.loadMore()
    expect(mock).toHaveBeenCalledTimes(1)
    resolve(page([1], true))
    await p
  })
})
