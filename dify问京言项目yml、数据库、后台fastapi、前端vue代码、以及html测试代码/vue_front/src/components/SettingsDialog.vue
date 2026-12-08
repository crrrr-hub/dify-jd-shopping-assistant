<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import AppIcon from './AppIcon.vue'
import { settings, health, checkShopHealth } from '@/composables/useSettings'
import { blockingChat } from '@/api/dify'
import { shopHealth } from '@/api/shop'
import { clearAllConversations } from '@/composables/useChat'
import { DEFAULT_DIFY_BASE, DEFAULT_SHOP_BASE, DEFAULT_API_KEY } from '@/config'
import { toast } from '@/composables/useToast'

const emit = defineEmits(['close'])

const draft = reactive({
  difyBase: settings.difyBase,
  shopBase: settings.shopBase,
  apiKey: settings.apiKey,
  user: settings.user,
  responseMode: settings.responseMode,
  showTrace: settings.showTrace,
  railOpen: settings.railOpen,
})

const inputsText = ref(JSON.stringify(settings.inputs || {}, null, 2))
const inputsError = ref('')

const difyTest = reactive({ state: 'idle', text: '', elapsed: 0, preview: '' })
const shopTest = reactive({ state: 'idle', text: '' })

const tab = ref('connection')

const dirty = computed(() =>
  draft.difyBase !== settings.difyBase
  || draft.shopBase !== settings.shopBase
  || draft.apiKey !== settings.apiKey
  || draft.user !== settings.user
  || draft.responseMode !== settings.responseMode
)

function validateInputs() {
  try {
    const parsed = JSON.parse(inputsText.value || '{}')
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      inputsError.value = '必须是 JSON 对象，例如 {"history": "16寸"}'
      return null
    }
    inputsError.value = ''
    return parsed
  } catch (err) {
    inputsError.value = 'JSON 解析失败：' + err.message
    return null
  }
}

async function testDify() {
  const inputs = validateInputs()
  if (inputs === null) {
    tab.value = 'advanced'
    toast.error('工作流变量格式有误，请先修正')
    return
  }

  difyTest.state = 'loading'
  difyTest.text = ''
  difyTest.preview = ''
  const t0 = performance.now()
  try {
    const res = await blockingChat({
      baseUrl: draft.difyBase.trim().replace(/\/+$/, ''),
      apiKey: draft.apiKey.trim(),
      user: draft.user.trim() || 'web-selftest',
      query: '你好',
      inputs,
    })
    difyTest.elapsed = Math.round(performance.now() - t0)
    difyTest.state = 'ok'
    difyTest.text = '连接成功，应用可正常对话'
    difyTest.preview = String(res.answer || '').slice(0, 240)
    toast.success('Dify 连接正常')
  } catch (err) {
    difyTest.elapsed = Math.round(performance.now() - t0)
    difyTest.state = 'error'
    difyTest.text = err?.message || '连接失败'
    toast.error('Dify 连接失败')
  }
}

async function testShop() {
  shopTest.state = 'loading'
  shopTest.text = ''
  try {
    const res = await shopHealth(draft.shopBase.trim().replace(/\/+$/, ''))
    shopTest.state = res.code === 0 && res.data?.status === 'up' ? 'ok' : 'warn'
    shopTest.text = res.code === 0
      ? `服务在线 · 数据库 ${res.data?.db ?? '未知'} · 版本 ${res.data?.version ?? '—'}`
      : `code=${res.code} ${res.msg}`
    checkShopHealth()
  } catch (err) {
    shopTest.state = 'error'
    shopTest.text = err?.message || '连接失败'
  }
}

function save() {
  const inputs = validateInputs()
  if (inputs === null) {
    tab.value = 'advanced'
    toast.error('工作流变量格式有误')
    return
  }

  Object.assign(settings, {
    difyBase: draft.difyBase.trim().replace(/\/+$/, ''),
    shopBase: draft.shopBase.trim().replace(/\/+$/, ''),
    apiKey: draft.apiKey.trim(),
    user: draft.user.trim() || settings.user,
    responseMode: draft.responseMode,
    showTrace: draft.showTrace,
    railOpen: draft.railOpen,
    inputs,
  })

  checkShopHealth()
  toast.success('设置已保存')
  emit('close')
}

