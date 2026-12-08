<script setup>
import { ref, watch, computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { shopProduct } from '@/api/shop'
import { settings } from '@/composables/useSettings'
import { money, thousands, fmtDateTime } from '@/utils/format'
import { attrLabel, ATTR_GROUPS } from '@/config'
import { toast } from '@/composables/useToast'

const props = defineProps({
  product: { type: Object, default: null },
})
const emit = defineEmits(['close'])

const detail = ref(null)
const loading = ref(false)
const error = ref('')
const imgBroken = ref(false)

/** 全部白名单 key，用于补齐「无」的字段 */
const KNOWN_KEYS = ATTR_GROUPS.flatMap((g) => g.keys)

const merged = computed(() => ({ ...(props.product || {}), ...(detail.value || {}) }))

const attrs = computed(() => {
  const raw = merged.value.attrs
  if (!raw || typeof raw !== 'object') return []
  const keys = Object.keys(raw).filter((k) => raw[k] !== '' && raw[k] != null)
  keys.sort((a, b) => {
    const ia = KNOWN_KEYS.indexOf(a)
    const ib = KNOWN_KEYS.indexOf(b)
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib)
  })
  return keys.map((k) => ({ key: k, label: attrLabel(k), value: String(raw[k]) }))
})

async function load() {
  if (!props.product?.id) return
  detail.value = null
  error.value = ''
  imgBroken.value = false
  loading.value = true
  try {
    const res = await shopProduct(settings.shopBase, props.product.id)
    if (res.code === 404 || !res.data) {
      error.value = '该商品在服务端已不存在（code=404）'
    } else {
      detail.value = res.data
    }
  } catch (err) {
    error.value = err?.message || '详情加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => props.product?.id, (id) => { if (id) load() }, { immediate: true })

function copyId() {
  const id = merged.value.id
  if (id == null) return
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(String(id)).then(
      () => toast.success(`已复制商品 ID #${id}`),
      () => toast.error('复制失败')
    )
  }
}
</script>

<template>
  <div class="dialog-mask" @click.self="emit('close')">
    <div class="dialog detail" role="dialog" aria-modal="true">
      <header class="dialog__head">
        <AppIcon name="package" :size="16" />
        <h3>商品详情</h3>
        <span class="mono detail__id" @click="copyId">#{{ merged.id }}</span>
        <span class="spacer" />
        <button class="icon-btn" title="关闭" @click="emit('close')">
          <AppIcon name="close" :size="17" />
        </button>
      </header>

      <div class="dialog__body">
        <div class="detail__grid">
          <!-- 主图 -->
          <div class="detail__media">
            <img
              v-if="merged.image && !imgBroken"
              :src="merged.image"
              :alt="merged.title"
              referrerpolicy="no-referrer"
              @error="imgBroken = true"
            />
            <div v-else class="detail__media-empty">
              <AppIcon name="image" :size="30" />
              <span>暂无图片</span>
            </div>
            <a
              v-if="merged.image"
              class="detail__media-link"
              :href="merged.image"
              target="_blank"
              rel="noopener noreferrer"
            >
              <AppIcon name="external" :size="12" />
              查看原图
            </a>
          </div>

          <!-- 信息 -->
          <div class="detail__info">
            <h2 class="detail__title">{{ merged.title }}</h2>

            <div class="detail__price-row">
              <span class="detail__price"><i>¥</i>{{ money(merged.price) }}</span>
              <span class="tag tag--brand">{{ merged.brand || '未知品牌' }}</span>
              <span class="tag">
                <AppIcon name="bolt" :size="11" />
                销量 {{ thousands(merged.sales) }}
              </span>
              <span class="tag" :class="merged.status === 0 ? 'tag--err' : 'tag--ok'">
                {{ merged.status === 0 ? '已下架' : '在售' }}
              </span>
            </div>

            <div v-if="loading" class="detail__loading">
              <span class="spinner" /> 正在加载商品详情…
            </div>

            <div v-else-if="error" class="alert alert--warn detail__error">
              <span class="alert__icon"><AppIcon name="alert" :size="15" /></span>
              <div>
                <strong>无法获取完整详情</strong>
                <p>{{ error }}（下方为基础信息）</p>
              </div>
            </div>

            <dl class="kv detail__kv">
              <dt>商品 ID</dt><dd class="mono">{{ merged.id ?? '—' }}</dd>
              <dt>所属分类</dt><dd>{{ merged.category_name || '—' }} <span v-if="merged.category_id" class="mono detail__dim">(id {{ merged.category_id }})</span></dd>
              <dt>价格</dt><dd class="mono">¥{{ money(merged.price) }}</dd>
              <dt>销量</dt><dd class="mono">{{ thousands(merged.sales) }}</dd>
              <dt>创建时间</dt><dd class="mono">{{ merged.created_at ? fmtDateTime(merged.created_at) : '—' }}</dd>
            </dl>
          </div>
        </div>

        <!-- 属性 -->
        <section class="detail__section">
          <h4 class="detail__section-title">
            商品参数
            <span class="detail__section-count">{{ attrs.length }}</span>
          </h4>
          <div v-if="attrs.length" class="detail__attrs">
            <div v-for="a in attrs" :key="a.key" class="attr">
              <span class="attr__label">{{ a.label }}</span>
              <span class="attr__value">{{ a.value }}</span>
              <span class="attr__key mono">{{ a.key }}</span>
            </div>
          </div>
          <p v-else class="detail__none">该商品未录入结构化参数</p>
        </section>

        <!-- 描述 -->
        <section class="detail__section">
          <h4 class="detail__section-title">商品描述</h4>
          <p v-if="merged.description" class="detail__desc">{{ merged.description }}</p>
          <p v-else class="detail__none">暂无描述</p>
        </section>
      </div>

      <footer class="dialog__foot">
        <span class="detail__foot-hint">
          <AppIcon name="info" :size="12" />
          数据来自本地商品服务，图片为远程 CDN 地址
        </span>
        <span class="spacer" />
        <a
          v-if="merged.image"
          class="btn btn--sm"
          :href="merged.image"
          target="_blank"
          rel="noopener noreferrer"
        >
          <AppIcon name="external" :size="13" />
          打开图片
        </a>
        <button class="btn btn--sm btn--primary" @click="emit('close')">知道了</button>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.detail { max-width: 900px; }

.detail__id { font-size: 11.5px; color: var(--ink-3); cursor: pointer; }
.detail__id:hover { color: var(--brand); }

.detail__grid {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr);
  gap: 20px;
}

