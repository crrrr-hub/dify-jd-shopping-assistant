<script setup>
import { ref, computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { settings, health, healthLabel, toggleTheme } from '@/composables/useSettings'
import { sortedConversations, activeId, createConversation, removeConversation } from '@/composables/useChat'
import { fromNow, truncate } from '@/utils/format'
import { toast } from '@/composables/useToast'

/**
 * close    —— 用户明确要求收起/关闭侧栏（折叠按钮、移动端 X）
 * navigate —— 用户选了会话或新建会话，是否收起由父级按移动端/桌面端决定
 */
const emit = defineEmits(['open-settings', 'close', 'navigate'])

const keyword = ref('')
const editingId = ref('')
const editingTitle = ref('')
const confirmId = ref('')

const list = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  if (!kw) return sortedConversations.value
  return sortedConversations.value.filter((c) => {
    if (String(c.title || '').toLowerCase().includes(kw)) return true
    return c.messages?.some((m) => String(m.content || '').toLowerCase().includes(kw))
  })
})

const messageCount = (conv) => (conv.messages || []).filter((m) => m.role === 'user').length

function onNew() {
  const conv = createConversation()
  emit('navigate')
  return conv
}

function selectConv(id) {
  if (id === activeId.value) return
  activeId.value = id
  emit('navigate')
}

function startRename(conv) {
  editingId.value = conv.id
  editingTitle.value = conv.title
}

function commitRename(conv) {
  const title = editingTitle.value.trim()
  if (title) conv.title = truncate(title, 30)
  editingId.value = ''
}

function askRemove(id) {
  if (confirmId.value === id) {
    removeConversation(id)
    confirmId.value = ''
    toast.success('会话已删除')
    return
  }
  confirmId.value = id
  setTimeout(() => {
    if (confirmId.value === id) confirmId.value = ''
  }, 3000)
}

const healthClass = computed(() => {
  if (health.status === 'up') return health.db === 'up' ? 'dot--ok' : 'dot--warn'
  if (health.status === 'down') return 'dot--err'
  return ''
})
</script>

<template>
  <aside class="app__sidebar sidebar">
    <div class="sidebar__inner">
    <div class="sidebar__brand">
      <span class="sidebar__logo">
        <svg viewBox="0 0 32 32" width="22" height="22" aria-hidden="true">
          <path d="M8.5 11.6h15l-1.7 13.9h-11.6z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" />
          <path d="M12.4 11.6a3.6 3.6 0 0 1 7.2 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" />
        </svg>
      </span>
      <span class="sidebar__title">
        <b>京东问京言</b>
        <em>AI 智能导购</em>
      </span>
      <button
        class="icon-btn sidebar__collapse"
        title="收起侧栏（Ctrl+B）"
        @click="emit('close')"
      >
        <AppIcon name="panelLeft" :size="17" />
      </button>
      <button class="icon-btn sidebar__close" title="关闭" @click="emit('close')">
        <AppIcon name="close" :size="17" />
      </button>
    </div>

    <div class="sidebar__actions">
      <button class="btn btn--primary btn--block" @click="onNew">
        <AppIcon name="plus" :size="16" />
        开始新对话
      </button>
    </div>

    <div class="sidebar__search">
      <AppIcon name="search" :size="15" class="sidebar__search-icon" />
      <input v-model="keyword" type="text" placeholder="搜索历史会话…" spellcheck="false" />
      <button v-if="keyword" class="icon-btn sidebar__search-clear" title="清空" @click="keyword = ''">
        <AppIcon name="close" :size="14" />
      </button>
    </div>

    <div class="sidebar__list scroll-y">
      <div class="sidebar__section">
        <span>历史会话</span>
        <em>{{ sortedConversations.length }}</em>
      </div>

      <p v-if="!list.length" class="sidebar__empty">
        {{ keyword ? '没有匹配的会话' : '还没有对话，点击上方开始吧' }}
      </p>

      <div
        v-for="conv in list"
        :key="conv.id"
        class="conv"
        :class="{ 'is-active': conv.id === activeId }"
        @click="selectConv(conv.id)"
      >
        <div class="conv__head">
          <span class="conv__icon">
            <AppIcon :name="conv.id === activeId ? 'zap' : 'history'" :size="14" />
          </span>
          <input
            v-if="editingId === conv.id"
            v-model="editingTitle"
            class="conv__rename"
            type="text"
            @click.stop
            @keydown.enter.prevent="commitRename(conv)"
            @keydown.esc="editingId = ''"
            @blur="commitRename(conv)"
            v-focus
          />
          <span v-else class="conv__title" @dblclick.stop="startRename(conv)">{{ conv.title }}</span>
        </div>

        <div class="conv__meta">
          <span>{{ messageCount(conv) }} 轮 · {{ fromNow(conv.updatedAt) }}</span>
        </div>

        <div class="conv__tools" @click.stop>
          <button class="conv__tool" title="重命名" @click="startRename(conv)">
            <AppIcon name="wand" :size="13" />
          </button>
          <button
            class="conv__tool conv__tool--danger"
            :title="confirmId === conv.id ? '再点一次确认删除' : '删除会话'"
            @click="askRemove(conv.id)"
          >
            <AppIcon :name="confirmId === conv.id ? 'check' : 'trash'" :size="13" />
          </button>
        </div>
      </div>
    </div>

    <div class="sidebar__foot">
      <div class="health" :title="health.message || '商品服务健康状态'">
        <span class="dot" :class="healthClass" />
        <span class="health__text">{{ healthLabel }}</span>
        <button class="health__refresh" title="重新检测" @click="$emit('refresh-health')">
          <AppIcon name="refresh" :size="12" />
        </button>
      </div>

      <div class="sidebar__foot-row">
        <button class="btn btn--sm btn--ghost" @click="toggleTheme">
          <AppIcon :name="settings.theme === 'dark' ? 'sun' : 'moon'" :size="15" />
          {{ settings.theme === 'dark' ? '浅色' : '深色' }}
        </button>
        <button class="btn btn--sm btn--ghost" @click="emit('open-settings')">
          <AppIcon name="settings" :size="15" />
          设置
        </button>
      </div>
    </div>
    </div>
  </aside>
