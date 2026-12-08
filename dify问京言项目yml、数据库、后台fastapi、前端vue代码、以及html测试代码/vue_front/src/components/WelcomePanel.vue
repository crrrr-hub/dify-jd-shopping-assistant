<script setup>
import AppIcon from './AppIcon.vue'
import { SUGGESTION_GROUPS } from '@/config'
import { settings, health } from '@/composables/useSettings'

const emit = defineEmits(['ask'])

const GROUP_ICONS = { 手机: 'phone', 电脑: 'grid', 服饰: 'heart' }
const FALLBACK_ICONS = ['package', 'layers', 'cart', 'tag']

const groupIcon = (title, index) => GROUP_ICONS[title] || FALLBACK_ICONS[index % FALLBACK_ICONS.length]

const serviceText = () => {
  if (health.status === 'up') return health.db === 'up' ? '商品服务正常' : '商品服务在线 · 数据库异常'
  if (health.status === 'down') return '商品服务未连接'
  return '正在检测服务…'
}

const serviceDot = () => {
  if (health.status === 'up') return health.db === 'up' ? 'dot--ok' : 'dot--warn'
  if (health.status === 'down') return 'dot--err'
  return ''
}
</script>

<template>
  <div class="landing">
    <!-- ============ 问候 ============ -->
    <section class="hero">
      <span class="hero__mark">
        <svg viewBox="0 0 32 32" width="27" height="27" aria-hidden="true">
          <path d="M8.5 11.6h15l-1.7 13.9h-11.6z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" />
          <path d="M12.4 11.6a3.6 3.6 0 0 1 7.2 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
        </svg>
        <span class="hero__mark-glow" />
      </span>

      <h1 class="hero__title">
        你好，我是<span class="hero__brand">问京言</span>
      </h1>
      <p class="hero__sub">
        你的 AI 智能导购。说出想买什么，我会一步步问清需求，<br class="hero__br" />
        再从 4 万条商品里帮你挑出最合适的几件。
      </p>

      <div class="hero__chips">
        <span class="hero__chip"><AppIcon name="zap" :size="12" /> 一句话直达</span>
        <span class="hero__chip"><AppIcon name="filter" :size="12" /> 多轮精准追问</span>
        <span class="hero__chip"><AppIcon name="package" :size="12" /> 12 大品类 · 4 万商品</span>
      </div>
    </section>

    <!-- ============ 输入框（由父级注入） ============ -->
    <div class="landing__composer">
      <slot />
    </div>

    <!-- ============ 推荐问法 ============ -->
    <section class="suggest">
      <header class="suggest__head">
        <AppIcon name="sparkles" :size="13" />
        <span>试试这样问</span>
      </header>

      <div class="suggest__groups">
        <div v-for="(group, index) in SUGGESTION_GROUPS" :key="group.title" class="sgroup">
          <span class="sgroup__label">
            <span class="sgroup__name">
              <AppIcon :name="groupIcon(group.title, index)" :size="13" />
              {{ group.title }}
            </span>
            <em>{{ group.desc }}</em>
          </span>
          <div class="sgroup__items">
            <button
              v-for="q in group.items"
              :key="q"
              class="pill"
              @click="emit('ask', q)"
            >
              {{ q }}
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- ============ 状态 ============ -->
    <footer class="landing__foot">
      <span class="dot" :class="serviceDot()" />
      <span>{{ serviceText() }}</span>
      <span class="sep" />
      <span>Dify <span class="mono">{{ settings.difyBase }}</span></span>
      <span class="sep" />
      <span>对话记录仅保存在本地浏览器</span>
    </footer>
  </div>
</template>

<style scoped>
.landing {
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  padding: 8px 4px 34px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 26px;
  animation: fade-up 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
}

/* ---------------- 问候 ---------------- */
.hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 12px;
  padding-top: 8px;
}

.hero__mark {
  position: relative;
  width: 54px;
  height: 54px;
  display: grid;
  place-items: center;
  border-radius: 17px;
  background: var(--brand-grad);
  color: #fff;
  box-shadow: var(--shadow-brand);
}
.hero__mark-glow {
  position: absolute;
  inset: -14px;
  border-radius: 24px;
  background: color-mix(in srgb, var(--brand) 34%, transparent);
  filter: blur(20px);
  z-index: -1;
  opacity: 0.6;
}

.hero__title {
  font-size: clamp(24px, 3vw, 32px);
  font-weight: 750;
  letter-spacing: -0.028em;
  margin-top: 4px;
}
.hero__brand {
  background: var(--brand-grad);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  padding: 0 3px;
}

.hero__sub {
  font-size: 14px;
  line-height: 1.85;
  color: var(--ink-2);
  max-width: 560px;
}

.hero__chips { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 2px; }
.hero__chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 11px;
  border-radius: var(--r-full);
  background: var(--surface);
  border: 1px solid var(--line);
  font-size: 11.5px;
  color: var(--ink-2);
  box-shadow: var(--shadow-xs);
}

/* ---------------- 输入框容器 ---------------- */
.landing__composer { width: 100%; }

/* ---------------- 推荐问法 ---------------- */
.suggest { width: 100%; display: flex; flex-direction: column; gap: 12px; }

.suggest__head {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  font-weight: 600;
  color: var(--ink-3);
  letter-spacing: 0.04em;
}

.suggest__groups { display: flex; flex-direction: column; gap: 9px; }

.sgroup {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--r-md);
  background: color-mix(in srgb, var(--surface) 76%, transparent);
  border: 1px solid var(--line);
  transition: border-color 0.2s;
}
.sgroup:hover { border-color: var(--brand-line); }

.sgroup__label {
  flex: none;
  width: 130px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  padding-top: 3px;
}
.sgroup__name {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 650;
  color: var(--ink);
}
.sgroup__label em {
  font-style: normal;
  font-size: 10.5px;
  font-weight: 400;
  color: var(--ink-4);
  line-height: 1.45;
}

.sgroup__items { flex: 1; min-width: 0; display: flex; flex-wrap: wrap; gap: 6px; }

.pill {
  padding: 5px 12px;
  border-radius: var(--r-full);
  background: var(--surface);
  border: 1px solid var(--line-strong);
  font-size: 12.3px;
  color: var(--ink-2);
  text-align: left;
  transition: all 0.17s cubic-bezier(0.22, 1, 0.36, 1);
}
.pill:hover {
  border-color: var(--brand);
  color: var(--brand);
  background: var(--brand-soft);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(225, 37, 27, 0.14);
}

/* ---------------- 状态 ---------------- */
.landing__foot {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 11px;
  color: var(--ink-4);
}
.landing__foot .sep { width: 1px; height: 10px; background: var(--line-strong); }

@media (max-width: 720px) {
  .landing { gap: 20px; padding-bottom: 20px; }
  .hero__br { display: none; }
  .sgroup { flex-direction: column; gap: 7px; }
  .sgroup__label { width: auto; padding-top: 0; flex-direction: row; align-items: baseline; gap: 7px; }
}
</style>
