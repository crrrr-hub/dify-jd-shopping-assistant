<script setup>
import { computed, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import GuideAdvice from './GuideAdvice.vue'
import ProductGallery from './ProductGallery.vue'
import WorkflowTrace from './WorkflowTrace.vue'
import { renderMarkdown } from '@/utils/markdown'
import { fmtTime, elapsed } from '@/utils/format'
import { settings } from '@/composables/useSettings'
import { toast } from '@/composables/useToast'

const props = defineProps({
  message: { type: Object, required: true },
  streaming: { type: Boolean, default: false },
  steps: { type: Array, default: () => [] },
  /** 本轮开始时间戳，运行时用于实时计时 */
  startedAt: { type: Number, default: 0 },
  /** 本轮工作流耗时（秒） */
  liveElapsed: { type: Number, default: 0 },
})

const emit = defineEmits(['ask', 'open-product', 'regenerate', 'refine'])

const isUser = computed(() => props.message.role === 'user')
const parsed = computed(() => props.message.parsed || null)

const answerHtml = computed(() => renderMarkdown(parsed.value?.answer || ''))
const adviceText = computed(() => parsed.value?.advice || '')
const products = computed(() => parsed.value?.products || [])
const total = computed(() => parsed.value?.total || 0)
const hasProducts = computed(() => products.value.length > 0)
const isEmptyResult = computed(
  () => props.message.status === 'done'
    && parsed.value?.kind === 'guide'
    && !hasProducts.value
    && !adviceText.value
)

const showTrace = computed(() => settings.showTrace)
const traceSteps = computed(() => (props.streaming ? props.steps : props.message.trace || []))
const copied = ref(false)

const tokenText = computed(() => {
  const usage = props.message.meta?.usage
  if (!usage) return ''
  return `${usage.total_tokens ?? '—'} tokens`
})

function copyAnswer() {
  const text = parsed.value?.raw || props.message.content || ''
  if (!text) return
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(
      () => {
        copied.value = true
        toast.success('已复制原始返回')
        setTimeout(() => { copied.value = false }, 1600)
      },
      () => toast.error('复制失败')
    )
  } else {
    toast.warn('当前环境不支持剪贴板')
  }
}
</script>

<template>
  <!-- ================= 用户 ================= -->
  <div v-if="isUser" class="msg msg--user">
    <div class="bubble">{{ message.content }}</div>
  </div>

  <!-- ================= 助手 ================= -->
  <div v-else class="msg msg--ai">
    <span class="avatar">
      <AppIcon name="sparkles" :size="16" />
    </span>

    <div class="content">
      <div class="content__name">
        <b>问京言</b>
        <span v-if="message.status === 'stopped'" class="tag tag--warn">已停止</span>
      </div>

      <!-- 思考中 -->
      <template v-if="message.status === 'pending' || message.status === 'streaming'">
        <WorkflowTrace
          v-if="showTrace"
          :steps="traceSteps"
          :running="true"
          :elapsed="liveElapsed"
          :started-at="startedAt"
        />
        <div v-else class="thinking"><span class="spinner" /> 正在理解你的需求…</div>
      </template>

      <!-- 失败 -->
      <div v-else-if="message.status === 'error'" class="content__error">
        <div class="alert alert--err">
          <span class="alert__icon"><AppIcon name="alert" :size="15" /></span>
          <div>
            <strong>本次请求失败</strong>
            <p>{{ message.error }}</p>
          </div>
        </div>
        <div class="content__error-actions">
          <button class="btn btn--sm" @click="emit('regenerate', message.id)">
            <AppIcon name="refresh" :size="14" /> 重试
          </button>
          <button class="btn btn--sm btn--ghost" @click="emit('ask', '__settings__')">检查设置</button>
        </div>
      </div>

      <!-- 成功 -->
      <template v-else>
        <WorkflowTrace
          v-if="showTrace && traceSteps.length"
          :steps="traceSteps"
          :running="false"
          :elapsed="message.meta?.workflowElapsed || 0"
        />

        <ProductGallery
          v-if="hasProducts"
          :products="products"
          :total="total"
          :shop-code="parsed?.shopCode"
          @open="emit('open-product', $event)"
          @refine="emit('refine')"
        />

        <!-- 导购建议放在商品下方：先看结果，再看下一步追问/结论 -->
        <GuideAdvice
          v-if="adviceText"
          :advice="adviceText"
          :options="parsed?.quickReplies || []"
          :has-products="hasProducts"
          @ask="emit('ask', $event)"
        />

        <div v-if="isEmptyResult" class="content__empty">
          <AppIcon name="package" :size="22" />
          <div>
            <b>暂时没有匹配的商品</b>
            <p>可以放宽一下条件，例如去掉某个参数，或换一个说法再问一次。</p>
          </div>
        </div>

        <div v-if="parsed?.answer" class="answer richtext" v-html="answerHtml" />

        <!-- 操作条 -->
        <div class="actions">
          <button class="actions__btn" :title="copied ? '已复制' : '复制原始返回'" @click="copyAnswer">
            <AppIcon :name="copied ? 'check' : 'copy'" :size="13" />
          </button>
          <button class="actions__btn" title="重新生成" @click="emit('regenerate', message.id)">
            <AppIcon name="refresh" :size="13" />
          </button>
          <span class="actions__meta mono">
            {{ fmtTime(message.createdAt) }}
            <template v-if="message.meta?.elapsed"> · {{ elapsed(message.meta.elapsed) }}</template>
            <template v-if="tokenText"> · {{ tokenText }}</template>
          </span>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.msg { animation: fade-up 0.34s cubic-bezier(0.22, 1, 0.36, 1) both; }