</template>

<script>
export default {
  directives: {
    focus: {
      mounted(el) {
        el.focus()
        el.select?.()
      },
    },
  },
}
</script>

<style scoped>
.sidebar {
  width: var(--sidebar-w);
  flex: none;
  overflow: hidden;
  background: color-mix(in srgb, var(--surface) 72%, transparent);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
  border-right: 1px solid var(--line);
  transition: width 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.3s cubic-bezier(0.22, 1, 0.36, 1),
    border-color 0.2s;
}

/* 折叠时内容不重排，靠外层 overflow 裁切，动画更顺 */
.sidebar__inner {
  width: var(--sidebar-w);
  height: 100%;
  display: flex;
  flex-direction: column;
}

/* ---- 品牌 ---- */
.sidebar__brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 16px 12px;
}
.sidebar__logo {
  width: 38px;
  height: 38px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 12px;
  background: var(--brand-grad);
  color: #fff;
  box-shadow: var(--shadow-brand);
}
.sidebar__title { flex: 1; display: flex; flex-direction: column; min-width: 0; line-height: 1.25; }
.sidebar__title b {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sidebar__title em {
  font-style: normal;
  font-size: 11px;
  color: var(--ink-3);
  letter-spacing: 0.06em;
}
.sidebar__collapse { flex: none; }
.sidebar__close { display: none; flex: none; }
@media (max-width: 860px) {
  .sidebar__collapse { display: none; }
  .sidebar__close { display: inline-flex; }
}

/* ---- 操作 ---- */
.sidebar__actions { padding: 4px 14px 12px; }

.sidebar__search {
  position: relative;
  margin: 0 14px 12px;
  display: flex;
  align-items: center;
}
.sidebar__search input {
  height: 34px;
  padding-left: 32px;
  padding-right: 30px;
  background: var(--surface-soft);
  border-color: var(--line);
  font-size: 12.5px;
}
.sidebar__search-icon {
  position: absolute;
  left: 10px;
  color: var(--ink-3);
  pointer-events: none;
}
.sidebar__search-clear { position: absolute; right: 3px; width: 26px; height: 26px; }

/* ---- 列表 ---- */
.sidebar__list { flex: 1; min-height: 0; padding: 0 10px 10px; }

.sidebar__section {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 6px 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--ink-3);
  text-transform: uppercase;
}
.sidebar__section em {
  font-style: normal;
  margin-left: auto;
  background: var(--surface-sunken);
  border-radius: 99px;
  padding: 0 7px;
  font-size: 10.5px;
  letter-spacing: 0;
}
.sidebar__empty {
  padding: 22px 10px;
  text-align: center;
  font-size: 12.5px;
  color: var(--ink-3);
  line-height: 1.7;
}

.conv {
  position: relative;
  padding: 9px 10px 9px 12px;
  border-radius: var(--r-sm);
  cursor: pointer;
  border: 1px solid transparent;
  transition: background 0.15s, border-color 0.15s;
  margin-bottom: 2px;
}
.conv:hover { background: var(--surface-hover); }
.conv.is-active {
  background: var(--surface);
  border-color: var(--brand-line);
  box-shadow: var(--shadow-xs);
}
.conv.is-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 20px;
  border-radius: 0 3px 3px 0;
  background: var(--brand-grad);
}

.conv__head { display: flex; align-items: center; gap: 7px; }
.conv__icon { color: var(--ink-4); display: grid; place-items: center; }
.conv.is-active .conv__icon { color: var(--brand); }
.conv__title {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  font-weight: 550;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.conv__rename {
  flex: 1;
  height: 24px;
  padding: 0 6px;
  font-size: 12.5px;
  border-radius: var(--r-xs);
}
.conv__meta {
  padding-left: 21px;
  font-size: 11px;
  color: var(--ink-4);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.conv__tools {
  position: absolute;
  right: 6px;
  top: 50%;
  transform: translateY(-50%);
  display: none;
  gap: 2px;
  background: color-mix(in srgb, var(--surface) 92%, transparent);
  backdrop-filter: blur(6px);
  border-radius: var(--r-xs);
  padding: 2px;
}
.conv:hover .conv__tools { display: flex; }
.conv__tool {
  width: 24px; height: 24px;
  display: grid; place-items: center;
  border-radius: 6px;
  color: var(--ink-3);
}
.conv__tool:hover { background: var(--surface-sunken); color: var(--ink); }
.conv__tool--danger:hover { background: var(--err-soft); color: var(--err); }

/* ---- 底部 ---- */
.sidebar__foot {
  padding: 12px 14px 14px;
  border-top: 1px solid var(--line);
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.health {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  font-size: 12px;
  color: var(--ink-2);
}
.health__text { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.health__refresh {
  width: 22px; height: 22px;
  display: grid; place-items: center;
  border-radius: 6px;
  color: var(--ink-3);
}
.health__refresh:hover { background: var(--surface-sunken); color: var(--brand); }

.sidebar__foot-row { display: flex; gap: 6px; }
.sidebar__foot-row .btn { flex: 1; }
</style>
