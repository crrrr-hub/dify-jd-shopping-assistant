<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  steps: { type: Array, default: () => [] },
  running: { type: Boolean, default: false },
  /** 工作流总耗时（秒），由 workflow_finished 事件提供，比节点求和更准 */
  elapsed: { type: Number, default: 0 },
  /** 本轮开始时间戳（Date.now()），用于运行中的实时计时 */
  startedAt: { type: Number, default: 0 },
})

/** 运行中自动展开，结束后自动收起（DeepSeek 的「已深度思考」交互） */
const open = ref(false)
const now = ref(Date.now())
let timer = null

watch(
  () => props.running,
  (running) => {
    open.value = running
    if (timer) { clearInterval(timer); timer = null }
    if (running) {
      now.value = Date.now()
      timer = setInterval(() => { now.value = Date.now() }, 100)
    }
  },
  { immediate: true }
)

onBeforeUnmount(() => { if (timer) clearInterval(timer) })

const NODE_ICONS = {
  start: 'zap',
  'question-classifier': 'filter',
  llm: 'sparkles',
  'http-request': 'link',
  'template-transform': 'layers',
  answer: 'send',
  code: 'wand',
  'knowledge-retrieval': 'book',
}

const visible = computed(() => props.steps.filter((s) => s.label))

const runningStep = computed(() => [...visible.value].reverse().find((s) => s.status === 'running'))

/** Dify 的 elapsed_time 单位是「秒」 */
const total = computed(() => {
  if (props.elapsed > 0) return props.elapsed
  return visible.value.reduce((sum, s) => sum + (Number(s.elapsed) || 0), 0)
})

const liveSeconds = computed(() => {
  if (!props.running || !props.startedAt) return 0
  return Math.max(0, (now.value - props.startedAt) / 1000)
})

const headText = computed(() => {
  if (props.running) {
    const label = runningStep.value ? ` · ${runningStep.value.label}` : ''
    const secs = liveSeconds.value ? ` · 已用时 ${liveSeconds.value.toFixed(1)} 秒` : ''
    return `正在思考${label}${secs}`
  }
  if (!visible.value.length) return '思考完成'
  return `已深度思考 · 用时 ${total.value.toFixed(1)} 秒`
})

/** 单步耗时：不足 1 秒显示毫秒，便于观察 HTTP 检索等快节点 */
function stepTime(seconds) {
  const s = Number(seconds)
  if (!Number.isFinite(s)) return ''
  return s < 1 ? `${Math.round(s * 1000)} ms` : `${s.toFixed(2)} s`
}

const iconOf = (step) => NODE_ICONS[step.type] || 'bolt'
</script>

<template>
  <div class="think" :class="{ 'is-running': running }">
    <button class="think__toggle" @click="open = !open">
      <span class="think__icon">
        <span v-if="running" class="spinner" />
        <AppIcon v-else name="sparkles" :size="14" />
      </span>
      <span class="think__text">{{ headText }}</span>
      <AppIcon :name="open ? 'chevronUp' : 'chevronDown'" :size="14" class="think__chevron" />
    </button>

    <Transition name="expand">
      <div v-if="open" class="think__body">
        <ol class="steps">
          <li
            v-for="(step, i) in visible"
            :key="i"
            class="step"
            :class="`step--${step.status}`"
          >
            <span class="step__rail">
              <span class="step__dot">
                <AppIcon :name="step.status === 'done' ? 'check' : iconOf(step)" :size="11" />
              </span>
              <span v-if="i !== visible.length - 1" class="step__line" />
            </span>
            <span class="step__main">
              <span class="step__label">{{ step.label }}</span>
              <span class="step__meta">
                <span v-if="step.status === 'running'">进行中…</span>
                <span v-else-if="step.elapsed != null" class="mono">{{ stepTime(step.elapsed) }}</span>
                <span v-else>完成</span>
              </span>
            </span>
          </li>
        </ol>
        <p v-if="!visible.length" class="think__idle">正在唤醒导购助手…</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.think {
  display: flex;
  flex-direction: column;
  gap: 2px;
  align-self: flex-start;
  max-width: 100%;
}

.think__toggle {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  align-self: flex-start;
  padding: 5px 11px 5px 9px;
  border-radius: var(--r-full);
  background: var(--surface-sunken);
  border: 1px solid transparent;
  font-size: 12.3px;
  color: var(--ink-2);
  font-weight: 500;
  transition: background 0.16s, color 0.16s;
}
.think__toggle:hover { background: color-mix(in srgb, var(--surface-sunken) 70%, var(--brand-soft)); color: var(--ink); }
.think.is-running .think__toggle { color: var(--brand); background: var(--brand-soft); }

.think__icon { display: grid; place-items: center; color: currentColor; }
.think__icon .spinner { width: 13px; height: 13px; }
.think__text { white-space: nowrap; }
.think__chevron { opacity: 0.6; }

.think__body {
  padding: 8px 10px 4px 12px;
  overflow: hidden;
}

.steps { list-style: none; margin: 0; padding: 0; }

.step { display: flex; gap: 10px; }
.step__rail {
  flex: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 20px;
}
.step__dot {
  width: 20px; height: 20px; flex: none;
  display: grid; place-items: center;
  border-radius: 50%;
  background: var(--surface-sunken);
  color: var(--ink-3);
  border: 1px solid var(--line);
  transition: all 0.2s;
}
.step__line { flex: 1; width: 1px; background: var(--line); margin: 2px 0; }

.step__main {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 10px;
}
.step__label { font-size: 12.3px; color: var(--ink-2); }
.step__meta { margin-left: auto; font-size: 10.5px; color: var(--ink-4); }

.step--running .step__dot {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  animation: pulse-ring 1.5s ease-out infinite;
}
.step--running .step__label { color: var(--brand); font-weight: 600; }
.step--done .step__dot { background: var(--ok-soft); border-color: color-mix(in srgb, var(--ok) 28%, transparent); color: var(--ok); }
.step--failed .step__dot { background: var(--err-soft); border-color: var(--err); color: var(--err); }
.step--failed .step__label { color: var(--err); }

.think__idle { font-size: 12px; color: var(--ink-3); }

.expand-enter-active, .expand-leave-active { transition: max-height 0.26s ease, opacity 0.2s ease; max-height: 400px; }
.expand-enter-from, .expand-leave-to { max-height: 0; opacity: 0; }
</style>
