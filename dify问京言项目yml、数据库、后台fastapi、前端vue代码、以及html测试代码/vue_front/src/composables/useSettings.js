import { reactive, watch, computed } from 'vue'
import { DEFAULT_SETTINGS, STORAGE_KEYS } from '@/config'
import { readJSON, writeJSON } from '@/utils/storage'
import { shopHealth } from '@/api/shop'

const stored = readJSON(STORAGE_KEYS.settings, {}) || {}

export const settings = reactive({
  ...DEFAULT_SETTINGS,
  ...stored,
  // 主题可能来自系统偏好
  theme: stored.theme || (window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
})

/** 商品服务健康状态：unknown | up | down */
export const health = reactive({
  status: 'unknown',
  db: '',
  version: '',
  checkedAt: 0,
  checking: false,
  message: '',
})

let healthTimer = null

export function applyTheme(theme = settings.theme) {
  const root = document.documentElement
  root.dataset.theme = theme
  root.style.colorScheme = theme === 'dark' ? 'dark' : 'light'
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', theme === 'dark' ? '#0d1014' : '#e1251b')
}

export function toggleTheme() {
  settings.theme = settings.theme === 'dark' ? 'light' : 'dark'
}

watch(
  () => ({
    difyBase: settings.difyBase,
    shopBase: settings.shopBase,
    apiKey: settings.apiKey,
    user: settings.user,
    responseMode: settings.responseMode,
    theme: settings.theme,
    showTrace: settings.showTrace,
    railOpen: settings.railOpen,
    sidebarOpen: settings.sidebarOpen,
    inputs: settings.inputs,
  }),
  (value) => writeJSON(STORAGE_KEYS.settings, value),
  { deep: true }
)

watch(() => settings.theme, (theme) => applyTheme(theme), { immediate: true })

export async function checkShopHealth() {
  health.checking = true
  health.message = ''
  try {
    const res = await shopHealth(settings.shopBase)
    health.status = res.code === 0 ? 'up' : 'down'
    health.db = res.data?.db || ''
    health.version = res.data?.version || ''
    if (res.code !== 0) health.message = res.msg || ''
  } catch (err) {
    health.status = 'down'
    health.db = ''
    health.message = err?.message || '连接失败'
  } finally {
    health.checking = false
    health.checkedAt = Date.now()
  }
  return health.status === 'up'
}

/** 页面启动后做一次健康检查，并按 60s 轮询 */
export function startHealthPolling(interval = 60_000) {
  checkShopHealth()
  if (healthTimer) clearInterval(healthTimer)
  healthTimer = setInterval(checkShopHealth, interval)
}

export function stopHealthPolling() {
  if (healthTimer) clearInterval(healthTimer)
  healthTimer = null
}

export const healthLabel = computed(() => {
  if (health.status === 'up') return health.db === 'up' ? '服务正常' : '服务在线 · 数据库异常'
  if (health.status === 'down') return '商品服务未连接'
  return '检测中…'
})

export function useSettings() {
  return { settings, health, healthLabel, applyTheme, toggleTheme, checkShopHealth }
}
