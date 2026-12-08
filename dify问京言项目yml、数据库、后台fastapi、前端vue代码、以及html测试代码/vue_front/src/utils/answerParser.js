/**
 * Dify 返回内容解析器
 * ------------------------------------------------------------------
 * 工作流最后的「模板转换 + 直接回复」节点拼出来的文本形如：
 *
 *   {
 *       "productList":{...商品接口原始响应...},
 *       "shoppingAdvice":你正在寻找手机，您是想买什么品牌的手机？
 *   苹果，小米，华为，VIVO、三星、OPPO,
 *        "answer":None
 *   }
 *
 * 注意：这**不是合法 JSON** ——
 *   1) 变量为空时 Dify 渲染成 Python 字面量 `None`；`shoppingAdvice` / `answer`
 *      在模板里没有加引号，正文里的逗号、冒号、引号都会破坏 JSON；
 *   2) 末尾存在多余逗号。
 *
 * 所以这里不能直接 JSON.parse。做法是：
 *   先定位三个字段名，按出现顺序把整段文本切成三段（值区间 = 本字段冒号之后 ~ 下一字段名之前），
 *   再逐段「清洗 + 尽量解析」。正文里出现 `}`、`,`、换行都不会导致错位。
 */

const FIELD_ORDER = ['productList', 'shoppingAdvice', 'answer']

/** 字段名为空时的占位符（Dify 用 Jinja 渲染 Python 对象，空值会变成 None） */
const NULLISH = new Set(['none', 'null', 'undefined', 'nan', 'nil', ''])

/** 定位 `"key":`，同时给出字段名起点与值的起点 */
function locateField(text, key) {
  const re = new RegExp('["\']?' + key + '["\']?\\s*:', 'i')
  const m = re.exec(text)
  if (!m) return null
  return { key, nameStart: m.index, valueStart: m.index + m[0].length }
}

function isNullish(value) {
  return NULLISH.has(String(value ?? '').trim().toLowerCase())
}

/** 去掉值两端的空白与模板多出来的逗号（不动花括号） */
function trimValue(segment) {
  let s = String(segment ?? '').trim()
  if (s.endsWith(',')) s = s.slice(0, -1).trim()
  return s
}

/**
 * 扫描文本里的第一个完整 JSON 值（对象 / 数组 / 字符串字面量 / 裸标量）。
 * 用括号配平 + 转义处理，避免正文中的括号干扰。
 */
function scanJsonValue(text) {
  let i = 0
  while (i < text.length && /\s/.test(text[i])) i++
  if (i >= text.length) return null

  const first = text[i]

  // 字符串字面量
  if (first === '"' || first === "'") {
    const quote = first
    let j = i + 1
    let inner = ''
    while (j < text.length) {
      const ch = text[j]
      if (ch === '\\') {
        inner += ch + (text[j + 1] ?? '')
        j += 2
        continue
      }
      if (ch === quote) break
      inner += ch
      j++
    }
    return { raw: text.slice(i, j + 1), literal: inner }
  }

  // 对象 / 数组：括号配平
  if (first === '{' || first === '[') {
    const open = first
    const close = first === '{' ? '}' : ']'
    let depth = 0
    let j = i
    let inStr = false
    let quote = ''
    while (j < text.length) {
      const ch = text[j]
      if (inStr) {
        if (ch === '\\') { j += 2; continue }
        if (ch === quote) inStr = false
      } else if (ch === '"' || ch === "'") {
        inStr = true
        quote = ch
      } else if (ch === open) {
        depth++
      } else if (ch === close) {
        depth--
        if (depth === 0) { j++; break }
      }
      j++
    }
    return { raw: text.slice(i, j), literal: text.slice(i, j) }
  }

  // 裸标量：None / true / 123 …
  let j = i
  while (j < text.length && !',\n\r}'.includes(text[j])) j++
  return { raw: text.slice(i, j), literal: text.slice(i, j).trim() }
}

/** 宽松 JSON 解析：先标准，再尝试单引号 / 尾逗号等常见问题的修复 */
export function tryParseJson(value) {
  if (value == null) return null
  if (typeof value === 'object') return value

  const s = String(value).trim()
  if (!s) return null

  try {
    return JSON.parse(s)
  } catch (e) { /* 继续修复 */ }

  const repaired = s
    .replace(/\bNone\b/g, 'null')
    .replace(/\bNaN\b/g, 'null')
    .replace(/'/g, '"')
    .replace(/,\s*([}\]])/g, '$1')

  try {
    return JSON.parse(repaired)
  } catch (e) {
    return null
  }
}

/** 从「商品接口原始响应」里抽出商品数组（兼容若干层包裹） */
function normalizeProducts(source) {
  let payload = source
  if (typeof payload === 'string') payload = tryParseJson(payload)

  if (!payload) return { products: [], total: 0, code: null, msg: '' }

  if (Array.isArray(payload)) {
    return { products: payload.filter((it) => it && typeof it === 'object'), total: payload.length, code: null, msg: '' }
  }

  if (typeof payload !== 'object') return { products: [], total: 0, code: null, msg: '' }

  let list = payload.data ?? payload.list ?? payload.products ?? payload.items
  if (list && !Array.isArray(list) && typeof list === 'object') {
    list = list.list ?? list.data ?? list.products ?? list.items
  }
  const products = Array.isArray(list) ? list.filter((it) => it && typeof it === 'object') : []

  const rawTotal = payload.total ?? payload.count ?? products.length
  const total = Number(rawTotal)
  if (list && !Array.isArray(list)) list = []

  return {
    products,
    total: Number.isFinite(total) ? total : products.length,
    code: payload.code ?? null,
    msg: payload.msg ?? '',
  }
}

