<script setup lang="ts">
import { useId } from 'vue'
import type { FlagGroup } from '../api'
import TagChip from './TagChip.vue'

const props = defineProps<{
  query: string
  strict: boolean
  selected: Set<string>
  groups: FlagGroup[]
  presets: FlagGroup[]
  loading: boolean
}>()

defineEmits<{
  'update:query': [value: string]
  submit: []
  'toggle-flag': [flag: string]
  preset: [flags: string[]]
  'update:strict': [value: boolean]
}>()

const id = useId()

/** 'tree_nut' -> 'Tree nut' */
function flagLabel(flag: string) {
  const words = flag.replace(/_/g, ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

function presetActive(flags: string[]) {
  return flags.length > 0 && flags.every((f) => props.selected.has(f))
}
</script>

<template>
  <div class="stage">
    <form class="panel" role="search" :aria-busy="loading" @submit.prevent="$emit('submit')">
      <div class="search-row">
        <label :for="`${id}-q`" class="sr-only">Search recipes</label>
        <input
          :id="`${id}-q`"
          class="control search-input"
          type="search"
          autocomplete="off"
          placeholder="Describe a dish"
          :value="query"
          @input="$emit('update:query', ($event.target as HTMLInputElement).value)"
        />
        <button type="submit" class="btn btn-primary">Search</button>
      </div>

      <div class="filters">
        <div v-if="presets.length" class="filter-row" role="group" :aria-labelledby="`${id}-presets`">
          <span :id="`${id}-presets`" class="t-overline row-label">Diets</span>
          <div class="chips">
            <TagChip
              v-for="p in presets"
              :key="p.label"
              :label="p.label"
              :active="presetActive(p.flags)"
              @toggle="$emit('preset', p.flags)"
            />
          </div>
        </div>

        <div
          v-for="(g, gi) in groups"
          :key="g.label"
          class="filter-row"
          role="group"
          :aria-labelledby="`${id}-group-${gi}`"
        >
          <span :id="`${id}-group-${gi}`" class="t-overline row-label">{{ g.label }}</span>
          <div class="chips">
            <TagChip
              v-for="f in g.flags"
              :key="f"
              :label="flagLabel(f)"
              :active="selected.has(f)"
              @toggle="$emit('toggle-flag', f)"
            />
          </div>
        </div>

        <div class="strict-row">
          <label class="strict">
            <input
              type="checkbox"
              :checked="strict"
              :aria-describedby="`${id}-strict-hint`"
              @change="$emit('update:strict', ($event.target as HTMLInputElement).checked)"
            />
            Also exclude 'maybe'
          </label>
          <span :id="`${id}-strict-hint`" class="hint">
            Skips recipes where an ingredient might contain a tagged item.
          </span>
        </div>
      </div>
    </form>
  </div>
</template>

<style scoped>
.stage {
  width: 100%;
  max-width: var(--stage-max);
  margin: 0 auto;
  padding: 16px;
  background: var(--stage);
  border-radius: var(--radius-frame);
  box-shadow: var(--shadow-frame);
}

.panel {
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: var(--radius-panel);
}

.search-row {
  display: flex;
  gap: 8px;
  padding: 24px;
}

.search-input {
  flex: 1;
  min-width: 0;
  height: 36px;
}

.filters {
  border-top: 1px solid var(--weak-rule);
  padding: 8px 24px 0;
}

.filter-row {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr);
  align-items: start;
  gap: 12px;
  padding: 12px 0;
}

.filter-row + .filter-row {
  border-top: 1px solid var(--weak-rule);
}

.row-label {
  padding-top: 9px;
  color: var(--tertiary);
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.strict-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 12px;
  margin: 0 -24px;
  padding: 14px 24px;
  border-top: 1px solid var(--rule);
  background: var(--chapter);
  border-radius: 0 0 var(--radius-panel) var(--radius-panel);
}

.strict {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  line-height: 20px;
  color: var(--secondary-ink);
  cursor: pointer;
}

.strict input {
  width: 16px;
  height: 16px;
  margin: 0;
  accent-color: var(--button);
}

.hint {
  font-size: 14px;
  line-height: 20px;
  color: var(--support);
}

@media (max-width: 640px) {
  .stage {
    padding: 8px;
  }

  .search-row {
    padding: 16px;
  }

  .filters {
    padding: 4px 16px 0;
  }

  .filter-row {
    grid-template-columns: 1fr;
    gap: 8px;
  }

  .row-label {
    padding-top: 0;
  }

  .strict-row {
    margin: 0 -16px;
    padding: 12px 16px;
  }
}
</style>
