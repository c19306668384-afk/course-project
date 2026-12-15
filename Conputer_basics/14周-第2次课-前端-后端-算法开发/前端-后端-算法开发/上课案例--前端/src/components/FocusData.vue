<template>
  <div class="focus-container">
    <!-- 标题 -->
    <div class="card-header">
      <div class="header-title">
        <span class="icon">🎯</span>
        <span class="title">专注力分析</span>
      </div>
    </div>

    <!-- 专注力仪表 -->
    <div class="focus-gauge">
      <canvas ref="gaugeCanvas" class="gauge-canvas"></canvas>
      <div class="gauge-center">
        <div class="gauge-value">{{ focusLevel }}%</div>
        <div class="gauge-label">专注度</div>
      </div>
    </div>

    <!-- 专注力指标 -->
    <div class="focus-metrics">
      <div class="metric-item">
        <span class="metric-label">持续时间</span>
        <span class="metric-value">{{ duration }}min</span>
      </div>
      <div class="metric-item">
        <span class="metric-label">中断次数</span>
        <span class="metric-value">{{ interruptions }}</span>
      </div>
      <div class="metric-item">
        <span class="metric-label">稳定性</span>
        <span class="metric-value">{{ stability }}%</span>
      </div>
    </div>

    <!-- 时间线 -->
    <div class="timeline-section">
      <div class="timeline-label">专注力趋势</div>
      <canvas ref="timelineCanvas" class="timeline-canvas"></canvas>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'