function resetDefaults() {
  draft.difyBase = DEFAULT_DIFY_BASE
  draft.shopBase = DEFAULT_SHOP_BASE
  draft.apiKey = DEFAULT_API_KEY
  draft.responseMode = 'streaming'
  draft.showTrace = true
  draft.railOpen = true
  difyTest.state = 'idle'
  shopTest.state = 'idle'
  toast.info('已恢复默认值，记得点击保存')
}

function wipe() {
  if (!window.confirm('确定清空浏览器里保存的全部会话记录吗？此操作不可恢复。')) return
  clearAllConversations()
  toast.success('已清空所有会话')
}

onMounted(() => {
  testShop()
})
</script>

<template>
  <div class="dialog-mask" @click.self="emit('close')">
    <div class="dialog settings" role="dialog" aria-modal="true">
      <header class="dialog__head">
        <AppIcon name="settings" :size="16" />
        <h3>设置</h3>
        <span class="spacer" />
        <button class="icon-btn" title="关闭" @click="emit('close')">
          <AppIcon name="close" :size="17" />
        </button>
      </header>

      <nav class="settings__tabs">
        <button :class="{ 'is-on': tab === 'connection' }" @click="tab = 'connection'">
          <AppIcon name="link" :size="14" /> 服务连接
        </button>
        <button :class="{ 'is-on': tab === 'behavior' }" @click="tab = 'behavior'">
          <AppIcon name="zap" :size="14" /> 交互偏好
        </button>
        <button :class="{ 'is-on': tab === 'advanced' }" @click="tab = 'advanced'">
          <AppIcon name="layers" :size="14" /> 高级
        </button>
      </nav>

      <div class="dialog__body">
        <!-- ============ 服务连接 ============ -->
        <template v-if="tab === 'connection'">
          <section class="block">
            <div class="block__head">
              <h4>Dify 应用</h4>
              <span class="tag tag--brand">advanced-chat</span>
            </div>

            <label class="field">
              <span>服务地址</span>
              <input v-model="draft.difyBase" type="text" spellcheck="false" placeholder="http://localhost" />
              <small>Dify 网关根地址，不含 <code>/v1</code>。走 Vite 代理可填 <code>/dify-api</code>。</small>
            </label>

            <label class="field">
              <span>应用 API Key</span>
              <input v-model="draft.apiKey" type="password" spellcheck="false" placeholder="app-xxxxxxxx" />
              <small>应用「访问 API」页面生成的 <code>app-</code> 开头密钥，仅保存在浏览器本地。</small>
            </label>

            <label class="field">
              <span>用户标识 user</span>
              <input v-model="draft.user" type="text" spellcheck="false" placeholder="web-xxxx" />
              <small>同一 user 的对话会被 Dify 归到同一终端用户下。</small>
            </label>

            <label class="field">
              <span>响应模式</span>
              <div class="seg-wide">
                <button
                  :class="{ 'is-on': draft.responseMode === 'streaming' }"
                  @click="draft.responseMode = 'streaming'"
                >
                  流式 streaming
                </button>
                <button
                  :class="{ 'is-on': draft.responseMode === 'blocking' }"
                  @click="draft.responseMode = 'blocking'"
                >
                  阻塞 blocking
                </button>
              </div>
              <small>流式可实时展示工作流节点进度（推荐）；阻塞模式一次返回完整结果。</small>
            </label>

            <div class="test">
              <button class="btn btn--sm" :disabled="difyTest.state === 'loading'" @click="testDify">
                <span v-if="difyTest.state === 'loading'" class="spinner" />
                <AppIcon v-else name="bolt" :size="14" />
                测试对话
              </button>
              <span v-if="difyTest.state !== 'idle'" class="test__result" :class="`is-${difyTest.state}`">
                <template v-if="difyTest.state === 'loading'">正在请求…</template>
                <template v-else>{{ difyTest.text }}<em v-if="difyTest.elapsed"> · {{ difyTest.elapsed }} ms</em></template>
              </span>
            </div>
            <pre v-if="difyTest.preview" class="test__preview">{{ difyTest.preview }}…</pre>
          </section>

          <hr class="divider" />

          <section class="block">
            <div class="block__head">
              <h4>商品服务</h4>
              <span class="tag" :class="health.status === 'up' ? 'tag--ok' : (health.status === 'down' ? 'tag--err' : '')">
                {{ health.status === 'up' ? '在线' : (health.status === 'down' ? '离线' : '未知') }}
              </span>
            </div>

            <label class="field">
              <span>服务地址</span>
              <input v-model="draft.shopBase" type="text" spellcheck="false" placeholder="http://127.0.0.1:8000" />
              <small>fastapi_shop 根地址。走 Vite 代理可填 <code>/shop-api</code>。</small>
            </label>

            <div class="test">
              <button class="btn btn--sm" :disabled="shopTest.state === 'loading'" @click="testShop">
                <span v-if="shopTest.state === 'loading'" class="spinner" />
                <AppIcon v-else name="shield" :size="14" />
                健康检查
              </button>
              <span v-if="shopTest.text" class="test__result" :class="`is-${shopTest.state}`">{{ shopTest.text }}</span>
            </div>
          </section>
        </template>

        <!-- ============ 交互偏好 ============ -->
        <template v-else-if="tab === 'behavior'">
          <section class="block">
            <label class="switch">
              <div>
                <b>展示工作流思考过程</b>
                <em>在回复上方显示「意图识别 → 商品检索 → 生成回复」的实时进度</em>
              </div>
              <input v-model="draft.showTrace" type="checkbox" />
            </label>

            <label class="switch">
              <div>
                <b>默认展开「精准检索」面板</b>
                <em>该面板绕过 Dify，直接带着参数查询商品服务，便于核对每轮导购的候选值</em>
              </div>
              <input v-model="draft.railOpen" type="checkbox" />
            </label>
          </section>

          <hr class="divider" />

          <section class="block">
            <div class="block__head"><h4>数据管理</h4></div>
            <p class="block__note">
              会话记录、设置项都保存在浏览器 localStorage 中（键名以 <code>jdwjy.</code> 开头），不会上传服务器。
            </p>
            <button class="btn btn--sm btn--danger" @click="wipe">
              <AppIcon name="trash" :size="14" />
              清空全部会话记录
            </button>
          </section>
        </template>

        <!-- ============ 高级 ============ -->
        <template v-else>
          <section class="block">
            <div class="block__head">
              <h4>工作流输入变量 inputs</h4>
              <span class="tag" :class="inputsError ? 'tag--err' : 'tag--info'">
                {{ inputsError ? '格式有误' : 'JSON 对象' }}
              </span>
            </div>
            <p class="block__note">
              本工作流的开始节点只有 <code>history</code> 变量，通常留空即可（Dify 会用
              <code>conversation_id</code> 自动维护多轮上下文）。需要传固定值时在此填写。
            </p>
            <textarea v-model="inputsText" rows="6" spellcheck="false" class="mono" @blur="validateInputs" />
            <p v-if="inputsError" class="field-error">{{ inputsError }}</p>
          </section>

          <hr class="divider" />

          <section class="block">
            <div class="block__head"><h4>接口备忘</h4></div>
            <dl class="kv">
              <dt>对话</dt><dd class="mono">POST {{ draft.difyBase }}/v1/chat-messages</dd>
              <dt>商品检索</dt><dd class="mono">POST {{ draft.shopBase }}/api/aiList</dd>
              <dt>商品详情</dt><dd class="mono">GET {{ draft.shopBase }}/api/product/{id}</dd>
              <dt>健康检查</dt><dd class="mono">GET {{ draft.shopBase }}/api/health</dd>
            </dl>
            <p class="block__note">
              返回结构：<code>{"code":0,"msg":"ok","data":[],"total":0}</code>；
              错误码 <code>1001</code> 表示 data 非合法 JSON，<code>1002</code> 表示数据库连接失败。
            </p>
          </section>
        </template>
      </div>

      <footer class="dialog__foot">
        <button class="btn btn--sm btn--ghost" @click="resetDefaults">
          <AppIcon name="refresh" :size="13" />
          恢复默认
        </button>
        <span class="spacer" />
        <span v-if="dirty" class="settings__dirty">有未保存的修改</span>
        <button class="btn btn--sm" @click="emit('close')">取消</button>
        <button class="btn btn--sm btn--primary" @click="save">
          <AppIcon name="check" :size="13" />
          保存
        </button>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.settings { max-width: 640px; }

