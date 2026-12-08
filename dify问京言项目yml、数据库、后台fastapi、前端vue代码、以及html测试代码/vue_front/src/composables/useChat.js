import { reactive, ref, computed, watch } from 'vue'
import { STORAGE_KEYS, NODE_LABELS } from '@/config'
import { readJSON, writeJSON } from '@/utils/storage'
import { uid, truncate } from '@/utils/format'
import { streamChat, DifyError } from '@/api/dify'
import { parseDifyAnswer } from '@/utils/answerParser'
import { settings } from '@/composables/useSettings'
import { toast } from '@/composables/useToast'

/* ------------------------------------------------------------------ 状态 */

const storedConversations = readJSON(STORAGE_KEYS.conversations, [])
const storedActive = readJSON(STORAGE_KEYS.activeId, '')

export const conversations = reactive(Array.isArray(storedConversations) ? storedConversations : [])
export const activeId = ref(
  conversations.some((c) => c.id === storedActive) ? storedActive : (conversations[0]?.id ?? '')
)
export const sending = ref(false)
export const streamingText = ref('')
export const liveSteps = ref([])
export const lastError = ref('')
/** 本轮开始时间戳，用于「正在思考 · 已用时 x 秒」实时计时 */
export const turnStartedAt = ref(0)
/** 本轮工作流总耗时（秒），来自 workflow_finished 事件 */
export const workflowElapsed = ref(0)

let controller = null

/* -------------------------------------------------------------- 持久化 */

watch(
  conversations,
  (list) => {
    // 只保留最近 40 个会话，避免 localStorage 膨胀
    if (list.length > 40) conversations.splice(40)
    writeJSON(STORAGE_KEYS.conversations, JSON.parse(JSON.stringify(list)))
  },
  { deep: true }
)

watch(activeId, (id) => writeJSON(STORAGE_KEYS.activeId, id))

/* ---------------------------------------------------------------- 工具 */

export const activeConversation = computed(
  () => conversations.find((c) => c.id === activeId.value) || null
)

export const sortedConversations = computed(() =>
  [...conversations].sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0))
)

function touch(conv) {
  conv.updatedAt = Date.now()
}

export function createConversation({ activate = true } = {}) {
  const conv = {
    id: uid('conv'),
    title: '新的对话',
    difyConversationId: '',
    createdAt: Date.now(),
    updatedAt: Date.now(),
    messages: [],
  }
  conversations.unshift(conv)
  if (activate) activeId.value = conv.id
  return conv
}

export function ensureConversation() {
  if (activeConversation.value) return activeConversation.value
  return createConversation()
}

export function removeConversation(id) {
  const index = conversations.findIndex((c) => c.id === id)
  if (index < 0) return
  conversations.splice(index, 1)
  if (activeId.value === id) activeId.value = conversations[0]?.id ?? ''
  if (!conversations.length) createConversation()
}

export function renameConversation(id, title) {
  const conv = conversations.find((c) => c.id === id)
  if (conv) {
    conv.title = truncate(title, 30) || '新的对话'
    touch(conv)
  }
}

export function clearAllConversations() {
  conversations.splice(0, conversations.length)
  createConversation()
}

/* ------------------------------------------------------------ 消息模型 */

function makeUserMessage(content) {
  return { id: uid('msg'), role: 'user', content, createdAt: Date.now(), status: 'done' }
}

function makeAssistantMessage() {
  return {
    id: uid('msg'),
    role: 'assistant',
    content: '',
    createdAt: Date.now(),
    status: 'pending',
    parsed: null,
    error: '',
    trace: [],
    meta: {},
  }
}

/* ------------------------------------------------------- 工作流节点追踪 */

function labelOf(title) {
  return NODE_LABELS[title] || title || '处理中'
}

function onNodeStarted(step) {
  step.index = liveSteps.value.length
  step.status = 'running'
  liveSteps.value.push(step)
}

function onNodeFinished(title, status, elapsedTime) {
  const step = [...liveSteps.value].reverse().find((s) => s.title === title && s.status === 'running')
  if (step) {
    step.status = status === 'failed' ? 'failed' : 'done'
    // 注意：Dify 的 elapsed_time 单位是「秒」，不是毫秒
    step.elapsed = Number(elapsedTime) || 0
  }
}

function snapshotSteps() {
  return liveSteps.value.map((s) => ({ ...s }))
}

/* ------------------------------------------------------------------ 发送 */

