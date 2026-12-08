<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import AppSidebar from './components/AppSidebar.vue'
import AppIcon from './components/AppIcon.vue'
import WelcomePanel from './components/WelcomePanel.vue'
import MessageBubble from './components/MessageBubble.vue'
import ChatComposer from './components/ChatComposer.vue'
import SettingsDialog from './components/SettingsDialog.vue'
import ProductDetailDialog from './components/ProductDetailDialog.vue'
import SearchRail from './components/SearchRail.vue'
import ToastHost from './components/ToastHost.vue'
import {
  settings, health, toggleTheme, checkShopHealth, startHealthPolling, stopHealthPolling,
} from './composables/useSettings'
import {
  activeConversation, sending, liveSteps, turnStartedAt, workflowElapsed,
  sendMessage, stopGenerating, regenerate, createConversation, conversations,
} from './composables/useChat'
import { toast } from './composables/useToast'
import { truncate } from './utils/format'

/* ------------------------------------------------------------------ 状态 */

// 同步读取一次媒体查询：避免移动端首帧闪出侧栏
const mql = window.matchMedia('(max-width: 860px)')

const isMobile = ref(mql.matches)
const settingsOpen = ref(false)
const railOpen = ref(!!settings.railOpen)
const sidebarOpen = ref(mql.matches ? false : settings.sidebarOpen !== false)
const detailProduct = ref(null)
const streamRef = ref(null)

const messages = computed(() => activeConversation.value?.messages || [])
const isEmpty = computed(() => messages.value.length === 0)

const conversationTitle = computed(() => activeConversation.value?.title || '新的对话')
const conversationSubtitle = computed(() => {
  if (!conversations.length || isEmpty.value) return 'AI 智能导购 · 4 万条商品实时检索'
  const turns = messages.value.filter((m) => m.role === 'user').length
  return `${turns} 轮对话 · Dify 工作流驱动`
})

const healthClass = computed(() => {
  if (health.status === 'up') return health.db === 'up' ? 'dot--ok' : 'dot--warn'
  if (health.status === 'down') return 'dot--err'
  return ''
})

/* ------------------------------------------------------------------ 交互 */

function openSettings() {
  settingsOpen.value = true
}

async function handleAsk(payload) {
  if (payload === '__settings__') {
    openSettings()
    return
  }
  const text = String(payload || '').trim()
  if (!text) return
  if (sending.value) {
    toast.warn('上一条还在生成中，请先点击「停止」')
    return
  }
  await sendMessage(text)
}

function openProduct(product) {
  if (!product) return
  detailProduct.value = product
}

function openRail() {
  railOpen.value = true
}

function toggleSidebar() {
  sidebarOpen.value = !sidebarOpen.value
}

/** 选中会话 / 新建会话之后：只在移动端收起抽屉，桌面端保持侧栏可见 */
function onSidebarNavigate() {
  if (isMobile.value) sidebarOpen.value = false
}

function newConversation() {
  createConversation()
  settingsOpen.value = false
  // 移动端新建后把抽屉收起来，直接看对话区
  if (isMobile.value) sidebarOpen.value = false
  nextTick(() => scrollToBottom(true))
}

function scrollToBottom(instant = false) {
  const el = streamRef.value
  if (!el) return
  const run = () => {
    el.scrollTo({ top: el.scrollHeight, behavior: instant ? 'auto' : 'smooth' })
  }
  run()
  // 图片加载后高度会变，补一次
  setTimeout(run, 220)
}

watch(
  () => [messages.value.length, messages.value[messages.value.length - 1]?.status],
  () => { if (!isEmpty.value) nextTick(() => scrollToBottom()) }
)

watch(
  () => liveSteps.value.length,
  () => { if (!isEmpty.value) nextTick(() => scrollToBottom()) }
)

watch(
  () => activeConversation.value?.id,
  () => { nextTick(() => scrollToBottom(true)) }
)

watch(railOpen, (open) => { settings.railOpen = open })

/** 桌面端记住侧栏展开/收起；移动端不覆盖这个偏好 */
watch(sidebarOpen, (open) => {
  if (!isMobile.value) settings.sidebarOpen = open
})

/* --------------------------------------------------------------- 生命周期 */

