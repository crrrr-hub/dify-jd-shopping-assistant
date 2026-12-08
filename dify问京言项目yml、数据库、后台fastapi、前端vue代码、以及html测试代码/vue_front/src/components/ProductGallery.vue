<script setup>
import { computed, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import ProductCard from './ProductCard.vue'
import { money, shortNumber, thousands, truncate } from '@/utils/format'
import { attrLabel } from '@/config'
import { toast } from '@/composables/useToast'

const props = defineProps({
  products: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  shopCode: { type: [Number, null], default: null },
})

const emit = defineEmits(['open', 'refine'])

const view = ref('grid')
const sort = ref('default')

const sorted = computed(() => {
  const list = [...props.products]
  if (sort.value === 'price-asc') list.sort((a, b) => Number(a.price) - Number(b.price))
  else if (sort.value === 'price-desc') list.sort((a, b) => Number(b.price) - Number(a.price))
  else if (sort.value === 'sales') list.sort((a, b) => Number(b.sales) - Number(a.sales))
  return list
})

const priceRange = computed(() => {
  const prices = props.products.map((p) => Number(p.price)).filter((n) => Number.isFinite(n))
  if (!prices.length) return null
  return { min: Math.min(...prices), max: Math.max(...prices) }
})

const brands = computed(() => {
  const set = new Set(props.products.map((p) => p.brand).filter(Boolean))
  return [...set].slice(0, 6)
})

const listAttrs = (p) => {
  const raw = p.attrs
  if (!raw || typeof raw !== 'object') return []
  return Object.keys(raw)
    .filter((k) => k !== 'brand' && raw[k] !== '' && raw[k] != null)
    .slice(0, 5)
    .map((k) => `${attrLabel(k)} ${raw[k]}`)
}

function copyJson() {
  const text = JSON.stringify(props.products, null, 2)
  if (navigator.clipboard && window.isSecureContext) {
    navigator.clipboard.writeText(text).then(
      () => toast.success('已复制商品 JSON'),
      () => toast.error('复制失败')
    )
  } else {
    toast.warn('当前环境不支持剪贴板')
  }
}
</script>

<template>
  <section class="gallery">
    <!-- 头部 -->
    <header class="gallery__head">
      <div class="gallery__summary">
        <h3>
          为你找到
          <b>{{ thousands(total) }}</b>
          件商品
        </h3>
        <p v-if="total > products.length">
          按销量降序展示前 {{ products.length }} 件
          <template v-if="priceRange"> · 价格 ¥{{ money(priceRange.min, 0) }} ~ ¥{{ money(priceRange.max, 0) }}</template>
        </p>
        <p v-else>
          已全部展示
          <template v-if="priceRange"> · 价格 ¥{{ money(priceRange.min, 0) }} ~ ¥{{ money(priceRange.max, 0) }}</template>
        </p>
      </div>

      <div class="gallery__tools">
        <select v-model="sort" class="gallery__sort" title="排序方式">
          <option value="default">综合（销量降序）</option>
          <option value="sales">销量优先</option>
          <option value="price-asc">价格从低到高</option>
          <option value="price-desc">价格从高到低</option>
        </select>

        <div class="seg">
          <button :class="{ 'is-on': view === 'grid' }" title="网格视图" @click="view = 'grid'">
            <AppIcon name="grid" :size="14" />
          </button>
          <button :class="{ 'is-on': view === 'list' }" title="列表视图" @click="view = 'list'">
            <AppIcon name="list" :size="14" />
          </button>
        </div>

        <button class="icon-btn" title="复制商品 JSON" @click="copyJson">
          <AppIcon name="copy" :size="15" />
        </button>
      </div>
    </header>

    <!-- 品牌速览 -->
    <div v-if="brands.length > 1" class="gallery__brands">
      <span class="gallery__brands-label">涉及品牌</span>
      <span v-for="b in brands" :key="b" class="tag">{{ b }}</span>
      <button class="gallery__refine" @click="emit('refine')">
        继续筛选
        <AppIcon name="filter" :size="12" />
      </button>
    </div>

    <!-- 网格 -->
    <div v-if="view === 'grid'" class="gallery__grid">
      <ProductCard
        v-for="(p, i) in sorted"
        :key="p.id ?? i"
        :product="p"
        :rank="sort === 'default' ? i + 1 : 0"
        @open="emit('open', $event)"
      />
    </div>

    <!-- 列表 -->
    <div v-else class="gallery__list">
      <div
        v-for="(p, i) in sorted"
        :key="p.id ?? i"
        class="row"
        @click="emit('open', p)"
      >
        <span class="row__rank">{{ i + 1 }}</span>
        <div class="row__thumb">
          <img v-if="p.image" :src="p.image" :alt="p.title" loading="lazy" referrerpolicy="no-referrer" />
          <AppIcon v-else name="image" :size="18" />
        </div>
        <div class="row__main">
          <h4>{{ p.title }}</h4>
          <div class="row__attrs">
            <span v-for="(a, ai) in listAttrs(p)" :key="ai" class="chip">{{ a }}</span>
          </div>
        </div>
        <div class="row__brand">{{ truncate(p.brand || '—', 8) }}</div>
        <div class="row__sales">
          <AppIcon name="bolt" :size="11" />
          {{ shortNumber(p.sales) }}
        </div>
        <div class="row__price"><i>¥</i>{{ money(p.price) }}</div>
        <AppIcon name="chevronRight" :size="15" class="row__arrow" />
      </div>
    </div>

    <p v-if="total > products.length" class="gallery__tip">
      <AppIcon name="info" :size="13" />
      接口单次最多返回 20 条，共 {{ thousands(total) }} 条命中。可点击「继续筛选」在右侧调整参数重新检索。
    </p>
  </section>
</template>

<style scoped>
.gallery { display: flex; flex-direction: column; gap: 12px; }

/* ---- 头部 ---- */
.gallery__head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}
.gallery__summary { min-width: 0; }
.gallery__summary h3 { font-size: 14.5px; font-weight: 600; color: var(--ink); }
.gallery__summary h3 b {
  color: var(--brand);
  font-family: var(--mono);
  font-size: 16px;
  font-weight: 750;
  margin: 0 2px;
}
.gallery__summary p { font-size: 11.5px; color: var(--ink-3); margin-top: 3px; }