.settings__tabs {
  display: flex;
  gap: 3px;
  padding: 10px 16px 0;
  border-bottom: 1px solid var(--line);
}
.settings__tabs button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 13px;
  border-radius: var(--r-sm) var(--r-sm) 0 0;
  font-size: 12.8px;
  font-weight: 550;
  color: var(--ink-3);
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  transition: color 0.16s, border-color 0.16s, background 0.16s;
}
.settings__tabs button:hover { color: var(--ink); background: var(--surface-soft); }
.settings__tabs button.is-on { color: var(--brand); border-bottom-color: var(--brand); background: var(--brand-soft); }

.block { display: flex; flex-direction: column; gap: 13px; }
.block + .divider { margin: 20px 0; }
.block__head { display: flex; align-items: center; gap: 8px; }
.block__head h4 { font-size: 13.5px; }
.block__head .tag { margin-left: auto; }
.block__note { font-size: 11.5px; color: var(--ink-3); line-height: 1.7; }
.block__note code { background: var(--surface-sunken); padding: 1px 5px; border-radius: 5px; font-size: 11px; }

.seg-wide {
  display: flex;
  gap: 3px;
  padding: 3px;
  border-radius: var(--r-sm);
  background: var(--surface-sunken);
}
.seg-wide button {
  flex: 1;
  height: 30px;
  border-radius: var(--r-xs);
  font-size: 12.5px;
  color: var(--ink-2);
  transition: all 0.16s;
}
.seg-wide button.is-on { background: var(--surface); color: var(--brand); font-weight: 600; box-shadow: var(--shadow-xs); }