.detail__media {
  position: relative;
  aspect-ratio: 1 / 1;
  border-radius: var(--r-md);
  overflow: hidden;
  background: var(--surface-soft);
  border: 1px solid var(--line);
}
.detail__media img { width: 100%; height: 100%; object-fit: cover; }
.detail__media-empty {
  position: absolute; inset: 0;
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  gap: 8px; color: var(--ink-4); font-size: 12px;
}
.detail__media-link {
  position: absolute;
  right: 8px; bottom: 8px;
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 9px;
  border-radius: var(--r-full);
  background: rgba(15, 20, 32, 0.68);
  color: #fff;
  font-size: 11px;
  backdrop-filter: blur(6px);
}
.detail__media-link:hover { text-decoration: none; background: rgba(15, 20, 32, 0.85); }

.detail__info { min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.detail__title { font-size: 17px; line-height: 1.5; }

.detail__price-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.detail__price {
  font-family: var(--mono);
  font-size: 26px;
  font-weight: 780;
  color: var(--brand);
  letter-spacing: -0.02em;
  line-height: 1;
}
.detail__price i { font-style: normal; font-size: 14px; margin-right: 1px; }

.detail__loading {
  display: flex; align-items: center; gap: 8px;
  font-size: 12.5px; color: var(--ink-3);
}
.detail__loading .spinner { color: var(--brand); }

.detail__error p { margin-top: 2px; }
.detail__kv { margin-top: 2px; }
.detail__dim { color: var(--ink-4); font-size: 11.5px; }

.detail__section { margin-top: 20px; }
.detail__section-title {
  display: flex; align-items: center; gap: 7px;
  font-size: 13px;
  margin-bottom: 9px;
}
.detail__section-count {
  font-family: var(--mono);
  font-size: 11px;
  color: var(--brand);
  background: var(--brand-soft);
  border-radius: 99px;
  padding: 0 7px;
}

.detail__attrs {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 8px;
}
.attr {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 11px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  font-size: 12.5px;
}
.attr__label { color: var(--ink-3); flex: none; font-size: 11.5px; }
.attr__value { font-weight: 600; color: var(--ink); min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.attr__key { margin-left: auto; font-size: 10px; color: var(--ink-4); }

.detail__desc {
  font-size: 13px;
  line-height: 1.85;
  color: var(--ink-2);
  padding: 12px 14px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  white-space: pre-wrap;
}
.detail__none { font-size: 12.5px; color: var(--ink-4); }

.detail__foot-hint {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 11.5px; color: var(--ink-4);
}

@media (max-width: 720px) {
  .detail__grid { grid-template-columns: minmax(0, 1fr); }
  .detail__media { max-width: 240px; margin: 0 auto; }
}
</style>
