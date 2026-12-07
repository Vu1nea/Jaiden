<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { fetchFlags } from './api'
import type { FlagGroup, Recipe } from './api'
import { useSearch } from './useSearch'
import SearchStage from './components/SearchStage.vue'
import SuggestionTabs from './components/SuggestionTabs.vue'
import ResultList from './components/ResultList.vue'
import RecipePanel from './components/RecipePanel.vue'

const search = useSearch()
const { query, selected, strict, recipes, hasMore, loading, loadingMore, error } = search
const openRecipe = ref<Recipe | null>(null)

const groups = ref<FlagGroup[]>([])
const presets = ref<FlagGroup[]>([])
const flagsError = ref<string | null>(null)

onMounted(async () => {
  // Browse mode: an empty query lists the first page of recipes at load.
  search.submit()
  try {
    const res = await fetchFlags()
    groups.value = res.groups
    presets.value = res.presets
  } catch (e) {
    flagsError.value = e instanceof Error ? e.message : String(e)
  }
})

// A fully applied preset toggles off; otherwise its flags are added.
function onPreset(flags: string[]) {
  if (flags.every((f) => selected.value.has(f))) {
    selected.value = new Set([...selected.value].filter((f) => !flags.includes(f)))
    search.applyPreset([])
  } else {
    search.applyPreset(flags)
  }
}

function onPick(q: string) {
  query.value = q
  search.submit()
}
</script>

<template>
  <div class="shell">
    <main class="page">
      <section class="hero">
        <div class="hero-copy">
          <h1 class="t-display headline">
            Cook around what you can't eat.
            <span class="continuation">Keep everything else.</span>
          </h1>
          <p class="t-hero-support support">
            Describe a dish, mark the ingredients to leave out, and get recipes that skip them.
          </p>
        </div>

        <SearchStage
          v-model:query="query"
          :strict="strict"
          :selected="selected"
          :groups="groups"
          :presets="presets"
          :loading="loading"
          @submit="search.submit()"
          @toggle-flag="search.toggleFlag"
          @preset="onPreset"
          @update:strict="search.setStrict"
        />
        <p v-if="flagsError" class="flags-error" role="alert">
          Tags did not load ({{ flagsError }}). Search still works without them.
        </p>
      </section>

      <section class="starters">
        <SuggestionTabs @pick="onPick" />
      </section>

      <section class="results" aria-label="Results">
        <ResultList
          :recipes="recipes"
          :has-more="hasMore"
          :loading="loading"
          :loading-more="loadingMore"
          :error="error"
          :selected="selected"
          @open="openRecipe = $event"
          @more="search.loadMore()"
          @retry="search.retry()"
        />
      </section>
    </main>
    <RecipePanel :recipe="openRecipe" @close="openRecipe = null" />
  </div>
</template>

<style scoped>
.shell {
  max-width: var(--shell-max);
  margin: 0 auto;
  padding: 0 var(--gutter);
}

.page {
  min-height: 100vh;
  border-left: 1px solid var(--rule);
  border-right: 1px solid var(--rule);
}

.hero {
  padding: 96px var(--gutter) 64px;
  background:
    radial-gradient(70% 55% at 50% 0%, var(--canvas) 0%, rgba(255, 255, 255, 0) 100%),
    radial-gradient(90% 80% at 50% 100%, rgba(230, 236, 255, 0.4) 0%, rgba(188, 203, 255, 0.4) 45%, rgba(134, 160, 238, 0.4) 100%);
  border-bottom: 1px solid var(--rule);
}

.hero-copy {
  max-width: 805px;
  margin: 0 auto 64px;
  text-align: center;
}

.headline {
  text-wrap: balance;
}

.support {
  max-width: 486px;
  margin: 36px auto 0;
}

.flags-error {
  max-width: var(--stage-max);
  margin: 12px auto 0;
  font-size: 14px;
  line-height: 20px;
  color: var(--tertiary);
}

.starters {
  padding: 64px var(--gutter);
}

.results {
  padding: 0 var(--gutter);
}

@media (max-width: 640px) {
  .hero {
    padding: 56px 8px 40px;
  }

  .hero-copy {
    margin-bottom: 40px;
  }

  .support {
    margin-top: 20px;
  }

  .starters {
    padding: 40px 16px;
  }

  .results {
    padding: 0 16px;
  }
}
</style>