function syncViewport(e) {
  isMobile.value = e.matches
  // 桌面端恢复用户偏好；移动端默认收起为抽屉
  sidebarOpen.value = e.matches ? false : settings.sidebarOpen !== false
}

function onKeydown(e) {
  const mod = e.ctrlKey || e.metaKey

  if (e.key === 'Escape') {
    if (sidebarOpen.value && isMobile.value) { sidebarOpen.value = false; return }
    if (settingsOpen.value) settingsOpen.value = false
    else if (detailProduct.value) detailProduct.value = null
    else if (railOpen.value) railOpen.value = false
    return
  }

  if (!mod) return

  if (e.key.toLowerCase() === 'b') {
    e.preventDefault()
    toggleSidebar()
  } else if (e.key.toLowerCase() === 'k') {
    e.preventDefault()
    newConversation()
  } else if (e.key === ',') {
    e.preventDefault()
    settingsOpen.value = !settingsOpen.value
  }
}

onMounted(() => {
  mql.addEventListener('change', syncViewport)
  window.addEventListener('keydown', onKeydown)
  startHealthPolling()
})

onBeforeUnmount(() => {
  mql.removeEventListener('change', syncViewport)
  window.removeEventListener('keydown', onKeydown)
  stopHealthPolling()
})
</script>

<template>
  <div class="app" :class="{ 'is-collapsed': !sidebarOpen }">
    <!-- 收起时用 inert 屏蔽内部焦点与无障碍树，避免 Tab 键落到看不见的元素上 -->
    <AppSidebar
      :inert="sidebarOpen ? undefined : true"
      @open-settings="openSettings"
      @refresh-health="checkShopHealth"
      @close="sidebarOpen = false"
      @navigate="onSidebarNavigate"
    />

    <div v-if="isMobile && sidebarOpen" class="sidebar-scrim" @click="sidebarOpen = false" />

    <main class="app__main">
      <!-- ================= 顶栏 ================= -->
      <header class="topbar">
        <button
          class="icon-btn topbar__menu"
          :title="sidebarOpen ? '收起侧栏（Ctrl+B）' : '展开侧栏（Ctrl+B）'"
          @click="toggleSidebar"
        >
          <AppIcon :name="sidebarOpen ? 'panelLeft' : 'menu'" :size="18" />
        </button>

        <span v-if="!sidebarOpen" class="topbar__brand" title="京东问京言">
          <svg viewBox="0 0 32 32" width="16" height="16" aria-hidden="true">
            <path d="M8.5 11.6h15l-1.7 13.9h-11.6z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round" />
            <path d="M12.4 11.6a3.6 3.6 0 0 1 7.2 0" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" />
          </svg>
          <b>问京言</b>
        </span>

        <div class="topbar__title">
          <b>{{ truncate(conversationTitle, 34) }}</b>
          <span>{{ conversationSubtitle }}</span>
        </div>

        <div class="topbar__actions">
          <span class="topbar__pill" :title="`Dify ${settings.difyBase} · ${settings.responseMode}`">
            <span class="dot" :class="healthClass" />
            <span class="topbar__pill-text">问京言 V2</span>
            <em>{{ settings.responseMode === 'streaming' ? '流式' : '阻塞' }}</em>
          </span>

          <button class="icon-btn" title="新建对话（Ctrl+K）" @click="newConversation">
            <AppIcon name="plus" :size="17" />
          </button>
          <button class="icon-btn" :class="{ 'is-on': railOpen }" title="精准检索（直连商品服务）" @click="openRail">
            <AppIcon name="filter" :size="17" />
          </button>
          <button class="icon-btn" :title="settings.theme === 'dark' ? '切换浅色' : '切换深色'" @click="toggleTheme">
            <AppIcon :name="settings.theme === 'dark' ? 'sun' : 'moon'" :size="17" />
          </button>
          <button class="icon-btn" title="设置（Ctrl+,）" @click="openSettings">
            <AppIcon name="settings" :size="17" />
          </button>
        </div>
      </header>

      <!-- ================= 主体 ================= -->
      <div class="app__body">
        <div class="app__center">
          <!-- 首屏：问候 + 输入框 + 推荐问法 -->
          <div v-if="isEmpty" class="landing scroll-y">
            <WelcomePanel @ask="handleAsk">
              <ChatComposer :sending="sending" @send="handleAsk" @stop="stopGenerating" />
            </WelcomePanel>
          </div>

          <!-- 会话：消息流 + 底部输入框 -->
          <template v-else>
            <div ref="streamRef" class="stream scroll-y">
              <div class="stream__list">
                <MessageBubble
                  v-for="m in messages"
                  :key="m.id"
                  :message="m"
                  :streaming="sending && m === messages[messages.length - 1]"
                  :steps="liveSteps"
                  :started-at="turnStartedAt"
                  :live-elapsed="workflowElapsed"
                  @ask="handleAsk"
                  @open-product="openProduct"
                  @regenerate="regenerate"
                  @refine="openRail"
                />
                <div class="stream__pad" />
              </div>
            </div>

            <div class="dock">
              <ChatComposer
                :sending="sending"
                :show-quick="messages.length <= 2"
                @send="handleAsk"
                @stop="stopGenerating"
              />
            </div>
          </template>
        </div>
      </div>
    </main>

    <SearchRail :open="railOpen" @close="railOpen = false" @open-product="openProduct" />
    <ProductDetailDialog v-if="detailProduct" :product="detailProduct" @close="detailProduct = null" />
    <SettingsDialog v-if="settingsOpen" @close="settingsOpen = false" />
    <ToastHost />
  </div>
