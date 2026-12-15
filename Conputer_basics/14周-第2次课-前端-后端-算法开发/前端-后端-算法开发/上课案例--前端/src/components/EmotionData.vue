<template>
  <div class="emotion-container">
    <!-- 标题 -->
    <div class="card-header">
      <div class="header-title">
        <span class="icon">😊</span>
        <span class="title">情绪分析</span>
      </div>
      <div class="header-actions">
        <span class="badge" :class="{ paused: isPaused }">{{ isPaused ? '暂停' : '播放' }}</span>
      </div>
    </div>

    <!-- 折线图区域 -->
    <div class="emotion-chart card">
      <canvas ref="chartCanvas" class="chart-canvas"></canvas>
    </div>

    <!-- 主要情绪卡片 -->
    <div class="primary-emotion card">
      <span class="label">主要情绪</span>
      <div class="emotion-badge">
        <span class="badge-icon">{{ primaryEmotion.icon }}</span>
        <span class="badge-text">{{ primaryEmotion.name }}</span>
        <span class="badge-value">{{ primaryEmotion.value }}%</span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import { exampleInfo } from '../services/exampleInfo'

export default {
  name: 'EmotionData',
  setup() {
    const chartCanvas = ref(null)

    // 仅用于 UI 徽章显示
    const emotions = ref([
      { name: '开心', icon: '😊', value: 0, active: true, history: [] }
    ])

    let chartCtx = null
    let animationId = null
    let fetchTimer = null
    let frameCount = 0
    let dpr = 1
    let ro = null

    const hoverIndex = ref(null)
    const isPaused = ref(false)

    const primaryEmotion = ref({ name: '开心', icon: '😊', value: 0 })
    // 后端请求已通过 services/exampleInfo 进行解耦
    const maxPoints = 30 // 可视窗口点数
    const carouselStepFrames = 60 // 每多少帧移动一步（约1秒）

    // 全量数据（用于轮播）
    const fullSeries = ref([]) // 百分数 0-100
    const fullTimes = ref([])  // JS Date 对象

    // 工具：时间与数据转换
    const pad2 = (n) => String(n).padStart(2, '0')
    const toLocalDate = (val) => {
      if (val == null) return null
      if (typeof val === 'number' || (/^\d+$/.test(String(val)))) {
        let num = Number(val)
        if (num < 1e12) num *= 1000
        const d = new Date(num)
        return isNaN(d.getTime()) ? null : d
      }
      const d = new Date(val)
      return isNaN(d.getTime()) ? null : d
    }
    const confidenceToPct = (v) => {
      if (v == null) return 0
      let num = Number(v)
      if (!isFinite(num)) return 0
      if (num <= 1.01) num = num * 100
      return Math.max(0, Math.min(100, Math.round(num)))
    }
    const fmtTime = (d) => {
      // 与数据表一致按 UTC 展示
      try {
        return new Intl.DateTimeFormat('zh-CN', {
          timeZone: 'UTC', hour12: false,
          month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'
        }).format(d).replace(/\//g, '-')
      } catch { return `${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}` }
    }

    // 拉取接口，填充 fullSeries/fullTimes
    const fetchFullQuery = async () => {
      try {
        const json = await exampleInfo.fullQuery().catch(() => ({}))
        const list = Array.isArray(json?.data) ? json.data : []
        if (!list.length) return

        // 统一字段：时间、置信度、情绪
        const norm = list.map((it) => ({
          time: it['执行时间'] ?? it.execute_time ?? it.created_at ?? it.create_time ?? it.timestamp,
          conf: it['置信度'] ?? it.confidence,
          emo: it['情绪状态'] ?? it.emotion_state ?? it.emotion
        }))

        // 按时间升序
        const sorted = norm.slice().sort((a, b) => {
          const da = toLocalDate(a.time)?.getTime() ?? 0
          const db = toLocalDate(b.time)?.getTime() ?? 0
          return da - db
        })

        fullSeries.value = sorted.map(item => confidenceToPct(item.conf))
        fullTimes.value = sorted.map(item => toLocalDate(item.time) || new Date())

        // 更新主要情绪徽章
        const last = sorted[sorted.length - 1]
        const value = confidenceToPct(last.conf)
        primaryEmotion.value = {
          name: last.emo || '情绪',
          icon: '😊',
          value
        }
        emotions.value[0].value = value
      } catch (e) {
        // 静默
      }
    }

    const resizeCanvas = () => {
      const canvas = chartCanvas.value
      if (!canvas) return
      dpr = window.devicePixelRatio || 1
      const w = canvas.clientWidth
      const h = canvas.clientHeight
      canvas.width = Math.max(1, Math.floor(w * dpr))
      canvas.height = Math.max(1, Math.floor(h * dpr))
      chartCtx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }

    const drawChart = () => {
      if (!chartCtx) return

      const canvas = chartCanvas.value
      const width = canvas.clientWidth
      const height = canvas.clientHeight
      const padding = 48 // 预留轴标题与刻度
      const chartWidth = width - padding * 2
      const chartHeight = height - padding * 2
      const startX = padding
      const startY = height - padding

      // 清空画布
      chartCtx.clearRect(0, 0, width, height)
      chartCtx.fillStyle = 'rgba(10, 14, 39, 0.25)'
      chartCtx.fillRect(0, 0, width, height)

      // 渐变光晕背景
      const bgGrad = chartCtx.createLinearGradient(0, 0, 0, height)
      bgGrad.addColorStop(0, 'rgba(0, 212, 255, 0.08)')
      bgGrad.addColorStop(1, 'rgba(0, 0, 0, 0)')
      chartCtx.fillStyle = bgGrad
      chartCtx.fillRect(0, 0, width, height)

      // 网格与 Y 轴刻度（虚线）
      chartCtx.save()
      chartCtx.setLineDash([4, 4])
      chartCtx.strokeStyle = 'rgba(0, 212, 255, 0.15)'
      chartCtx.lineWidth = 1
      for (let i = 0; i <= 5; i++) {
        const y = startY - (chartHeight / 5) * i
        chartCtx.beginPath()
        chartCtx.moveTo(startX, y)
        chartCtx.lineTo(startX + chartWidth, y)
        chartCtx.stroke()
        chartCtx.fillStyle = 'rgba(220, 240, 255, 0.75)'
        chartCtx.font = '11px Arial'
        chartCtx.textAlign = 'right'
        chartCtx.textBaseline = 'middle'
        chartCtx.fillText((i * 20) + '%', startX - 12, y)
      }
      chartCtx.restore()

      // 坐标轴
      chartCtx.strokeStyle = 'rgba(0, 212, 255, 0.45)'
        chartCtx.lineWidth = 2
      chartCtx.beginPath(); chartCtx.moveTo(startX, startY); chartCtx.lineTo(startX, startY - chartHeight); chartCtx.stroke()
      chartCtx.beginPath(); chartCtx.moveTo(startX, startY); chartCtx.lineTo(startX + chartWidth, startY); chartCtx.stroke()

      // 轴标题
      chartCtx.save()
      chartCtx.fillStyle = 'rgba(200, 230, 255, 0.85)'
      chartCtx.font = '12px Arial'
        chartCtx.textAlign = 'center'
        chartCtx.textBaseline = 'middle'
      chartCtx.translate(startX - 36, startY - chartHeight / 2)
      chartCtx.rotate(-Math.PI / 2)
      chartCtx.fillText('置信度(%)', 0, 0)
      chartCtx.restore()
      chartCtx.fillStyle = 'rgba(200, 230, 255, 0.85)'
      chartCtx.font = '12px Arial'
      chartCtx.textAlign = 'center'
      chartCtx.textBaseline = 'top'
      chartCtx.fillText('时间', startX + chartWidth / 2, startY + 24)

      // 取显示窗口（轮播）
      const total = fullSeries.value.length
      let windowStart = 0
      let values = []
      let times = []
      if (total > 0) {
        const canScroll = total > maxPoints
        if (canScroll && !isPaused.value) {
          const steps = total - maxPoints
          const step = Math.floor(frameCount / carouselStepFrames) % (steps + 1)
          windowStart = step
        } else if (canScroll && isPaused.value) {
          // 保持当前窗口位置
          const steps = total - maxPoints
          const step = Math.floor(frameCount / carouselStepFrames) % (steps + 1)
          windowStart = step
        }
        const end = Math.min(total, windowStart + maxPoints)
        values = fullSeries.value.slice(windowStart, end)
        times = fullTimes.value.slice(windowStart, end)
        // 补齐至少两点
        if (values.length === 1) { values = [values[0], values[0]]; times = [times[0], times[0]] }
      } else {
        values = [0, 0]
        times = [new Date(), new Date()]
      }

      const dataLen = Math.max(2, values.length)
      const pointSpacing = chartWidth / (dataLen - 1)

      // 平滑折线（轻微曲线）
      const color = 'rgba(0, 212, 255, 0.95)'
      chartCtx.strokeStyle = color
      chartCtx.lineWidth = 2
      chartCtx.shadowColor = 'rgba(0, 212, 255, 0.45)'
      chartCtx.shadowBlur = 8
      chartCtx.beginPath()
      for (let i = 0; i < dataLen; i++) {
        const v = values[i]
        const x = startX + i * pointSpacing
        const y = startY - (v / 100) * chartHeight
        if (i === 0) chartCtx.moveTo(x, y)
        else {
          const prevX = startX + (i - 1) * pointSpacing
          const prevY = startY - (values[i - 1] / 100) * chartHeight
          const cx = (prevX + x) / 2
          chartCtx.bezierCurveTo(cx, prevY, cx, y, x, y)
        }
      }
      chartCtx.stroke()

      // 面积渐变
      const areaGrad = chartCtx.createLinearGradient(0, startY - chartHeight, 0, startY)
      areaGrad.addColorStop(0, 'rgba(0, 212, 255, 0.18)')
      areaGrad.addColorStop(1, 'rgba(0, 212, 255, 0.00)')
      chartCtx.lineTo(startX + chartWidth, startY)
      chartCtx.lineTo(startX, startY)
      chartCtx.closePath()
      chartCtx.fillStyle = areaGrad
      chartCtx.fill()
      chartCtx.shadowBlur = 0

      // 数据点 + 高亮/十字线/提示
      let nearestIdx = null
      if (hoverIndex.value != null) nearestIdx = Math.max(0, Math.min(dataLen - 1, hoverIndex.value))

      for (let i = 0; i < dataLen; i++) {
        const x = startX + i * pointSpacing
        const y = startY - (values[i] / 100) * chartHeight
        chartCtx.fillStyle = i === nearestIdx ? 'rgba(255,255,255,0.95)' : color
        chartCtx.beginPath(); chartCtx.arc(x, y, i === nearestIdx ? 4 : 3, 0, Math.PI * 2); chartCtx.fill()
        if (i === nearestIdx) {
          // 光环
          chartCtx.fillStyle = 'rgba(0, 212, 255, 0.25)'
          chartCtx.beginPath(); chartCtx.arc(x, y, 8, 0, Math.PI * 2); chartCtx.fill()
        }
      }

      if (nearestIdx != null) {
        const x = startX + nearestIdx * pointSpacing
        const y = startY - (values[nearestIdx] / 100) * chartHeight
        // 十字线
        chartCtx.strokeStyle = 'rgba(255,255,255,0.25)'
        chartCtx.lineWidth = 1
        chartCtx.setLineDash([3, 4])
        chartCtx.beginPath(); chartCtx.moveTo(x, startY - chartHeight); chartCtx.lineTo(x, startY); chartCtx.stroke()
        chartCtx.setLineDash([])
        // 提示框
        const tip = `${fmtTime(times[nearestIdx])}  |  ${values[nearestIdx]}%`
        chartCtx.font = '12px Arial'
        const tw = chartCtx.measureText(tip).width + 14
        const th = 22
        const tx = Math.min(width - tw - 8, Math.max(8, x + 10))
        const ty = Math.max(8, y - 30)
        chartCtx.fillStyle = 'rgba(0, 0, 0, 0.7)'
        chartCtx.strokeStyle = 'rgba(0, 212, 255, 0.6)'
        chartCtx.lineWidth = 1
        roundRect(chartCtx, tx, ty, tw, th, 6, true, true)
        chartCtx.fillStyle = 'rgba(220, 240, 255, 0.95)'
        chartCtx.textAlign = 'left'
      chartCtx.textBaseline = 'middle'
        chartCtx.fillText(tip, tx + 7, ty + th / 2)
      }

      // X 轴时间标签（最多 6 个等距标签）
      const tickCount = Math.min(6, dataLen)
      chartCtx.fillStyle = 'rgba(200, 230, 255, 0.8)'
      chartCtx.font = '10px Arial'
      chartCtx.textAlign = 'center'
      chartCtx.textBaseline = 'top'
      for (let i = 0; i < tickCount; i++) {
        const tIndex = Math.round(i * (dataLen - 1) / (tickCount - 1 || 1))
        const label = fmtTime(times[tIndex] || new Date())
        const x = startX + tIndex * pointSpacing
        chartCtx.fillText(label, x, startY + 6)
      }

      if (!isPaused.value) frameCount++
      animationId = requestAnimationFrame(drawChart)
    }

    // 绘制圆角矩形
    const roundRect = (ctx, x, y, w, h, r, fill = true, stroke = false) => {
      r = Math.min(r, w / 2, h / 2)
      ctx.beginPath()
      ctx.moveTo(x + r, y)
      ctx.arcTo(x + w, y, x + w, y + h, r)
      ctx.arcTo(x + w, y + h, x, y + h, r)
      ctx.arcTo(x, y + h, x, y, r)
      ctx.arcTo(x, y, x + w, y, r)
      ctx.closePath()
      if (fill) ctx.fill()
      if (stroke) ctx.stroke()
    }

    const onMouseMove = (e) => {
      const canvas = chartCanvas.value
      if (!canvas) return
      const rect = canvas.getBoundingClientRect()
      const x = e.clientX - rect.left
      const width = canvas.clientWidth
      const height = canvas.clientHeight
      const padding = 48
      const chartWidth = width - padding * 2
      const startX = padding

      // 使用当前窗口数据长度来计算索引
      const total = fullSeries.value.length
      if (!total) { hoverIndex.value = null; return }
      const canScroll = total > maxPoints
      const steps = Math.max(0, total - maxPoints)
      const step = Math.floor(frameCount / carouselStepFrames) % (steps + 1)
      const dataLen = Math.min(maxPoints, total - step)
      const pointSpacing = chartWidth / Math.max(1, (dataLen - 1))
      const idx = Math.round((x - startX) / pointSpacing)
      hoverIndex.value = isFinite(idx) ? Math.max(0, Math.min(dataLen - 1, idx)) : null
    }

    const onMouseLeave = () => { hoverIndex.value = null }
    const onClick = () => { isPaused.value = !isPaused.value }

    onMounted(() => {
      const canvas = chartCanvas.value
      chartCtx = canvas.getContext('2d')
      resizeCanvas()
      drawChart()

      ro = new ResizeObserver(() => { resizeCanvas() })
      ro.observe(canvas)

      canvas.addEventListener('mousemove', onMouseMove)
      canvas.addEventListener('mouseleave', onMouseLeave)
      canvas.addEventListener('click', onClick)

      // 初次与轮询
      fetchFullQuery()
      fetchTimer = setInterval(fetchFullQuery, 8000)
    })

    onUnmounted(() => {
      if (animationId) cancelAnimationFrame(animationId)
      if (fetchTimer) clearInterval(fetchTimer)
      const canvas = chartCanvas.value
      if (ro && canvas) ro.disconnect()
      if (canvas) {
        canvas.removeEventListener('mousemove', onMouseMove)
        canvas.removeEventListener('mouseleave', onMouseLeave)
        canvas.removeEventListener('click', onClick)
      }
    })

    return { chartCanvas, emotions, primaryEmotion, isPaused }
  }
}
</script>

<style scoped>
.emotion-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 20px;
  gap: 16px;
}

