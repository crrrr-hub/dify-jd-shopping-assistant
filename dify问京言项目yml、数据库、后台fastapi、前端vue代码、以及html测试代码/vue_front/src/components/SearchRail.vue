<script setup>
import { ref, reactive, computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { shopQuery } from '@/api/shop'
import { settings } from '@/composables/useSettings'
import { ATTR_GROUPS, SEARCH_PRESETS, attrLabel } from '@/config'
import { money, shortNumber, elapsed, thousands } from '@/utils/format'
import { toast } from '@/composables/useToast'

const props = defineProps({
  open: { type: Boolean, default: false },
  /** 从对话里带过来的筛选建议 */
  seed: { type: Object, default: null },
})

const emit = defineEmits(['close', 'open-product'])

const form = reactive({
  productName: '',
  query: '',
  pageSize: 20,
})

const attrs = ref([])
const result = reactive({
  loading: false,
  list: [],
  total: 0,
  code: null,
  elapsed: 0,
  error: '',
  ranAt: 0,
})

const allKeys = ATTR_GROUPS.flatMap((g) => g.keys)

function addAttr(key = '', value = '') {
  attrs.value.push({ id: Math.random().toString(36).slice(2), key, value })
}

function removeAttr(id) {
  attrs.value = attrs.value.filter((a) => a.id !== id)
}

const attrObject = computed(() => {
  const out = {}
  attrs.value.forEach((a) => {
    const key = String(a.key || '').trim()
    const value = String(a.value || '').trim()
    if (key && value) out[key] = value
  })
  return out
})

const dataPreview = computed(() =>
  JSON.stringify({ productName: form.productName.trim(), attrs: attrObject.value })
)

function applyPreset(preset) {
  form.productName = preset.productName || ''
  attrs.value = []
  Object.keys(preset.attrs || {}).forEach((k) => addAttr(k, preset.attrs[k]))
  if (!Object.keys(preset.attrs || {}).length) addAttr()
}

async function run() {
  result.loading = true
  result.error = ''
  const t0 = performance.now()
  try {
    const res = await shopQuery(settings.shopBase, {
      productName: form.productName.trim(),
      attrs: attrObject.value,
      query: form.query.trim(),
      pageSize: form.pageSize,
    })
    result.list = Array.isArray(res.data) ? res.data : []
    result.total = res.total || 0
    result.code = res.code
    result.elapsed = Math.round(performance.now() - t0)
    result.ranAt = Date.now()
    if (!result.list.length) toast.info('没有查到商品，试试放宽条件')
  } catch (err) {
    result.list = []
    result.total = 0
    result.code = null
    result.error = err?.message || '请求失败'
    result.elapsed = Math.round(performance.now() - t0)
    toast.error(result.error)
  } finally {
    result.loading = false
  }
}

function reset() {
  form.productName = ''
  form.query = ''
  attrs.value = []
  addAttr()
  result.list = []
  result.total = 0
  result.code = null
  result.error = ''
}

addAttr()

defineExpose({ applyPreset, run })
</script>

<template>
  <Teleport to="body">
    <Transition name="rail">
      <div v-if="open" class="rail-mask" @click.self="emit('close')">
        <aside class="rail">
          <header class="rail__head">
            <AppIcon name="filter" :size="16" />
            <h3>精准检索</h3>
            <span class="spacer" />
            <button class="icon-btn" title="重置" @click="reset">
              <AppIcon name="refresh" :size="15" />
            </button>
            <button class="icon-btn" title="关闭" @click="emit('close')">
              <AppIcon name="close" :size="16" />
            </button>
          </header>

          <div class="rail__body scroll-y">
            <p class="rail__note">
              绕过 AI 直接请求商品服务，用来核对每一轮导购的候选参数是否都能查到商品。
            </p>

            <!-- 预设 -->
            <section class="sec">
              <h4 class="sec__title">快捷场景</h4>
              <div class="presets">
                <button v-for="p in SEARCH_PRESETS" :key="p.label" class="preset" @click="applyPreset(p)">
                  {{ p.label }}
                </button>
              </div>
            </section>

            <!-- 条件 -->
            <section class="sec">
              <h4 class="sec__title">查询条件</h4>

              <label class="field">
                <span>productName 商品名</span>
                <input v-model="form.productName" type="text" spellcheck="false" placeholder="手机 / 笔记本电脑 / 男士大衣" />
              </label>

              <div class="attr-head">
                <span class="sec__sub">attrs 参数（AND）</span>
                <button class="btn btn--sm btn--ghost" @click="addAttr()">
                  <AppIcon name="plus" :size="13" /> 添加
                </button>
              </div>

              <div class="attr-rows">
                <div v-for="row in attrs" :key="row.id" class="attr-row">
                  <select v-model="row.key">
                    <option value="">选择参数…</option>
                    <optgroup v-for="g in ATTR_GROUPS" :key="g.label" :label="g.label">
                      <option v-for="k in g.keys" :key="k" :value="k">{{ attrLabel(k) }}（{{ k }}）</option>
                    </optgroup>
                  </select>
                  <input v-model="row.value" type="text" spellcheck="false" placeholder="值" />
                  <button class="attr-row__del" title="删除" @click="removeAttr(row.id)">
                    <AppIcon name="close" :size="13" />
                  </button>
                </div>
              </div>

              <label class="field">
                <span>query 原始输入（可选，仅日志）</span>
                <input v-model="form.query" type="text" spellcheck="false" placeholder="例如：想买个 6G 内存的手机" />
              </label>
            </section>

            <!-- data 预览 -->
            <section class="sec">
              <h4 class="sec__title">将发送的 data</h4>
              <pre class="preview">{{ dataPreview }}</pre>
            </section>

            <button class="btn btn--primary btn--block" :disabled="result.loading" @click="run">
              <span v-if="result.loading" class="spinner" />
              <AppIcon v-else name="search" :size="15" />
              检索商品
            </button>

            <!-- 结果 -->
            <section v-if="result.ranAt" class="sec">
              <div class="res-head">
                <h4 class="sec__title">
                  结果
                  <span class="res-head__count">{{ thousands(result.total) }}</span>
                </h4>
                <span class="res-head__meta mono">{{ elapsed(result.elapsed) }}</span>
              </div>

              <div v-if="result.error" class="alert alert--err">
                <span class="alert__icon"><AppIcon name="alert" :size="14" /></span>
                <span>{{ result.error }}</span>
              </div>

              <p v-else-if="!result.list.length" class="res-empty">
                没有命中的商品（code={{ result.code }}，total=0）
              </p>

              <div v-else class="res-list">
                <button
                  v-for="p in result.list"
                  :key="p.id"
                  class="res-item"
                  @click="emit('open-product', p)"
                >
                  <span class="res-item__thumb">
                    <img v-if="p.image" :src="p.image" alt="" loading="lazy" referrerpolicy="no-referrer" />
                    <AppIcon v-else name="image" :size="14" />
                  </span>
                  <span class="res-item__main">
                    <b>{{ p.title }}</b>
                    <em>
                      {{ p.brand || '—' }} · 销量 {{ shortNumber(p.sales) }} · #{{ p.id }}
                    </em>
                  </span>
                  <span class="res-item__price">¥{{ money(p.price) }}</span>
                </button>
              </div>
            </section>
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.rail-mask {
  position: fixed;
  inset: 0;
  z-index: 85;
  background: rgba(10, 13, 18, 0.34);
  backdrop-filter: blur(2px);
  display: flex;
  justify-content: flex-end;
}

.rail {
  width: 372px;
  max-width: 92vw;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border-left: 1px solid var(--line);
  box-shadow: var(--shadow-lg);
}

.rail__head {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 15px 14px 14px 18px;
  border-bottom: 1px solid var(--line);
}
.rail__head h3 { font-size: 14.5px; }
.spacer { margin-left: auto; }

.rail__body {
  flex: 1;
  min-height: 0;
  padding: 15px 18px 26px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.rail__note {
  font-size: 11.5px;
  color: var(--ink-3);
  line-height: 1.7;
  padding: 9px 11px;
  border-radius: var(--r-sm);
  background: var(--info-soft);
}

.sec { display: flex; flex-direction: column; gap: 9px; }
.sec__title {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12px;
  font-weight: 650;
  color: var(--ink-2);
  letter-spacing: 0.02em;
}
.sec__sub { font-size: 12px; font-weight: 650; color: var(--ink-2); }

.presets { display: flex; flex-wrap: wrap; gap: 6px; }
.preset {
  padding: 4px 11px;
  border-radius: var(--r-full);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  font-size: 11.5px;
  color: var(--ink-2);
  transition: all 0.16s;
}
.preset:hover { border-color: var(--brand-line); color: var(--brand); background: var(--brand-soft); }

.attr-head { display: flex; align-items: center; gap: 8px; }
.attr-head .btn { margin-left: auto; }

.attr-rows { display: flex; flex-direction: column; gap: 6px; }
.attr-row { display: grid; grid-template-columns: 1fr 1fr 28px; gap: 6px; }
.attr-row select, .attr-row input { height: 32px; padding: 0 9px; font-size: 12.3px; }
.attr-row__del {
  height: 32px;
  display: grid;
  place-items: center;
  border-radius: var(--r-xs);
  border: 1px solid var(--line);
  color: var(--ink-3);
}
.attr-row__del:hover { border-color: var(--err); color: var(--err); background: var(--err-soft); }

.preview {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  font-family: var(--mono);
  font-size: 11px;
  line-height: 1.65;
  color: var(--ink-2);
  white-space: pre-wrap;
  word-break: break-all;
}

.res-head { display: flex; align-items: center; gap: 8px; }
.res-head__count {
  font-family: var(--mono);
  font-size: 11px;
  color: var(--brand);
  background: var(--brand-soft);
  border-radius: 99px;
  padding: 0 7px;
}
.res-head__meta { margin-left: auto; font-size: 10.5px; color: var(--ink-4); }

.res-empty { font-size: 12px; color: var(--ink-3); }

.res-list { display: flex; flex-direction: column; gap: 5px; }
.res-item {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 7px 9px;
  border-radius: var(--r-sm);
  border: 1px solid var(--line);
  background: var(--surface);
  text-align: left;
  transition: all 0.16s;
}
.res-item:hover { border-color: var(--brand-line); background: var(--surface-hover); }

.res-item__thumb {
  width: 38px; height: 38px; flex: none;
  border-radius: var(--r-xs);
  overflow: hidden;
  background: var(--surface-soft);
  display: grid; place-items: center;
  color: var(--ink-4);
}
.res-item__thumb img { width: 100%; height: 100%; object-fit: cover; }

.res-item__main { flex: 1; min-width: 0; }
.res-item__main b {
  display: block;
  font-size: 12.3px;
  font-weight: 550;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.res-item__main em {
  display: block;
  font-style: normal;
  font-size: 10.5px;
  color: var(--ink-4);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.res-item__price {
  flex: none;
  font-family: var(--mono);
  font-size: 13px;
  font-weight: 700;
  color: var(--brand);
}

.rail-enter-active, .rail-leave-active { transition: opacity 0.24s; }
.rail-enter-from, .rail-leave-to { opacity: 0; }
.rail-enter-active .rail, .rail-leave-active .rail { transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1); }
.rail-enter-from .rail, .rail-leave-to .rail { transform: translateX(100%); }
</style>