</template>

<style scoped>
/* ============================ 顶栏 ============================ */
.topbar {
  height: var(--header-h);
  flex: none;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
  border-bottom: 1px solid var(--line);
  background: color-mix(in srgb, var(--surface) 74%, transparent);
  backdrop-filter: blur(18px) saturate(180%);
  -webkit-backdrop-filter: blur(18px) saturate(180%);
  z-index: 10;
}

.topbar__menu { flex: none; }

/* 侧栏收起时在顶栏补一个迷你品牌标识，避免丢失识别度 */
.topbar__brand {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px 0 8px;
  border-radius: var(--r-full);
  background: var(--brand-soft);
  border: 1px solid var(--brand-line);
  color: var(--brand);
  animation: fade-in 0.25s ease both;
}
.topbar__brand b { font-size: 12.5px; font-weight: 700; letter-spacing: 0.01em; }
@media (max-width: 720px) { .topbar__brand b { display: none; } }

.topbar__title { min-width: 0; display: flex; flex-direction: column; line-height: 1.3; }
.topbar__title b {
  font-size: 14px;
  font-weight: 650;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.topbar__title span { font-size: 11px; color: var(--ink-4); }

.topbar__actions { margin-left: auto; display: flex; align-items: center; gap: 5px; }

.topbar__pill {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 30px;
  padding: 0 11px;
  border-radius: var(--r-full);
  background: var(--surface);
  border: 1px solid var(--line);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--ink-2);
  box-shadow: var(--shadow-xs);
}
.topbar__pill em {
  font-style: normal;
  font-size: 10.5px;
  font-weight: 500;
  color: var(--ink-4);
  padding-left: 7px;
  border-left: 1px solid var(--line);
}
@media (max-width: 720px) { .topbar__pill-text, .topbar__pill em { display: none; } }

/* ============================ 主体 ============================ */
.app__body { flex: 1; min-height: 0; display: flex; }
.app__center { flex: 1; min-width: 0; display: flex; flex-direction: column; position: relative; }

/* ---- 首屏 ---- */
.landing {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 26px 20px 34px;
}

/* ---- 消息流 ---- */
.stream { flex: 1; min-height: 0; }

.stream__list {
  width: 100%;
  max-width: 780px;
  margin: 0 auto;
  padding: 26px 20px 0;
  display: flex;
  flex-direction: column;
  gap: 26px;
}

.stream__pad { height: 20px; }

/* ---- 底部输入区 ---- */
.dock {
  flex: none;
  padding: 16px 20px 16px;
  background: linear-gradient(180deg, transparent 0%, var(--bg) 30%);
}

/* ---- 侧栏遮罩 ---- */
.sidebar-scrim {
  position: fixed;
  inset: 0;
  z-index: 70;
  background: rgba(10, 13, 18, 0.42);
  backdrop-filter: blur(2px);
}
</style>