@media (max-width: 1024px) {
  .emotion-container {
    padding: 15px;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .emotion-container {
    padding: 10px;
    gap: 10px;
  }
}

/* 头部 */
.card-header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 12px; border-bottom: 1px solid var(--border-color); flex-wrap: wrap; gap: 8px; }

@media (max-width: 768px) {
  .card-header {
    padding-bottom: 8px;
    gap: 6px;
  }
}

.header-title { display: flex; align-items: center; gap: 10px; font-size: 16px; font-weight: bold; }

@media (max-width: 768px) {
  .header-title {
    font-size: 14px;
    gap: 6px;
  }
}

.icon { font-size: 20px; }

@media (max-width: 768px) {
  .icon {
    font-size: 16px;
  }
}

.title { background: linear-gradient(135deg, var(--primary-color), var(--secondary-color)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
.header-actions { display: flex; align-items: center; gap: 8px; }
.badge { padding: 4px 8px; font-size: 10px; border-radius: 999px; border: 1px solid rgba(0,212,255,.4); color: var(--primary-color); background: rgba(0,212,255,.08); text-transform: uppercase; letter-spacing: .5px; }

@media (max-width: 768px) {
  .badge {
    padding: 3px 6px;
    font-size: 9px;
  }
}

.badge.paused { border-color: rgba(255,180,0,.5); color: #ffcc66; background: rgba(255,180,0,.12); }

/* 通用卡片 */
.card { background: rgba(0, 0, 0, 0.35); border: 1px solid rgba(0, 212, 255, 0.35); border-radius: 10px; box-shadow: 0 10px 30px rgba(0,0,0,.35), inset 0 0 20px rgba(0, 212, 255, 0.06); }
.card:hover { box-shadow: 0 14px 36px rgba(0,0,0,.45), inset 0 0 24px rgba(0, 212, 255, 0.08); }

/* 折线图卡片 */
.emotion-chart { height: 280px; overflow: hidden; position: relative; }

@media (max-width: 1024px) {
  .emotion-chart {
    height: 240px;
  }
}

@media (max-width: 768px) {
  .emotion-chart {
    height: 200px;
  }
}

@media (max-width: 480px) {
  .emotion-chart {
    height: 160px;
  }
}

.chart-canvas { width: 100%; height: 100%; display: block; cursor: crosshair; }

/* 主要情绪卡片 */
.primary-emotion { padding: 14px 16px; min-height: 70px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }

@media (max-width: 768px) {
  .primary-emotion {
    padding: 10px 12px;
    min-height: auto;
    gap: 8px;
  }
}

.label { font-size: 12px; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px; }

@media (max-width: 768px) {
  .label {
    font-size: 10px;
  }
}

.emotion-badge { display: flex; align-items: center; gap: 8px; padding: 6px 12px; background: linear-gradient(135deg, var(--primary-color), var(--secondary-color)); border-radius: 20px; color: #000; font-weight: bold; font-size: 12px; white-space: nowrap; }

@media (max-width: 768px) {
  .emotion-badge {
    padding: 4px 8px;
    font-size: 11px;
    gap: 6px;
  }
}

.badge-icon { font-size: 16px; }

@media (max-width: 768px) {
  .badge-icon {
    font-size: 14px;
  }
}

.badge-text { text-transform: uppercase; letter-spacing: 0.5px; }
.badge-value { margin-left: 4px; }
</style>