export default {
  name: 'FocusData',
  setup() {
    const gaugeCanvas = ref(null)
    const timelineCanvas = ref(null)
    const focusLevel = ref(75)
    const duration = ref(45)
    const interruptions = ref(3)
    const stability = ref(82)

    let gaugeCtx = null
    let timelineCtx = null
    let gaugeAnimationId = null
    let timelineAnimationId = null
    let frameCount = 0
    let focusHistory = Array(100).fill(0).map(() => Math.random() * 30 + 60)

    const drawGauge = () => {
      if (!gaugeCtx) return

      const canvas = gaugeCanvas.value
      const width = canvas.width || 300
      const height = canvas.height || 140
      const centerX = width / 2
      const centerY = height / 2
      const radius = Math.max(10, Math.min(width, height) / 2 - 20)

      // 清空画布
      gaugeCtx.fillStyle = 'rgba(10, 14, 39, 0.2)'
      gaugeCtx.fillRect(0, 0, width, height)

      // 绘制背景圆弧
      gaugeCtx.strokeStyle = 'rgba(0, 212, 255, 0.2)'
      gaugeCtx.lineWidth = 8
      gaugeCtx.beginPath()
      gaugeCtx.arc(centerX, centerY, radius, Math.PI * 0.75, Math.PI * 2.25)
      gaugeCtx.stroke()

      // 绘制进度圆弧
      const progress = focusLevel.value / 100
      const startAngle = Math.PI * 0.75
      const endAngle = startAngle + (Math.PI * 1.5) * progress

      // 渐变色
      const gradient = gaugeCtx.createLinearGradient(
        centerX - radius,
        centerY,
        centerX + radius,
        centerY
      )
      gradient.addColorStop(0, 'rgba(0, 212, 255, 0.8)')
      gradient.addColorStop(0.5, 'rgba(0, 153, 255, 0.8)')
      gradient.addColorStop(1, 'rgba(0, 255, 136, 0.8)')

      gaugeCtx.strokeStyle = gradient
      gaugeCtx.lineWidth = 8
      gaugeCtx.lineCap = 'round'
      gaugeCtx.beginPath()
      gaugeCtx.arc(centerX, centerY, radius, startAngle, endAngle)
      gaugeCtx.stroke()

      // 绘制刻度
      gaugeCtx.strokeStyle = 'rgba(0, 212, 255, 0.4)'
      gaugeCtx.lineWidth = 2
      for (let i = 0; i <= 10; i++) {
        const angle = Math.PI * 0.75 + (Math.PI * 1.5) * (i / 10)
        const x1 = centerX + Math.cos(angle) * (radius - 10)
        const y1 = centerY + Math.sin(angle) * (radius - 10)
        const x2 = centerX + Math.cos(angle) * (radius + 5)
        const y2 = centerY + Math.sin(angle) * (radius + 5)
        gaugeCtx.beginPath()
        gaugeCtx.moveTo(x1, y1)
        gaugeCtx.lineTo(x2, y2)
        gaugeCtx.stroke()
      }

      // 绘制指针
      const pointerAngle = Math.PI * 0.75 + (Math.PI * 1.5) * progress
      const pointerLength = radius - 15
      const pointerX = centerX + Math.cos(pointerAngle) * pointerLength
      const pointerY = centerY + Math.sin(pointerAngle) * pointerLength

      gaugeCtx.strokeStyle = 'rgba(255, 0, 110, 0.8)'
      gaugeCtx.lineWidth = 3
      gaugeCtx.beginPath()
      gaugeCtx.moveTo(centerX, centerY)
      gaugeCtx.lineTo(pointerX, pointerY)
      gaugeCtx.stroke()

      // 绘制中心圆
      gaugeCtx.fillStyle = 'rgba(10, 14, 39, 0.9)'
      gaugeCtx.beginPath()
      gaugeCtx.arc(centerX, centerY, 12, 0, Math.PI * 2)
      gaugeCtx.fill()

      gaugeCtx.strokeStyle = 'rgba(0, 212, 255, 0.6)'
      gaugeCtx.lineWidth = 2
      gaugeCtx.beginPath()
      gaugeCtx.arc(centerX, centerY, 12, 0, Math.PI * 2)
      gaugeCtx.stroke()

      frameCount++
      gaugeAnimationId = requestAnimationFrame(drawGauge)
    }

    const drawTimeline = () => {
      if (!timelineCtx) return

      const canvas = timelineCanvas.value
      const width = canvas.width
      const height = canvas.height
      const padding = 10

      // 清空画布
      timelineCtx.fillStyle = 'rgba(10, 14, 39, 0.1)'
      timelineCtx.fillRect(0, 0, width, height)

      // 绘制网格
      timelineCtx.strokeStyle = 'rgba(0, 212, 255, 0.1)'
      timelineCtx.lineWidth = 1
      const gridSpacing = 20
      for (let i = 0; i < width; i += gridSpacing) {
        timelineCtx.beginPath()
        timelineCtx.moveTo(i, 0)
        timelineCtx.lineTo(i, height)
        timelineCtx.stroke()
      }

      // 绘制基线
      timelineCtx.strokeStyle = 'rgba(0, 212, 255, 0.3)'
      timelineCtx.lineWidth = 1
      timelineCtx.beginPath()
      timelineCtx.moveTo(0, height / 2)
      timelineCtx.lineTo(width, height / 2)
      timelineCtx.stroke()

      // 绘制专注力曲线
      const chartWidth = width - padding * 2
      const chartHeight = height - padding * 2
      const pointSpacing = chartWidth / (focusHistory.length - 1)

      timelineCtx.strokeStyle = 'rgba(0, 212, 255, 0.8)'
      timelineCtx.lineWidth = 2
      timelineCtx.beginPath()
      focusHistory.forEach((value, index) => {
        const x = padding + index * pointSpacing
        const y = height - padding - (value / 100) * chartHeight
        if (index === 0) {
          timelineCtx.moveTo(x, y)
        } else {
          timelineCtx.lineTo(x, y)
        }
      })
      timelineCtx.stroke()

      // 绘制填充区域
      const gradient = timelineCtx.createLinearGradient(0, 0, 0, height)
      gradient.addColorStop(0, 'rgba(0, 212, 255, 0.3)')
      gradient.addColorStop(1, 'rgba(0, 212, 255, 0)')
      timelineCtx.fillStyle = gradient
      timelineCtx.beginPath()
      focusHistory.forEach((value, index) => {
        const x = padding + index * pointSpacing
        const y = height - padding - (value / 100) * chartHeight
        if (index === 0) {
          timelineCtx.moveTo(x, y)
        } else {
          timelineCtx.lineTo(x, y)
        }
      })
      timelineCtx.lineTo(width - padding, height - padding)
      timelineCtx.lineTo(padding, height - padding)
      timelineCtx.closePath()
      timelineCtx.fill()

      // 更新数据
      focusHistory.shift()
      focusHistory.push(Math.random() * 30 + 60)

      frameCount++
      if (frameCount % 10 === 0) {
        focusLevel.value = Math.max(30, Math.min(95, focusLevel.value + (Math.random() - 0.5) * 5))
        duration.value = Math.floor(focusLevel.value / 2)
        interruptions.value = Math.max(0, Math.floor((100 - focusLevel.value) / 20))
        stability.value = Math.max(50, Math.min(100, stability.value + (Math.random() - 0.5) * 3))
      }

      timelineAnimationId = requestAnimationFrame(drawTimeline)
    }

    onMounted(() => {
      const gaugeCanvas_ = gaugeCanvas.value
      gaugeCtx = gaugeCanvas_.getContext('2d')
      gaugeCanvas_.width = gaugeCanvas_.offsetWidth
      gaugeCanvas_.height = gaugeCanvas_.offsetHeight
      drawGauge()

      const timelineCanvas_ = timelineCanvas.value
      timelineCtx = timelineCanvas_.getContext('2d')
      timelineCanvas_.width = timelineCanvas_.offsetWidth
      timelineCanvas_.height = timelineCanvas_.offsetHeight
      drawTimeline()
    })

    onUnmounted(() => {
      if (gaugeAnimationId) cancelAnimationFrame(gaugeAnimationId)
      if (timelineAnimationId) cancelAnimationFrame(timelineAnimationId)
    })

    return {
      gaugeCanvas,
      timelineCanvas,
      focusLevel,
      duration,
      interruptions,
      stability
    }
  }
}
</script>

