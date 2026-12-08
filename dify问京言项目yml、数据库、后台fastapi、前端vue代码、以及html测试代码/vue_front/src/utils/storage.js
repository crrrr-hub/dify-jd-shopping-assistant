/** localStorage 安全读写（隐私模式 / 配额异常时静默降级） */

export function readJSON(key, fallback = null) {
  try {
    const raw = localStorage.getItem(key)
    if (raw == null) return fallback
    return JSON.parse(raw)
  } catch (e) {
    return fallback
  }
}

export function writeJSON(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
    return true
  } catch (e) {
    return false
  }
}

export function removeKey(key) {
  try {
    localStorage.removeItem(key)
  } catch (e) { /* ignore */ }
}