/* ---------------- 用户 ---------------- */
.msg--user { display: flex; justify-content: flex-end; }

.bubble {
  max-width: min(76%, 560px);
  padding: 11px 16px;
  border-radius: 20px 20px 6px 20px;
  background: var(--brand-grad);
  color: #fff;
  font-size: 14px;
  line-height: 1.7;
  font-weight: 500;
  box-shadow: 0 6px 18px rgba(225, 37, 27, 0.22);
  white-space: pre-wrap;
  word-break: break-word;
}

/* ---------------- 助手 ---------------- */
.msg--ai { display: flex; gap: 13px; align-items: flex-start; }

.avatar {
  width: 32px; height: 32px; flex: none;
  display: grid; place-items: center;
  border-radius: 10px;
  background: var(--brand-grad);
  color: #fff;
  box-shadow: 0 4px 12px rgba(225, 37, 27, 0.24);
  margin-top: 1px;
}
.avatar :deep(svg) { stroke-width: 1.6; }

.content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 11px;
  padding-top: 3px;
}

.content__name { display: flex; align-items: center; gap: 8px; }
.content__name b { font-size: 13.5px; font-weight: 700; letter-spacing: -0.005em; }

.thinking {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 13.5px;
  color: var(--ink-3);
  padding: 2px 0;
}
.thinking .spinner { color: var(--brand); }

.answer {
  font-size: 14.5px;
  line-height: 1.82;
  color: var(--ink);
}

.content__empty {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 14px 16px;
  border-radius: var(--r-md);
  background: var(--surface);
  border: 1px dashed var(--line-strong);
  color: var(--ink-3);
}
.content__empty b { display: block; font-size: 13.5px; color: var(--ink); font-weight: 600; }
.content__empty p { font-size: 12.5px; margin-top: 3px; line-height: 1.65; }

.content__error { display: flex; flex-direction: column; gap: 10px; }
.content__error-actions { display: flex; gap: 8px; }

/* ---------------- 操作条 ---------------- */
.actions {
  display: flex;
  align-items: center;
  gap: 3px;
  margin-top: 1px;
}
.actions__btn {
  width: 28px; height: 28px;
  display: grid; place-items: center;
  border-radius: 8px;
  color: var(--ink-4);
  transition: background 0.16s, color 0.16s;
}
.actions__btn:hover { background: var(--surface-sunken); color: var(--ink); }
.actions__meta { font-size: 10.5px; color: var(--ink-4); margin-left: 6px; }

@media (max-width: 720px) {
  .bubble { max-width: 92%; font-size: 13.5px; }
  .msg--ai { gap: 9px; }
  .avatar { width: 28px; height: 28px; border-radius: 9px; }
}
</style>
