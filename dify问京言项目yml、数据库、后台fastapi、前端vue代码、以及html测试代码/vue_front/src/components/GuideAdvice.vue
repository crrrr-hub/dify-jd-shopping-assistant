<script setup>
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { splitAdvice } from '@/utils/answerParser'
import { renderMarkdown } from '@/utils/markdown'

const props = defineProps({
  advice: { type: String, default: '' },
  options: { type: Array, default: () => [] },
  hasProducts: { type: Boolean, default: false },
})

const emit = defineEmits(['ask'])

const parts = computed(() => {
  const { question, options: fromText } = splitAdvice(props.advice)
  const options = (props.options?.length ? props.options : fromText) || []
  return { question: question || props.advice, options }
})

const questionHtml = computed(() => renderMarkdown(parts.value.question))

/** 「选好了」这类收尾话术：没有追问选项，通常伴随商品结果 */
const isFinal = computed(() => !parts.value.options.length && props.hasProducts)
</script>

<template>
  <div class="advice" :class="{ 'advice--final': isFinal }">
    <span class="advice__bar" />

    <div class="advice__head">
      <span class="advice__icon"><AppIcon :name="isFinal ? 'check' : 'sparkles'" :size="14" /></span>
      <span class="advice__label">{{ isFinal ? '已为你筛选' : '导购建议' }}</span>
      <span v-if="isFinal" class="tag tag--ok">可查看下方商品</span>
    </div>

    <div class="advice__text richtext" v-html="questionHtml" />

    <div v-if="parts.options.length" class="advice__options">
      <span class="advice__options-hint">
        <AppIcon name="zap" :size="12" />
        点一下快速回答
      </span>
      <div class="advice__chips">
        <button
          v-for="opt in parts.options"
          :key="opt"
          class="opt"
          @click="emit('ask', opt)"
        >
          {{ opt }}
          <AppIcon name="chevronRight" :size="13" class="opt__arrow" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.advice {
  position: relative;
  overflow: hidden;
  padding: 14px 16px 14px 20px;
  border-radius: var(--r-md);
  background:
    linear-gradient(150deg,
      color-mix(in srgb, var(--brand-soft) 68%, var(--surface)) 0%,
      var(--surface) 58%);
  border: 1px solid var(--brand-line);
  box-shadow: var(--shadow-xs);
}
.advice--final {
  background:
    linear-gradient(150deg,
      color-mix(in srgb, var(--ok-soft) 62%, var(--surface)) 0%,
      var(--surface) 58%);
  border-color: color-mix(in srgb, var(--ok) 26%, transparent);
}

.advice__bar {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--brand-grad);
}
.advice--final .advice__bar { background: linear-gradient(180deg, var(--ok), color-mix(in srgb, var(--ok) 55%, var(--info))); }

.advice__head {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 8px;
}
.advice__icon {
  width: 22px; height: 22px; flex: none;
  display: grid; place-items: center;
  border-radius: 7px;
  background: var(--surface);
  color: var(--brand);
  border: 1px solid var(--brand-line);
  box-shadow: var(--shadow-xs);
}
.advice--final .advice__icon { color: var(--ok); border-color: color-mix(in srgb, var(--ok) 30%, transparent); }

.advice__label {
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--brand);
}
.advice--final .advice__label { color: var(--ok); }

.advice__text { font-size: 14.5px; line-height: 1.72; font-weight: 500; }

/* ---- 追问选项 ---- */
.advice__options { margin-top: 12px; }
.advice__options-hint {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--ink-3);
  margin-bottom: 7px;
}
.advice__chips { display: flex; flex-wrap: wrap; gap: 7px; }

.opt {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 7px 13px;
  border-radius: var(--r-full);
  background: var(--surface);
  border: 1px solid var(--line-strong);
  color: var(--ink);
  font-size: 12.8px;
  font-weight: 550;
  box-shadow: var(--shadow-xs);
  transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1);
}
.opt:hover {
  border-color: var(--brand);
  color: var(--brand);
  background: var(--brand-soft);
  transform: translateY(-1px);
  box-shadow: 0 5px 14px rgba(225, 37, 27, 0.18);
}
.opt__arrow { opacity: 0.35; transition: transform 0.18s, opacity 0.18s; }
.opt:hover .opt__arrow { opacity: 1; transform: translateX(2px); }
</style>
