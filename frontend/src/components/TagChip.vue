<script setup lang="ts">
defineProps<{ label: string; active: boolean }>()
defineEmits<{ toggle: [] }>()
</script>

<template>
  <button type="button" class="chip" :aria-pressed="active" @click="$emit('toggle')">
    <svg v-if="active" class="chip-mark" viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
      <circle cx="7" cy="7" r="5.5" />
      <path d="M3.2 10.8 10.8 3.2" />
    </svg>
    {{ label }}
  </button>
</template>

<style scoped>
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 10px;
  background: var(--canvas);
  color: var(--dark-edge);
  border: 1px solid var(--control-edge);
  border-radius: var(--radius-control);
  font-size: 14px;
  line-height: 20px;
  letter-spacing: -0.005em;
  white-space: nowrap;
  transition:
    background-color 0.3s var(--ease-control),
    border-color 0.3s var(--ease-control),
    color 0.3s var(--ease-control);
}

.chip:hover {
  border-color: var(--tertiary);
}

.chip:active {
  background: var(--stage);
}

.chip[aria-pressed='true'] {
  background: var(--label-wash);
  color: var(--label-ink);
  border-color: var(--blue);
}

.chip-mark {
  fill: none;
  stroke: currentColor;
  stroke-width: 1.1;
  stroke-linecap: round;
}
</style>
