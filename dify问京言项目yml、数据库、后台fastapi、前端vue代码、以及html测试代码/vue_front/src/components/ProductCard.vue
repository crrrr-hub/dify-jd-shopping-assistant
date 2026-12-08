<script setup>
import { computed, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import { money, shortNumber, truncate } from '@/utils/format'
import { attrLabel, CARD_ATTR_ORDER } from '@/config'

const props = defineProps({
  product: { type: Object, required: true },
  rank: { type: Number, default: 0 },
  dense: { type: Boolean, default: false },
})

defineEmits(['open'])

const broken = ref(false)

const attrs = computed(() => {
  const raw = props.product.attrs
  if (!raw || typeof raw !== 'object') return []
  const keys = Object.keys(raw).filter((k) => k !== 'brand' && raw[k] !== '' && raw[k] != null)
  keys.sort((a, b) => {
    const ia = CARD_ATTR_ORDER.indexOf(a)
    const ib = CARD_ATTR_ORDER.indexOf(b)
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib)
  })
  return keys.map((k) => ({ key: k, label: attrLabel(k), value: String(raw[k]) }))
})

const shown = computed(() => attrs.value.slice(0, props.dense ? 2 : 4))
const restCount = computed(() => Math.max(0, attrs.value.length - shown.value.length))
</script>

<template>
  <article class="pcard" @click="$emit('open', product)">
    <div class="pcard__media">
      <img
        v-if="product.image && !broken"
        :src="product.image"
        :alt="product.title"
        loading="lazy"
        referrerpolicy="no-referrer"
        @error="broken = true"
      />
      <div v-else class="pcard__placeholder">
        <AppIcon name="image" :size="24" />
        <span>暂无图片</span>
      </div>

      <span v-if="rank > 0 && rank <= 3" class="pcard__rank" :class="`pcard__rank--${rank}`">
        TOP{{ rank }}
      </span>
      <span v-if="product.status === 0" class="pcard__off">已下架</span>

      <div class="pcard__shine" />
    </div>

    <div class="pcard__body">
      <h4 class="pcard__title">{{ product.title }}</h4>

      <div class="pcard__price-row">
        <span class="pcard__price"><i>¥</i>{{ money(product.price) }}</span>
        <span class="pcard__sales">
          <AppIcon name="bolt" :size="11" />
          销量 {{ shortNumber(product.sales) }}
        </span>
      </div>

      <div class="pcard__attrs">
        <span v-if="product.brand" class="chip chip--brand">{{ truncate(product.brand, 10) }}</span>
        <span v-for="a in shown" :key="a.key" class="chip">
          <b>{{ a.label }}</b>{{ truncate(a.value, 12) }}
        </span>
        <span v-if="restCount" class="chip chip--more">+{{ restCount }}</span>
      </div>

      <div class="pcard__foot">
        <span class="pcard__id mono">#{{ product.id }}</span>
        <span class="pcard__more">
          查看详情
          <AppIcon name="chevronRight" :size="13" />
        </span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.pcard {
  display: flex;
  flex-direction: column;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--r-md);
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.22s, border-color 0.22s;
}
.pcard:hover {
  transform: translateY(-4px);
  border-color: var(--brand-line);
  box-shadow: 0 14px 30px rgba(15, 20, 32, 0.12);
}

/* ---- 图片 ---- */
.pcard__media {
  position: relative;
  aspect-ratio: 1 / 1;
  background: var(--surface-soft);
  overflow: hidden;
}
.pcard__media img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}
.pcard:hover .pcard__media img { transform: scale(1.06); }

.pcard__placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: var(--ink-4);
  font-size: 11px;
  background: repeating-linear-gradient(45deg, var(--surface-soft), var(--surface-soft) 9px, var(--surface-sunken) 9px, var(--surface-sunken) 18px);
}

.pcard__shine {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 58%, rgba(0, 0, 0, 0.28) 100%);
  opacity: 0;
  transition: opacity 0.25s;
  pointer-events: none;
}
.pcard:hover .pcard__shine { opacity: 1; }

.pcard__rank {
  position: absolute;
  top: 9px;
  left: 9px;
  padding: 2px 8px;
  border-radius: var(--r-full);
  font-size: 10.5px;
  font-weight: 750;
  letter-spacing: 0.04em;
  color: #fff;
  background: linear-gradient(135deg, #ffb340, #f09000);
  box-shadow: 0 3px 10px rgba(240, 144, 0, 0.45);
}
.pcard__rank--1 { background: linear-gradient(135deg, #ff5a45, #e1251b); box-shadow: 0 3px 10px rgba(225, 37, 27, 0.45); }
.pcard__rank--2 { background: linear-gradient(135deg, #ff8f6b, #ef6c3f); box-shadow: 0 3px 10px rgba(239, 108, 63, 0.4); }

.pcard__off {
  position: absolute;
  top: 9px;
  right: 9px;
  padding: 2px 8px;
  border-radius: var(--r-full);
  background: rgba(15, 20, 32, 0.72);
  color: #fff;
  font-size: 10.5px;
  font-weight: 600;
}

/* ---- 正文 ---- */
.pcard__body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 11px 12px 10px;
}

.pcard__title {
  font-size: 12.8px;
  font-weight: 550;
  line-height: 1.5;
  color: var(--ink);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.9em;
}

.pcard__price-row { display: flex; align-items: baseline; gap: 8px; }
.pcard__price {
  color: var(--brand);
  font-size: 18px;
  font-weight: 750;
  letter-spacing: -0.02em;
  font-family: var(--mono);
  line-height: 1.1;
}
.pcard__price i { font-style: normal; font-size: 12px; font-weight: 700; margin-right: 1px; }
.pcard__sales {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  color: var(--ink-3);
  white-space: nowrap;
}

.pcard__attrs { display: flex; flex-wrap: wrap; gap: 4px; min-height: 22px; }
.pcard__attrs .chip { max-width: 100%; overflow: hidden; }
.chip--brand { background: var(--brand-soft); color: var(--brand); font-weight: 600; }
.chip--more { background: transparent; border-color: var(--line-strong); color: var(--ink-3); }

.pcard__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 7px;
  margin-top: auto;
  border-top: 1px dashed var(--line);
  font-size: 11px;
}
.pcard__id { color: var(--ink-4); }
.pcard__more {
  display: inline-flex;
  align-items: center;
  gap: 1px;
  color: var(--ink-3);
  font-weight: 550;
  transition: color 0.16s, transform 0.16s;
}
.pcard:hover .pcard__more { color: var(--brand); transform: translateX(2px); }
</style>
