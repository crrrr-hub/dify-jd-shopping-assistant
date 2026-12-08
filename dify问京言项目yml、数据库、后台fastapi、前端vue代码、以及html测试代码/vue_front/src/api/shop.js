/**
 * 商品服务客户端（fastapi_shop）
 * 统一响应：{ code, msg, data, total }
 *   code=0 成功（无结果也是 0）/ 400 参数错误 / 404 未找到 / 500 服务异常
 *   1001 data 非合法 JSON / 1002 数据库连接失败
 */

const joinUrl = (base, path) => String(base || '').replace(/\/+$/, '') + path

async function request(url, init) {
  let res
  try {
    res = await fetch(url, init)
  } catch (err) {
    throw new Error(`无法连接商品服务（${url}）：${err && err.message ? err.message : err}`)
  }

  const text = await res.text()
  let body
  try {
    body = JSON.parse(text)
  } catch (e) {
    throw new Error(`商品服务返回了非 JSON 内容（HTTP ${res.status}）：${text.slice(0, 200)}`)
  }

  if (body && typeof body.code === 'number' && body.code !== 0 && body.code !== 404) {
    const hint = {
      400: '参数错误：data 缺失或分页参数非法',
      500: '服务异常，请查看后端日志',
      1001: 'data 不是合法 JSON',
      1002: '数据库连接失败，请确认 MySQL 已启动',
    }[body.code]
    throw new Error(`[${body.code}] ${body.msg || '请求失败'}${hint ? ' · ' + hint : ''}`)
  }

  return { httpStatus: res.status, ...body }
}

/** GET /api/health */
export function shopHealth(baseUrl, signal) {
  return request(joinUrl(baseUrl, '/api/health'), { method: 'GET', signal })
}

/** GET /api/product/{id} */
export function shopProduct(baseUrl, id, signal) {
  return request(joinUrl(baseUrl, '/api/product/' + encodeURIComponent(id)), { method: 'GET', signal })
}

/**
 * POST /api/aiList —— 商品检索
 * @param {string} baseUrl
 * @param {{productName?: string, attrs?: object, query?: string, history?: string, page?: number, pageSize?: number}} payload
 */
export function shopQuery(baseUrl, payload = {}, signal) {
  const { productName = '', attrs = {}, query = '', history = '', page, pageSize } = payload
  const dataStr = JSON.stringify({ productName, attrs })

  const body = new URLSearchParams()
  body.set('data', dataStr)
  if (query) body.set('query', query)
  if (history) body.set('history', history)
  if (page) body.set('page', String(page))
  if (pageSize) body.set('pageSize', String(pageSize))

  return request(joinUrl(baseUrl, '/api/aiList'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8' },
    body: body.toString(),
    signal,
  })
}