<style scoped>
.focus-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 20px;
  gap: 15px;
}

@media (max-width: 1024px) {
  .focus-container {
    padding: 15px;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .focus-container {
    padding: 10px;
    gap: 10px;
  }
}

/* 卡片头部 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 15px;
  border-bottom: 1px solid var(--border-color);
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 768px) {
  .card-header {
    padding-bottom: 10px;
    gap: 6px;
  }
}

.header-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: bold;
}

@media (max-width: 768px) {
  .header-title {
    font-size: 14px;
    gap: 6px;
  }
}

.icon {
  font-size: 20px;
}

@media (max-width: 768px) {
  .icon {
    font-size: 16px;
  }
}

.title {
  background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

/* 专注力仪表 */
.focus-gauge {
  position: relative;
  height: 140px;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .focus-gauge {
    height: 120px;
  }
}

@media (max-width: 768px) {
  .focus-gauge {
    height: 100px;
  }
}

.gauge-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

.gauge-center {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  pointer-events: none;
}

.gauge-value {
  font-size: 24px;
  font-weight: bold;
  color: var(--primary-color);
  font-family: 'Courier New', monospace;
}

@media (max-width: 768px) {
  .gauge-value {
    font-size: 18px;
  }
}

.gauge-label {
  font-size: 10px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

@media (max-width: 768px) {
  .gauge-label {
    font-size: 9px;
  }
}

/* 专注力指标 */
.focus-metrics {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

@media (max-width: 768px) {
  .focus-metrics {
    grid-template-columns: repeat(2, 1fr);
    gap: 6px;
  }
}

@media (max-width: 480px) {
  .focus-metrics {
    grid-template-columns: 1fr;
    gap: 4px;
  }
}

.metric-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px;
  background: rgba(0, 212, 255, 0.05);
  border: 1px solid rgba(0, 212, 255, 0.1);
  border-radius: 4px;
}

@media (max-width: 768px) {
  .metric-item {
    padding: 8px;
    gap: 4px;
  }
}

.metric-label {
  font-size: 10px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

@media (max-width: 768px) {
  .metric-label {
    font-size: 9px;
  }
}

.metric-value {
  font-size: 14px;
  font-weight: bold;
  color: var(--primary-color);
  font-family: 'Courier New', monospace;
}

@media (max-width: 768px) {
  .metric-value {
    font-size: 12px;
  }
}

/* 时间线 */
.timeline-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

@media (max-width: 768px) {
  .timeline-section {
    gap: 6px;
  }
}

.timeline-label {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding-left: 5px;
}

@media (max-width: 768px) {
  .timeline-label {
    font-size: 10px;
  }
}

.timeline-canvas {
  width: 100%;
  height: 100%;
  display: block;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
  min-height: 80px;
}

@media (max-width: 768px) {
  .timeline-canvas {
    min-height: 60px;
  }
}
</style>