/**
 * 从导购话术里提取「可点击的候选选项」。
 * 例：`你正在寻找手机，您想买什么品牌的手机？\n苹果，小米，华为，VIVO、三星、OPPO`
 *     → ['苹果', '小米', '华为', 'VIVO', '三星', 'OPPO']
 * 仅当「最后一行以顿号/逗号切出多个短词」时才认定为选项，避免把普通句子拆碎。
 */
export function extractQuickReplies(text) {
  if (!text) return []

  const lines = String(text).split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
  if (lines.length < 2) return []

  const last = lines[lines.length - 1]
  if (/[？?。！!]$/.test(last)) return []

  const parts = last
    .split(/[，,、；;|/]+/)
    .map((s) => s.trim().replace(/[.。]$/, ''))
    .filter(Boolean)

  if (parts.length < 2 || parts.length > 12) return []
  if (parts.some((p) => p.length > 26 || /[？?]$/.test(p))) return []

  return parts
}

/** 把导购话术拆成「提问句」与「候选选项」 */
export function splitAdvice(advice) {
  const text = String(advice || '').trim()
  if (!text) return { question: '', options: [] }

  const options = extractQuickReplies(text)
  if (!options.length) return { question: text, options: [] }

  const lines = text.split(/\r?\n/).map((s) => s.trim()).filter(Boolean)
  return { question: lines.slice(0, -1).join('\n'), options }
}

function emptyResult(text) {
  return {
    productList: null,
    products: [],
    total: 0,
    shopCode: null,
    shopMsg: '',
    advice: '',
    answer: '',
    quickReplies: [],
    hasProducts: false,
    kind: 'unknown',
    parseMode: 'plain',
    raw: text,
  }
}

/**
 * 解析 Dify 的最终 answer 文本。
 * @param {string} raw
 * @returns {{
 *   productList: object|null, products: object[], total: number,
 *   shopCode: number|null, shopMsg: string,
 *   advice: string, answer: string, quickReplies: string[],
 *   hasProducts: boolean, kind: 'guide'|'knowledge'|'unknown',
 *   parseMode: 'json'|'fields'|'plain', raw: string
 * }}
 */
export function parseDifyAnswer(raw) {
  const text = String(raw ?? '')
  if (!text.trim()) return emptyResult(text)

  // ① 先试标准 JSON（模板日后补上引号即可直接命中）
  const direct = tryParseJson(text)
  if (direct && typeof direct === 'object' && !Array.isArray(direct)) {
    const result = emptyResult(text)
    result.parseMode = 'json'
    const pl = direct.productList ?? direct.product_list ?? null
    result.productList = typeof pl === 'string' ? tryParseJson(pl) : pl
    result.advice = isNullish(direct.shoppingAdvice ?? direct.advice) ? '' : String(direct.shoppingAdvice ?? direct.advice).trim()
    result.answer = isNullish(direct.answer ?? direct.text) ? '' : String(direct.answer ?? direct.text).trim()
    return finalize(result)
  }

  // ② 按字段名切段
  const located = FIELD_ORDER
    .map((key) => locateField(text, key))
    .filter(Boolean)
    .sort((a, b) => a.nameStart - b.nameStart)

  if (!located.length) {
    const result = emptyResult(text)
    result.answer = text.trim()
    result.kind = 'knowledge'
    return result
  }

  const result = emptyResult(text)
  result.parseMode = 'fields'

  located.forEach((field, index) => {
    const end = index + 1 < located.length ? located[index + 1].nameStart : text.length
    const rawSegment = text.slice(field.valueStart, end)

    if (field.key === 'productList') {
      const cleaned = trimValue(rawSegment)
      if (isNullish(cleaned)) return
      const scanned = scanJsonValue(cleaned)
      let parsed = tryParseJson(scanned ? scanned.raw : cleaned)
      // 极端情况：productList 恰好是整个文本的最后一段，尾部会带模板的 `}`
      if (!parsed && cleaned.endsWith('}')) parsed = tryParseJson(cleaned.slice(0, -1).trim())
      result.productList = parsed
      return
    }

    let cleaned = rawSegment.trim()
    // 只有位于文档末尾的字段才会带上模板最外侧的 `}`
    if (index === located.length - 1 && cleaned.endsWith('}')) {
      cleaned = cleaned.slice(0, -1).trim()
    }
    cleaned = trimValue(cleaned)
    // 模板里的字段名与内部字段名不一定一致
    const target = field.key === 'shoppingAdvice' ? 'advice' : field.key
    result[target] = isNullish(cleaned) ? '' : cleaned
  })

  return finalize(result)
}

function finalize(result) {
  const { products, total, code, msg } = normalizeProducts(result.productList)
  result.products = products
  result.total = total
  result.shopCode = code
  result.shopMsg = msg
  result.hasProducts = products.length > 0
  result.quickReplies = extractQuickReplies(result.advice)

  if (result.hasProducts || result.advice) result.kind = 'guide'
  else if (result.answer) result.kind = 'knowledge'
  else result.kind = 'unknown'

  return result
}
