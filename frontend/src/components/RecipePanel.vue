<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import type { Recipe } from '../api'

const props = defineProps<{ recipe: Recipe | null }>()
const emit = defineEmits<{ close: [] }>()

const id = useId()
const panel = ref<HTMLElement | null>(null)
const closeBtn = ref<HTMLButtonElement | null>(null)
// Element that had focus when the panel opened; focus returns there on close.
let returnTo: HTMLElement | null = null

watch(
  () => props.recipe,
  async (next, prev) => {
    if (next && !prev) {
      returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null
      document.body.style.overflow = 'hidden'
      await nextTick()
      closeBtn.value?.focus()
    } else if (next && prev) {
      await nextTick()
      panel.value?.querySelector('.body')?.scrollTo(0, 0)
    } else if (!next && prev) {
      document.body.style.overflow = ''
      const target = returnTo
      returnTo = null
      await nextTick()
      if (target?.isConnected) target.focus()
    }
  },
)

onBeforeUnmount(() => {
  document.body.style.overflow = ''
})

/** Escape closes; Tab stays inside the dialog. */
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    e.preventDefault()
    emit('close')
    return
  }
  if (e.key !== 'Tab' || !panel.value) return
  const focusable = panel.value.querySelectorAll<HTMLElement>('button, [tabindex="0"]')
  if (!focusable.length) return
  const first = focusable[0]
  const last = focusable[focusable.length - 1]
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault()
    last.focus()
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault()
    first.focus()
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="recipe" class="overlay" @keydown="onKeydown">
      <div class="scrim" aria-hidden="true" @click="emit('close')" />
      <aside
        ref="panel"
        class="panel"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="`${id}-title`"
      >
        <header class="panel-head">
          <h2 :id="`${id}-title`" class="title">{{ recipe.title }}</h2>
          <button ref="closeBtn" type="button" class="btn btn-secondary close" @click="emit('close')">
            Close
          </button>
        </header>

        <div class="body" tabindex="0" :aria-labelledby="`${id}-title`">
          <section class="block" :aria-labelledby="`${id}-ing`">
            <h3 :id="`${id}-ing`" class="t-overline block-title">Ingredients</h3>
            <ul class="ingredients">
              <li v-for="(item, i) in recipe.ingredients" :key="i">{{ item }}</li>
            </ul>
          </section>

          <section class="block" :aria-labelledby="`${id}-dir`">
            <h3 :id="`${id}-dir`" class="t-overline block-title">Directions</h3>
            <ol class="directions">
              <li v-for="(step, i) in recipe.directions" :key="i">
                <span class="step-num" aria-hidden="true">{{ i + 1 }}</span>
                <span>{{ step }}</span>
              </li>
            </ol>
          </section>
        </div>
      </aside>
    </div>
  </Teleport>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
}

.scrim {
  position: absolute;
  inset: 0;
  background: rgba(28, 29, 31, 0.16);
}

.panel {
  position: absolute;
  top: 24px;
  right: 24px;
  bottom: 24px;
  display: flex;
  flex-direction: column;
  width: min(480px, calc(100vw - 48px));
  background: var(--canvas);
  border: 1px solid var(--rule);
  border-radius: var(--radius-panel);
  box-shadow:
    rgba(28, 40, 64, 0.08) 0 6px 20px -2px,
    rgba(28, 40, 64, 0.06) 0 2px 6px 0;
  overflow: hidden;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 20px 24px;
  border-bottom: 1px solid var(--rule);
}

.title {
  font-size: 20px;
  line-height: 26px;
  font-weight: 500;
  letter-spacing: -0.01em;
  color: var(--ink);
}

.close {
  flex: none;
}

.body {
  flex: 1;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 8px 24px 32px;
}

.body:focus-visible {
  outline-offset: -2px;
}

.block {
  padding-top: 20px;
}

.block-title {
  padding-bottom: 8px;
  color: var(--tertiary);
  border-bottom: 1px solid var(--rule);
}

.ingredients li {
  padding: 8px 0;
  font-size: 15px;
  line-height: 22px;
  color: var(--secondary-ink);
  border-bottom: 1px solid var(--weak-rule);
}

.directions li {
  display: grid;
  grid-template-columns: 24px minmax(0, 1fr);
  gap: 8px;
  padding: 10px 0;
  font-size: 15px;
  line-height: 22px;
  color: var(--secondary-ink);
  border-bottom: 1px solid var(--weak-rule);
}

.step-num {
  color: var(--label-ink);
  font-variant-numeric: tabular-nums;
}

@media (max-width: 768px) {
  .panel {
    top: 48px;
    right: 0;
    bottom: 0;
    left: 0;
    width: 100%;
    border-width: 1px 0 0;
    border-radius: var(--radius-panel) var(--radius-panel) 0 0;
  }

  .panel-head {
    padding: 16px;
  }

  .body {
    padding: 4px 16px 24px;
  }
}
</style>
