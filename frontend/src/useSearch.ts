import { ref } from 'vue'
import { postSearch } from './api'
import type { Recipe, SearchParams } from './api'

export const PAGE_SIZE = 10

export function useSearch() {
  const query = ref('')
  const selected = ref<Set<string>>(new Set())
  const strict = ref(true)
  const recipes = ref<Recipe[]>([])
  const hasMore = ref(false)
  const loading = ref(false)
  const loadingMore = ref(false)
  const error = ref<string | null>(null)

  let requestId = 0
  let controller: AbortController | null = null
  // Params of the in-flight/last request, used by retry().
  let lastParams: SearchParams | null = null
  let lastAppend = false
  // Query applied by the last non-append request; pages append against it.
  let activeQuery = ''
  // Server-side offset of the next page (recipes.length would drift after de-duplication).
  let nextOffset = 0

  function buildParams(q: string, offset: number): SearchParams {
    return {
      query: q,
      exclude: [...selected.value],
      strict: strict.value,
      limit: PAGE_SIZE,
      offset,
    }
  }

  async function run(params: SearchParams, append: boolean) {
    lastParams = params
    lastAppend = append
    const id = ++requestId
    if (append) {
      loadingMore.value = true
    } else {
      controller?.abort()
      loading.value = true
      loadingMore.value = false
    }
    const ctl = new AbortController()
    if (!append) controller = ctl
    error.value = null
    try {
      const res = await postSearch(params, ctl.signal)
      if (id !== requestId) return
      if (append) {
        const merged = new Map<number, Recipe>(recipes.value.map((r) => [r.id, r]))
        for (const r of res.results) if (!merged.has(r.id)) merged.set(r.id, r)
        recipes.value = [...merged.values()]
      } else {
        recipes.value = res.results
      }
      nextOffset = params.offset + res.results.length
      hasMore.value = res.has_more
    } catch (e) {
      if (id !== requestId) return
      error.value = e instanceof Error ? e.message : String(e)
    } finally {
      if (id === requestId) {
        loading.value = false
        loadingMore.value = false
      }
    }
  }

  function reset() {
    return run(buildParams(activeQuery, 0), false)
  }

  function submit() {
    query.value = query.value.trim()
    activeQuery = query.value
    return reset()
  }

  function toggleFlag(flag: string) {
    const next = new Set(selected.value)
    if (!next.delete(flag)) next.add(flag)
    selected.value = next
    return reset()
  }

  function applyPreset(flags: string[]) {
    selected.value = new Set([...selected.value, ...flags])
    return reset()
  }

  function setStrict(v: boolean) {
    strict.value = v
    return reset()
  }

  async function loadMore() {
    if (!hasMore.value || loading.value || loadingMore.value) return
    await run(buildParams(activeQuery, nextOffset), true)
  }

  async function retry() {
    if (!lastParams) return
    await run(lastParams, lastAppend)
  }

  return {
    query, selected, strict, recipes, hasMore, loading, loadingMore, error,
    submit, toggleFlag, applyPreset, setStrict, loadMore, retry,
  }
}
