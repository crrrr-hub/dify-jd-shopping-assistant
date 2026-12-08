import { ref } from 'vue'
import { uid } from '@/utils/format'

export const toasts = ref([])

export function pushToast(message, type = 'info', duration = 2600) {
  const id = uid('toast')
  toasts.value.push({ id, message: String(message ?? ''), type })
  if (duration > 0) {
    setTimeout(() => dismissToast(id), duration)
  }
  return id
}

export function dismissToast(id) {
  const index = toasts.value.findIndex((t) => t.id === id)
  if (index >= 0) toasts.value.splice(index, 1)
}

export const toast = {
  info: (msg, duration) => pushToast(msg, 'info', duration),
  success: (msg, duration) => pushToast(msg, 'success', duration),
  warn: (msg, duration) => pushToast(msg, 'warn', duration),
  error: (msg, duration) => pushToast(msg, 'error', duration ?? 4200),
}

export function useToast() {
  return { toasts, pushToast, dismissToast, toast }
}
