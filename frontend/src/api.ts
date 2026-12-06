export interface Recipe {
  id: number
  title: string
  ner: string[]
  ingredients: string[]
  directions: string[]
  flags: string[]
  score: number | null
}

export interface FlagGroup {
  label: string
  flags: string[]
}

export interface FlagsResponse {
  groups: FlagGroup[]
  presets: FlagGroup[]
}

export interface SearchParams {
  query: string
  exclude: string[]
  strict: boolean
  limit: number
  offset: number
}

export interface SearchResponse {
  results: Recipe[]
  has_more: boolean
}

export async function fetchFlags(): Promise<FlagsResponse> {
  const res = await fetch('/api/flags')
  if (!res.ok) throw new Error(`Request failed (${res.status})`)
  return res.json()
}

export async function postSearch(p: SearchParams, signal?: AbortSignal): Promise<SearchResponse> {
  const res = await fetch('/api/search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(p),
    signal,
  })
  if (!res.ok) throw new Error(`Request failed (${res.status})`)
  return res.json()
}