async function runTurn(conv, assistantMessage, query, historyText) {
  sending.value = true
  streamingText.value = ''
  liveSteps.value = []
  lastError.value = ''
  workflowElapsed.value = 0
  turnStartedAt.value = Date.now()
  controller = new AbortController()

  const startedAt = performance.now()
  assistantMessage.status = 'streaming'

  // 工作流开始节点的 history 变量会被导购大模型引用，用于理解上一轮已经确定的条件
  const inputs = { ...(settings.inputs || {}) }
  if (!inputs.history && historyText) inputs.history = historyText

  try {
    const result = await streamChat({
      baseUrl: settings.difyBase,
      apiKey: settings.apiKey,
      user: settings.user,
      query,
      conversationId: conv.difyConversationId || '',
      inputs,
      signal: controller.signal,
      onEvent(event) {
        const data = event.data || {}
        switch (event.event) {
          case 'node_started':
            onNodeStarted({ title: data.title, type: data.node_type, label: labelOf(data.title) })
            break
          case 'node_finished':
            onNodeFinished(data.title, data.status, data.elapsed_time)
            break
          case 'message':
            streamingText.value += event.answer ?? ''
            break
          case 'message_replace':
            streamingText.value = event.answer ?? ''
            break
          case 'workflow_finished':
            workflowElapsed.value = Number(data.elapsed_time) || 0
            break
          default:
            break
        }
      },
    })

    if (result.conversationId) conv.difyConversationId = result.conversationId
    assistantMessage.content = result.answer
    assistantMessage.parsed = parseDifyAnswer(result.answer)
    assistantMessage.trace = snapshotSteps()
    assistantMessage.meta = {
      elapsed: Math.round(performance.now() - startedAt),
      workflowElapsed: workflowElapsed.value,
      usage: result.usage || null,
      conversationId: result.conversationId,
      parseMode: assistantMessage.parsed.parseMode,
    }
    assistantMessage.status = 'done'

    if (assistantMessage.parsed.hasProducts) {
      assistantMessage.parsed.products.forEach((p) => {
        if (p.price != null) p.price = Number(p.price)
      })
    }

    // 用首个问题自动命名会话
    if (!conv.messages.some((m) => m.role === 'assistant' && m.status === 'done' && m.id !== assistantMessage.id)) {
      const firstUser = conv.messages.find((m) => m.role === 'user')
      if (firstUser && (conv.title === '新的对话' || !conv.title)) {
        conv.title = truncate(firstUser.content, 28)
      }
    }
  } catch (err) {
    const aborted = err && err.name === 'AbortError'
    assistantMessage.status = aborted ? 'stopped' : 'error'
    assistantMessage.error = aborted
      ? '已停止生成'
      : err instanceof DifyError
        ? err.message
        : `请求失败：${err?.message || err}`
    if (!aborted) lastError.value = assistantMessage.error
    if (aborted && streamingText.value) {
      assistantMessage.content = streamingText.value
      assistantMessage.parsed = parseDifyAnswer(streamingText.value)
    }
    assistantMessage.trace = snapshotSteps()
    assistantMessage.meta = {
      elapsed: Math.round(performance.now() - startedAt),
      workflowElapsed: workflowElapsed.value,
    }
    if (!aborted) toast.error(assistantMessage.error)
  } finally {
    sending.value = false
    streamingText.value = ''
    controller = null
    touch(conv)
  }
}

/**
 * 发送一轮对话。
 * @param {string} text 用户输入
 * @returns {Promise<object|null>} 新增的 assistant 消息
 */
export async function sendMessage(text) {
  const query = String(text || '').trim()
  if (!query) return null
  if (sending.value) {
    toast.warn('上一条消息还在生成中，请先停止或稍候')
    return null
  }

  const conv = ensureConversation()

  if (conv.title === '新的对话' || !conv.title) {
    conv.title = truncate(query, 28)
  }

  const userMessage = makeUserMessage(query)
  conv.messages.push(userMessage)
  touch(conv)

  const assistantMessage = makeAssistantMessage()
  conv.messages.push(assistantMessage)

  // 历史变量：拼出最近几轮的问答，供工作流的 history 输入使用
  const historyText = buildHistory(conv, assistantMessage.id)

  await runTurn(conv, assistantMessage, query, historyText)
  return assistantMessage
}

/** 「用户：… / 问京言：…」形式的历史摘要，最多保留最近 6 条 */
function buildHistory(conv, excludeId) {
  const lines = []
  for (const m of conv.messages) {
    if (m.id === excludeId) continue
    if (m.role === 'user') {
      lines.push(`用户：${truncate(m.content, 80)}`)
    } else if (m.parsed?.advice) {
      lines.push(`问京言：${truncate(m.parsed.advice.split(/\r?\n/)[0], 80)}`)
    } else if (m.parsed?.answer) {
      lines.push(`问京言：${truncate(m.parsed.answer, 80)}`)
    }
  }
  return lines.slice(-6).join('\n')
}

/** 重新生成某条 assistant 消息（会重新发起上一轮提问） */
export async function regenerate(messageId) {
  const conv = activeConversation.value
  if (!conv || sending.value) return
  const index = conv.messages.findIndex((m) => m.id === messageId)
  if (index < 0) return

  let userIndex = index - 1
  while (userIndex >= 0 && conv.messages[userIndex].role !== 'user') userIndex--
  if (userIndex < 0) return

  const query = conv.messages[userIndex].content
  const [oldAssistant] = conv.messages.splice(index, 1)

  const fresh = makeAssistantMessage()
  fresh.createdAt = oldAssistant.createdAt
  conv.messages.splice(index, 0, fresh)

  await runTurn(conv, fresh, query)
}

export function stopGenerating() {
  if (controller) {
    controller.abort()
    controller = null
  }
}

/** 撤回最后一轮（用户 + 助手） */
export function dropLastTurn() {
  const conv = activeConversation.value
  if (!conv || !conv.messages.length) return
  while (conv.messages.length && conv.messages[conv.messages.length - 1].role === 'assistant') {
    conv.messages.pop()
  }
  if (conv.messages.length && conv.messages[conv.messages.length - 1].role === 'user') {
    conv.messages.pop()
  }
  touch(conv)
}

export function useChat() {
  return {
    conversations,
    sortedConversations,
    activeId,
    activeConversation,
    sending,
    streamingText,
    liveSteps,
    lastError,
    turnStartedAt,
    workflowElapsed,
    sendMessage,
    regenerate,
    stopGenerating,
    dropLastTurn,
    createConversation,
    removeConversation,
    renameConversation,
    clearAllConversations,
  }
}
