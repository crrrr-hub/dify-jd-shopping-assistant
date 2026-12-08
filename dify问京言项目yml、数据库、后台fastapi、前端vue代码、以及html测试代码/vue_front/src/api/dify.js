/**
 * Dify Chat API 客户端
 * 文档：POST {base}/v1/chat-messages
 * 支持 streaming（SSE，可实时拿到工作流节点进度）与 blocking 两种模式。
 */

export class DifyError extends Error {
  constructor(message, { status = 0, code = '', payload = null } = {}) {
    super(message)
    this.name = 'DifyError'
    this.status = status
    this.code = code
    this.payload = payload
  }
}

const joinUrl = (base, path) => String(base || '').replace(/\/+$/, '') + path

/** 把 Dify 的错误响应变成一句人话 */
function describeError(status, payload) {
  const map = {
    400: '请求参数有误（请检查 API Key 是否为「应用」类型、inputs 是否与工作流变量匹配）',
    401: 'API Key 无效或已被删除，请在「设置」中更新',
    403: '没有权限访问该应用（请确认应用已发布、Key 与应用匹配）',
    404: '未找到该应用，请检查服务地址与 API Key',
    429: '调用过于频繁（触发限流），请稍后再试',
    500: 'Dify 服务内部错误，请查看 Dify 容器日志',
    503: 'Dify 服务暂不可用，正在重启或负载过高',
  }
  const detail = payload && (payload.message || payload.msg || payload.code)
  const base = map[status] || `请求失败（HTTP ${status}）`
  return detail ? `${base}：${typeof detail === 'string' ? detail : JSON.stringify(detail)}` : base
}

async function readErrorPayload(res) {
  try {
    const text = await res.text()
    try {
      return JSON.parse(text)
    } catch (e) {
      return { message: text.slice(0, 300) }
    }
  } catch (e) {
    return null
  }
}

function buildBody({ query, conversationId, user, inputs, responseMode, files }) {
  return {
    inputs: inputs && typeof inputs === 'object' ? inputs : {},
    query,
    response_mode: responseMode,
    conversation_id: conversationId || '',
    user: user || 'anonymous',
    files: Array.isArray(files) ? files : [],
  }
}

/**
 * 流式对话。
 * @param {object} options
 * @param {string} options.baseUrl     形如 http://localhost（不含 /v1）
 * @param {string} options.apiKey      应用 API Key
 * @param {string} options.query       用户输入
 * @param {string} [options.conversationId]
 * @param {string} [options.user]
 * @param {object} [options.inputs]    工作流变量（本应用只有 history，可留空）
 * @param {AbortSignal} [options.signal]
 * @param {(event: object) => void} [options.onEvent] 每个 SSE 事件回调
 * @returns {Promise<{answer: string, conversationId: string, messageId: string, events: object[], usage: object|null}>}
 */
export async function streamChat(options) {
  const { baseUrl, apiKey, signal, onEvent } = options
  const url = joinUrl(baseUrl, '/v1/chat-messages')

  let res
  try {
    res = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(buildBody({ ...options, responseMode: 'streaming' })),
      signal,
    })
  } catch (err) {
    if (err && err.name === 'AbortError') throw err
    throw new DifyError(
      `无法连接 Dify（${url}）：${err && err.message ? err.message : err}。请确认服务已启动、地址与跨域设置正确。`
    )
  }

  if (!res.ok) {
    const payload = await readErrorPayload(res)
    throw new DifyError(describeError(res.status, payload), {
      status: res.status,
      code: payload?.code || '',
      payload,
    })
  }
  if (!res.body) throw new DifyError('浏览器不支持流式响应（ReadableStream 不可用）')

  const reader = res.body.getReader()
  const decoder = new TextDecoder('utf-8')

  let buffer = ''
  let answer = ''
  let conversationId = options.conversationId || ''
  let messageId = ''
  let usage = null
  const events = []

  const handleChunk = (chunk) => {
    const lines = chunk.split('\n')
    const dataLines = []
    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed || trimmed.startsWith(':')) continue
      if (trimmed.startsWith('data:')) dataLines.push(trimmed.slice(5).trim())
    }
    if (!dataLines.length) return
    const payloadText = dataLines.join('\n')
    if (payloadText === '[DONE]') return

    let event
    try {
      event = JSON.parse(payloadText)
    } catch (e) {
      return
    }

    events.push(event)
    if (event.conversation_id) conversationId = event.conversation_id
    if (event.message_id) messageId = event.message_id

    if (event.event === 'message') {
      // 模板转换节点的输出是一次性整段返回；这里仍按增量拼接以兼容后续变动
      const piece = event.answer ?? ''
      answer += piece
    } else if (event.event === 'message_replace') {
      answer = event.answer ?? ''
    } else if (event.event === 'message_end') {
      usage = event.metadata?.usage ?? null
    } else if (event.event === 'error') {
      throw new DifyError(event.message || 'Dify 返回了错误事件', {
        status: event.status || 0,
        code: event.code || '',
        payload: event,
      })
    }

    if (typeof onEvent === 'function') onEvent(event)
  }

  try {
    for (;;) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
      let sep = buffer.indexOf('\n\n')
      while (sep >= 0) {
        const chunk = buffer.slice(0, sep)
        buffer = buffer.slice(sep + 2)
        handleChunk(chunk)
        sep = buffer.indexOf('\n\n')
      }
    }
    if (buffer.trim()) handleChunk(buffer)
  } finally {
    try { reader.releaseLock() } catch (e) { /* ignore */ }
  }

  return { answer, conversationId, messageId, events, usage }
}

/**
 * 非流式对话（把 response_mode 切成 blocking），用于「设置」里的连通性自检。
 */
export async function blockingChat(options) {
  const url = joinUrl(options.baseUrl, '/v1/chat-messages')
  let res
  try {
    res = await fetch(url, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${options.apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(buildBody({ ...options, responseMode: 'blocking' })),
      signal: options.signal,
    })
  } catch (err) {
    if (err && err.name === 'AbortError') throw err
    throw new DifyError(`无法连接 Dify（${url}）：${err && err.message ? err.message : err}`)
  }

  if (!res.ok) {
    const payload = await readErrorPayload(res)
    throw new DifyError(describeError(res.status, payload), {
      status: res.status,
      code: payload?.code || '',
      payload,
    })
  }

  const data = await res.json()
  return {
    answer: data.answer ?? '',
    conversationId: data.conversation_id ?? '',
    messageId: data.message_id ?? '',
    usage: data.metadata?.usage ?? null,
    raw: data,
  }
}
