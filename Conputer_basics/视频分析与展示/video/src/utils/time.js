// Shared time utilities for FE/BE decoupling

export const pad2 = (n) => String(n).padStart(2, '0')

// Parse multiple formats to Date (supports GMT string, sec/ms timestamp, ISO)
export function toLocalDate(val) {
  if (val == null) return null
  if (typeof val === 'number' || (/^\d+$/.test(String(val)))) {
    let num = Number(val)
    if (num < 1e12) num *= 1000 // seconds -> ms
    const d = new Date(num)
    return Number.isNaN(d.getTime()) ? null : d
  }
  const d = new Date(val)
  return Number.isNaN(d.getTime()) ? null : d
}

// Format as UTC YYYY-MM-DD HH:mm:ss (to match DB display)
export function formatUTCDateTime(d) {
  const fmt = new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'UTC', hour12: false,
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit'
  })
  return fmt.format(d).replace(/\//g, '-')
}

// Format duration seconds to HH:mm:ss
export function formatHMS(sec) {
  sec = Math.max(0, Math.floor(sec || 0))
  const s = sec % 60; const m = Math.floor(sec / 60) % 60; const h = Math.floor(sec / 3600)
  return `${pad2(h)}:${pad2(m)}:${pad2(s)}`
}

