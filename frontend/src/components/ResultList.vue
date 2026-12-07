<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Recipe } from '../api'
import { PAGE_SIZE } from '../useSearch'
import { flagLabel } from '../flags'

const props = defineProps<{
  recipes: Recipe[]
  hasMore: boolean
  loading: boolean
  loadingMore: boolean
  error: string | null
  selected: Set<string>
}>()

const emit = defineEmits<{
  open: [recipe: Recipe]
  more: []
  retry: []
}>()

// Badges describe the filters the shown rows were fetched with. Snapshot the
// selection whenever a response lands, so rows left over from a failed or
// in-flight refresh never claim to be free of flags they were not filtered on.
const freeOf = ref<string[]>([])
watch(
  () => props.recipes,
  () => {
    freeOf.value = [...props.selected].map(flagLabel)
  },
  { immediate: true },
)
const showSkeleton = computed(() => props.loading && props.recipes.length === 0)
const showEmpty = computed(
  () => !props.loading && !props.error && props.recipes.length === 0,
)
// After a failed request, hasMore and the paging offset may describe a different
// filter set, so "Show more" is withheld until a request succeeds again.
const showMore = computed(() => props.hasMore && !props.error && !props.loading)

// Some browsers (Safari) do not focus a clicked button; focus it so the panel
// can hand focus back to this row when it closes.
function onOpen(r: Recipe, e: MouseEvent) {
  ;(e.currentTarget as HTMLElement).focus()
  emit('open', r)
}

function preview(r: Recipe) {
  return r.ner.slice(0, 5).join(', ')
}
</script>

<template>
  <div class="results-list" :aria-busy="loading || loadingMore">
    <div class="head">
      <h2 class="t-overline title">Recipes</h2>
      <p class="count" aria-live="polite">
        <template v-if="loading">Searching…</template>
        <template v-else-if="error && recipes.length">Showing earlier results</template>
        <template v-else-if="recipes.length">
          {{ recipes.length }} shown<template v-if="hasMore && !error">, more available</template>
        </template>
      </p>
    </div>

    <ul v-if="showSkeleton" class="rows" aria-hidden="true">
      <li v-for="n in PAGE_SIZE" :key="n" class="row skeleton">
        <span class="bar bar-title" />
        <span class="bar bar-line" />
      </li>
    </ul>

    <ul v-else-if="recipes.length" class="rows" :class="{ stale: loading }">
      <li v-for="r in recipes" :key="r.id">
        <button
          type="button"
          class="row row-button"
          @click="onOpen(r, $event)"
        >
          <span class="row-title">{{ r.title }}</span>
          <span v-if="r.ner.length" class="row-ner">{{ preview(r) }}</span>
          <span v-if="freeOf.length" class="badges">
            <span class="free-label">Free of</span>
            <span v-for="f in freeOf" :key="f" class="badge">{{ f }}</span>
          </span>
        </button>
      </li>
    </ul>

    <p v-if="showEmpty" class="state">No recipes match. Try removing a tag.</p>

    <div v-if="error" class="state state-error" role="alert">
      <span>Something went wrong loading recipes ({{ error }}).</span>
      <button type="button" class="btn btn-secondary" @click="$emit('retry')">Try again</button>
    </div>

    <div v-else-if="showMore" class="more">
      <button
        type="button"
        class="btn btn-secondary"
        :disabled="loadingMore"
        @click="$emit('more')"
      >
        {{ loadingMore ? 'Loading…' : 'Show more' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.results-list {
  width: 100%;
  max-width: var(--stage-max);
  margin: 0 auto;
  padding-bottom: 96px;
}

.head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--rule);
}

.title {
  color: var(--tertiary);
}

.count {
  font-size: 14px;
  line-height: 20px;
  color: var(--support);
}

.rows {
  transition: opacity 0.3s var(--ease-control);
}

.rows.stale {
  opacity: 0.5;
}

.rows > li {
  border-bottom: 1px solid var(--rule);
}

.row {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  width: 100%;
  padding: 16px 0;
}

.row-button {
  background: none;
  border: 0;
  border-radius: 0;
  text-align: left;
  color: var(--ink);
  transition: background-color 0.3s var(--ease-control);
}

.row-button:hover {
  background: var(--chapter);
}

.row-title {
  font-size: 18px;
  line-height: 24px;
  letter-spacing: -0.01em;
  color: var(--ink);
}

.row-ner {
  font-size: 14px;
  line-height: 20px;
  color: var(--support);
}

.badges {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 6px;
}

.free-label {
  align-self: center;
  margin-right: 2px;
  font-size: 12px;
  line-height: 16px;
  color: var(--support);
}

.badge {
  display: inline-flex;
  align-items: center;
  height: 24px;
  padding: 0 6px;
  border-radius: var(--radius-tag);
  background: var(--label-wash);
  color: var(--label-ink);
  font-size: 12px;
  line-height: 16px;
}

.skeleton {
  gap: 10px;
  padding: 20px 0;
}

.bar {
  display: block;
  height: 12px;
  border-radius: 4px;
  background: var(--stage);
  animation: pulse 1.4s ease-in-out infinite;
}

.bar-title {
  width: 42%;
  height: 16px;
}

.bar-line {
  width: 64%;
}

@keyframes pulse {
  50% {
    opacity: 0.5;
  }
}

.state {
  padding: 32px 0;
  font-size: 16px;
  line-height: 22px;
  color: var(--tertiary);
  border-bottom: 1px solid var(--rule);
}

.state-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 20px 0;
}

.more {
  display: flex;
  justify-content: center;
  padding-top: 24px;
}

.more .btn:disabled {
  cursor: progress;
  color: var(--support);
  border-color: var(--rule);
}

@media (max-width: 640px) {
  .row-title {
    font-size: 16px;
    line-height: 22px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .bar {
    animation: none;
  }
}
</style>
