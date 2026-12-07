<script setup lang="ts">
import { nextTick, ref, useId } from 'vue'

defineEmits<{ pick: [query: string, flags: string[]] }>()

interface Starter {
  label: string
  q: string
  flags?: string[]
}

const plain = (q: string): Starter => ({ label: q, q })

const TABS: { label: string; starters: Starter[] }[] = [
  {
    label: 'Popular',
    starters: [
      'creamy pasta',
      'one-pan chicken dinner',
      'chocolate chip cookies',
      'slow cooker chili',
      'lemon garlic salmon',
      'banana bread',
    ].map(plain),
  },
  {
    label: 'Diets',
    starters: [
      plain('high-protein breakfast'),
      { label: 'Lasagna, vegetarian', q: 'lasagna', flags: ['meat', 'pork', 'beef', 'fish', 'shellfish'] },
      plain('low-carb dinner'),
      { label: 'Curry, vegan', q: 'curry', flags: ['meat', 'pork', 'beef', 'fish', 'shellfish', 'dairy', 'egg'] },
      { label: 'Burgers, meatless', q: 'burgers', flags: ['meat', 'pork', 'beef', 'fish', 'shellfish'] },
      plain('light summer salad'),
    ],
  },
  {
    label: 'Allergens',
    starters: [
      plain('no-bake dessert'),
      { label: 'Pancakes, egg-free', q: 'pancakes', flags: ['egg'] },
      { label: 'Mac and cheese, dairy-free', q: 'mac and cheese', flags: ['dairy'] },
      { label: 'Granola bars, nut-free', q: 'granola bars', flags: ['tree_nut', 'peanut'] },
      { label: 'Bread, gluten-free', q: 'bread', flags: ['gluten'] },
      { label: 'Stir fry, soy-free', q: 'stir fry', flags: ['soy'] },
    ],
  },
]

const id = useId()
const active = ref(0)
const tabEls = ref<HTMLButtonElement[]>([])

function select(i: number, focus = false) {
  active.value = (i + TABS.length) % TABS.length
  if (focus) nextTick(() => tabEls.value[active.value]?.focus())
}

function onKey(e: KeyboardEvent) {
  const moves: Record<string, number> = {
    ArrowRight: active.value + 1,
    ArrowLeft: active.value - 1,
    Home: 0,
    End: TABS.length - 1,
  }
  const next = moves[e.key]
  if (next === undefined) return
  e.preventDefault()
  select(next, true)
}
</script>

<template>
  <section class="suggestions" :aria-labelledby="`${id}-title`">
    <div class="head">
      <h2 :id="`${id}-title`" class="t-overline title">Start with</h2>
      <div class="tabs" role="tablist" aria-label="Starter queries" @keydown="onKey">
        <button
          v-for="(tab, i) in TABS"
          :key="tab.label"
          ref="tabEls"
          type="button"
          role="tab"
          class="tab"
          :id="`${id}-tab-${i}`"
          :aria-selected="i === active"
          :aria-controls="`${id}-panel`"
          :tabindex="i === active ? 0 : -1"
          @click="select(i)"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>
    <ul :id="`${id}-panel`" class="list" role="tabpanel" :aria-labelledby="`${id}-tab-${active}`">
      <li v-for="st in TABS[active].starters" :key="st.label">
        <button type="button" class="query" @click="$emit('pick', st.q, st.flags ?? [])">
          <span class="arrow" aria-hidden="true">&rarr;</span>
          {{ st.label }}
        </button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.suggestions {
  width: 100%;
  max-width: var(--stage-max);
  margin: 0 auto;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--rule);
}

.title {
  color: var(--tertiary);
}

.tabs {
  display: flex;
  gap: 4px;
}

.tab {
  height: 32px;
  padding: 0 12px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-control);
  color: var(--support);
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.005em;
  transition:
    background-color 0.3s var(--ease-control),
    color 0.3s var(--ease-control);
}

.tab:hover {
  background: var(--stage);
  color: var(--ink);
}

.tab[aria-selected='true'] {
  background: var(--stage);
  color: var(--ink);
  border-color: var(--rule);
}

.list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.list li {
  border-bottom: 1px solid var(--weak-rule);
}

.query {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 48px;
  padding: 12px 12px 12px 0;
  background: none;
  border: 0;
  color: var(--secondary-ink);
  font-size: 15px;
  line-height: 22px;
  text-align: left;
  transition: color 0.3s var(--ease-control);
}

.arrow {
  color: var(--muted);
  transition:
    color 0.3s var(--ease-control),
    transform 0.3s var(--ease-control);
}

.query:hover {
  color: var(--ink);
}

.query:hover .arrow {
  color: var(--blue);
  transform: translateX(2px);
}

@media (max-width: 768px) {
  .list {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 480px) {
  .head {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
