<script setup>
import { ref, nextTick, watch, computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { settings } from '@/composables/useSettings'
import { toast } from '@/composables/useToast'

const props = defineProps({
  sending: { type: Boolean, default: false },
  /** 思考/回复中也可能展示「试试」快捷问法 */
  showQuick: { type: Boolean, default: false },
})

const emit = defineEmits(['send', 'stop'])

const text = ref('')
const boxRef = ref(null)
const focused = ref(false)

const MAX = 500

const QUICK = ['我想买一部手机', '5000 以内的笔记本电脑', '男士大衣推荐', '黑色的 L 码 T 恤']

const canSend = computed(() => text.value.trim().length > 0 && !props.sending)
const overLimit = computed(() => text.value.length > MAX)

function autosize() {
  const el = boxRef.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 176) + 'px'
}

watch(text, () => nextTick(autosize))

function submit() {
  if (props.sending) return
  const value = text.value.trim()
  if (!value) {
    toast.warn('先说点什么吧，例如「我想买一部手机」')
    return
  }
  if (overLimit.value) {
    toast.warn(`内容过长，请控制在 ${MAX} 字以内`)
    return
  }
  emit('send', value)
  text.value = ''
  nextTick(autosize)
}

function onKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    submit()
  }
}

function useQuick(q) {
  text.value = q
  nextTick(() => {
    autosize()
    submit()
  })
}

defineExpose({ focus: () => boxRef.value?.focus() })
</script>

<template>
  <div class="composer" :class="{ 'is-focused': focused }">
    <div v-if="showQuick" class="composer__quick">
      <span class="composer__quick-label"><AppIcon name="wand" :size="12" />试试</span>
      <button v-for="q in QUICK" :key="q" class="composer__quick-chip" @click="useQuick(q)">{{ q }}</button>
    </div>

    <div class="composer__shell">
      <textarea
        ref="boxRef"
        v-model="text"
        rows="1"
        :maxlength="MAX + 60"
        spellcheck="false"
        :placeholder="sending ? '正在生成回复，可点击右侧按钮停止…' : '描述你想买的商品，例如：想买一部 5000 左右的苹果手机'"
        @keydown="onKeydown"
        @focus="focused = true"
        @blur="focused = false"
      />

      <div class="composer__bar">
        <span class="composer__hint">
          <kbd>Enter</kbd> 发送 · <kbd>Shift</kbd>+<kbd>Enter</kbd> 换行
          <span v-if="text" class="composer__count" :class="{ 'is-over': overLimit }">
            {{ text.length }}/{{ MAX }}
          </span>
        </span>

        <span class="composer__settings mono" :title="`Dify：${settings.difyBase} · ${settings.responseMode}`">
          <AppIcon name="link" :size="11" />
          {{ settings.responseMode === 'streaming' ? '流式' : '阻塞' }}
        </span>

        <button v-if="sending" class="btn btn--sm composer__stop" @click="emit('stop')">
          <AppIcon name="stop" :size="12" />
          停止
        </button>
        <button v-else class="btn btn--primary btn--sm composer__send" :disabled="!canSend" @click="submit">
          <AppIcon name="send" :size="14" />
          发送
        </button>
      </div>
    </div>

    <p class="composer__disclaimer">
      AI 生成内容仅供参考，商品信息以商品详情页为准
    </p>
  </div>
</template>

<style scoped>
.composer {
  width: 100%;
  max-width: 780px;
  margin: 0 auto;
  padding: 8px 4px 0;
}

.composer__quick {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 9px;
}
.composer__quick-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--ink-3);
  margin-right: 2px;
}
.composer__quick-chip {
  padding: 4px 11px;
  border-radius: var(--r-full);
  background: var(--surface);
  border: 1px solid var(--line);
  font-size: 11.5px;
  color: var(--ink-2);
  transition: all 0.16s;
}
.composer__quick-chip:hover {
  border-color: var(--brand-line);
  color: var(--brand);
  background: var(--brand-soft);
}

.composer__shell {
  border-radius: 22px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  box-shadow: var(--shadow-md);
  transition: border-color 0.2s, box-shadow 0.2s;
  overflow: hidden;
}
.composer.is-focused .composer__shell {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-soft), var(--shadow-md);
}

.composer__shell textarea {
  border: none;
  border-radius: 0;
  box-shadow: none !important;
  padding: 13px 16px 6px;
  font-size: 14px;
  line-height: 1.7;
  background: transparent;
  max-height: 176px;
  overflow-y: auto;
}
.composer__shell textarea:focus { border: none; }

.composer__bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 10px 9px 14px;
}
.composer__hint { display: inline-flex; align-items: center; gap: 4px; font-size: 11px; color: var(--ink-4); }
.composer__hint kbd {
  font-family: var(--mono);
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--surface-sunken);
  border: 1px solid var(--line);
  color: var(--ink-3);
}
.composer__count { margin-left: 6px; font-family: var(--mono); }
.composer__count.is-over { color: var(--err); font-weight: 600; }

.composer__settings {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10.5px;
  color: var(--ink-4);
}

.composer__send, .composer__stop { height: 32px; padding: 0 14px; }
.composer__stop { color: var(--err); border-color: color-mix(in srgb, var(--err) 40%, transparent); }
.composer__stop:hover { background: var(--err-soft); }

.composer__disclaimer {
  margin-top: 8px;
  text-align: center;
  font-size: 10.5px;
  color: var(--ink-4);
}

@media (max-width: 720px) {
  .composer { padding: 8px 12px 12px; }
  .composer__hint { display: none; }
}
</style>
