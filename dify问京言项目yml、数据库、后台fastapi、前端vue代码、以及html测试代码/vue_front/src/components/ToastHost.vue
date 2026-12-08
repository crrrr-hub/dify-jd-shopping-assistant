<script setup>
import { toasts, dismissToast } from '@/composables/useToast'
import AppIcon from './AppIcon.vue'

const ICONS = { info: 'info', success: 'check', warn: 'alert', error: 'alert' }
</script>

<template>
  <Teleport to="body">
    <div class="toast-host">
      <TransitionGroup name="toast">
        <button
          v-for="t in toasts"
          :key="t.id"
          class="toast"
          :class="`toast--${t.type}`"
          @click="dismissToast(t.id)"
        >
          <AppIcon :name="ICONS[t.type] || 'info'" :size="15" />
          <span>{{ t.message }}</span>
        </button>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-host {
  position: fixed;
  left: 50%;
  bottom: 28px;
  transform: translateX(-50%);
  z-index: 200;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  pointer-events: none;
}

.toast {
  pointer-events: auto;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  max-width: min(560px, 88vw);
  padding: 10px 15px;
  border-radius: var(--r-sm);
  background: var(--surface);
  border: 1px solid var(--line-strong);
  box-shadow: var(--shadow-lg);
  color: var(--ink);
  font-size: 12.8px;
  line-height: 1.5;
  text-align: left;
}
.toast--success { color: var(--ok); border-color: color-mix(in srgb, var(--ok) 34%, transparent); }
.toast--warn { color: var(--warn); border-color: color-mix(in srgb, var(--warn) 34%, transparent); }
.toast--error { color: var(--err); border-color: color-mix(in srgb, var(--err) 34%, transparent); }
.toast--info { color: var(--ink); }

.toast-enter-active, .toast-leave-active { transition: all 0.24s cubic-bezier(0.22, 1, 0.36, 1); }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(10px) scale(0.96); }
</style>