.test { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.test__result { font-size: 11.5px; color: var(--ink-3); }
.test__result.is-ok { color: var(--ok); }
.test__result.is-warn { color: var(--warn); }
.test__result.is-error { color: var(--err); }
.test__result em { font-style: normal; color: var(--ink-4); }

.test__preview {
  margin: 0;
  padding: 10px 12px;
  border-radius: var(--r-sm);
  background: var(--surface-soft);
  border: 1px solid var(--line);
  font-family: var(--mono);
  font-size: 11px;
  line-height: 1.6;
  color: var(--ink-2);
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 130px;
  overflow: auto;
}

.switch {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 13px;
  border-radius: var(--r-sm);
  border: 1px solid var(--line);
  background: var(--surface-soft);
  cursor: pointer;
}
.switch b { display: block; font-size: 13px; font-weight: 600; }
.switch em {
  display: block;
  font-style: normal;
  font-size: 11.5px;
  color: var(--ink-3);
  line-height: 1.6;
  margin-top: 2px;
}
.switch input[type="checkbox"] {
  width: 38px;
  height: 21px;
  flex: none;
  appearance: none;
  border-radius: 99px;
  background: var(--line-strong);
  position: relative;
  cursor: pointer;
  transition: background 0.2s;
  border: none;
  padding: 0;
}
.switch input[type="checkbox"]::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: 17px;
  height: 17px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.24);
  transition: transform 0.2s;
}
.switch input[type="checkbox"]:checked { background: var(--brand); }
.switch input[type="checkbox"]:checked::after { transform: translateX(17px); }

.field-error { font-size: 11.5px; color: var(--err); }

.settings__dirty {
  font-size: 11.5px;
  color: var(--warn);
  margin-right: 4px;
}
</style>