.gallery__tools { margin-left: auto; display: flex; align-items: center; gap: 7px; }

.gallery__sort {
  width: auto;
  height: 30px;
  padding: 0 26px 0 10px;
  font-size: 12px;
  border-radius: var(--r-xs);
  background-color: var(--surface);
  appearance: none;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'><path fill='%238b94a3' d='M6 8.4 1.6 4h8.8z'/></svg>");
  background-repeat: no-repeat;
  background-position: right 8px center;
}

.seg {
  display: inline-flex;
  padding: 2px;
  gap: 2px;
  border-radius: var(--r-xs);
  background: var(--surface-sunken);
}
.seg button {
  width: 28px; height: 26px;
  display: grid; place-items: center;
  border-radius: 6px;
  color: var(--ink-3);
  transition: all 0.16s;
}
.seg button.is-on { background: var(--surface); color: var(--ink); box-shadow: var(--shadow-xs); }

/* ---- 品牌 ---- */
.gallery__brands {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 8px 11px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
}
.gallery__brands-label { font-size: 11.5px; color: var(--ink-3); margin-right: 2px; }
.gallery__refine {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--brand);
}
.gallery__refine:hover { text-decoration: underline; }

/* ---- 网格 ---- */
.gallery__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(196px, 1fr));
  gap: 13px;
}

/* ---- 列表 ---- */
.gallery__list { display: flex; flex-direction: column; gap: 7px; }

.row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 12px;
  border-radius: var(--r-sm);
  border: 1px solid var(--line);
  background: var(--surface);
  cursor: pointer;
  transition: border-color 0.16s, background 0.16s, transform 0.16s;
}
.row:hover { border-color: var(--brand-line); background: var(--surface-hover); transform: translateX(2px); }

.row__rank {
  width: 20px; flex: none;
  text-align: center;
  font-family: var(--mono);
  font-size: 11.5px;
  color: var(--ink-4);
}
.row__thumb {
  width: 48px; height: 48px; flex: none;
  border-radius: var(--r-xs);
  overflow: hidden;
  background: var(--surface-soft);
  border: 1px solid var(--line);
  display: grid; place-items: center;
  color: var(--ink-4);
}
.row__thumb img { width: 100%; height: 100%; object-fit: cover; }
.row__main { flex: 1; min-width: 0; }
.row__main h4 {
  font-size: 12.8px;
  font-weight: 550;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.row__attrs { display: flex; gap: 4px; margin-top: 4px; overflow: hidden; }
.row__attrs .chip { flex: none; }
.row__brand {
  flex: none;
  font-size: 11.5px;
  color: var(--ink-2);
  padding: 2px 8px;
  border-radius: var(--r-xs);
  background: var(--surface-sunken);
}
.row__sales {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  color: var(--ink-3);
  width: 62px;
  justify-content: flex-end;
}
.row__price {
  flex: none;
  width: 92px;
  text-align: right;
  font-family: var(--mono);
  font-size: 15px;
  font-weight: 750;
  color: var(--brand);
}
.row__price i { font-style: normal; font-size: 11px; margin-right: 1px; }
.row__arrow { color: var(--ink-4); flex: none; }
.row:hover .row__arrow { color: var(--brand); }

/* ---- 提示 ---- */
.gallery__tip {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 11.5px;
  color: var(--ink-3);
  line-height: 1.6;
  padding: 9px 11px;
  border-radius: var(--r-sm);
  background: var(--info-soft);
}

@media (max-width: 720px) {
  .gallery__grid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
  .row__brand, .row__sales { display: none; }
  .row__price { width: auto; }
}
</style>
