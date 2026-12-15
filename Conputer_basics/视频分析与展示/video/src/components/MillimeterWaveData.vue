<template>
  <div class="mmwave-container">
    <!-- 标题 -->
    <div class="card-header">
      <div class="header-title">
        <span class="icon">📡</span>
        <span class="title">毫米波数据</span>
      </div>
      <div class="status-indicator">
        <span class="dot"></span>
        <span>实时监测</span>
      </div>
    </div>

    <!-- 主显示区域 -->
    <div class="mmwave-display">
      <!-- 雷达图 -->
      <div class="radar-section">
        <canvas ref="radarCanvas" class="radar-canvas"></canvas>
        <div class="radar-overlay">
          <div class="center-dot"></div>
        </div>
      </div>

      <!-- 数据面板 -->
      <div class="data-panel">
        <div class="data-row">
          <span class="data-label">距离</span>
          <div class="data-value-wrapper">
            <span class="data-value">{{ distance }}</span>
            <span class="data-unit">cm</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: (distance / 300) * 100 + '%' }"></div>
          </div>
        </div>

        <div class="data-row">
          <span class="data-label">速度</span>
          <div class="data-value-wrapper">
            <span class="data-value">{{ velocity }}</span>
            <span class="data-unit">m/s</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: (velocity / 5) * 100 + '%' }"></div>
          </div>
        </div>

        <div class="data-row">
          <span class="data-label">信号强度</span>
          <div class="data-value-wrapper">
            <span class="data-value">{{ signalStrength }}</span>
            <span class="data-unit">dBm</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: ((signalStrength + 100) / 100) * 100 + '%' }"></div>
          </div>
        </div>

        <div class="data-row">
          <span class="data-label">频率</span>
          <div class="data-value-wrapper">
            <span class="data-value">{{ frequency }}</span>
            <span class="data-unit">GHz</span>
          </div>
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: (frequency / 80) * 100 + '%' }"></div>
          </div>
        </div>
      </div>
    </div>

    <!-- 波形显示 -->
    <div class="waveform-section">
      <canvas ref="waveformCanvas" class="waveform-canvas"></canvas>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'

export default {
  name: 'MillimeterWaveData',
  setup() {
    const radarCanvas = ref(null)
    const waveformCanvas = ref(null)
    const distance = ref(150)
    const velocity = ref(2.5)
    const signalStrength = ref(-45)
    const frequency = ref(60)

    let radarCtx = null
    let waveformCtx = null
    let radarAnimationId = null
    let waveformAnimationId = null
    let frameCount = 0

    const drawRadar = () => {
      if (!radarCtx) return

      const canvas = radarCanvas.value
      const width = canvas.width
      const height = canvas.height
      const centerX = width / 2
      const centerY = height / 2
      const maxRadius = Math.min(width, height) / 2 - 20

      // 清空画布
      radarCtx.fillStyle = 'rgba(10, 14, 39, 0.2)'
      radarCtx.fillRect(0, 0, width, height)

      // 绘制同心圆
      radarCtx.strokeStyle = 'rgba(0, 212, 255, 0.3)'
      radarCtx.lineWidth = 1
      for (let i = 1; i <= 4; i++) {
        const radius = (maxRadius / 4) * i
        radarCtx.beginPath()
        radarCtx.arc(centerX, centerY, radius, 0, Math.PI * 2)
        radarCtx.stroke()
      }

      // 绘制十字线
      radarCtx.strokeStyle = 'rgba(0, 212, 255, 0.2)'
      radarCtx.lineWidth = 1
      radarCtx.beginPath()
      radarCtx.moveTo(centerX - maxRadius, centerY)
      radarCtx.lineTo(centerX + maxRadius, centerY)
      radarCtx.stroke()
      radarCtx.beginPath()
      radarCtx.moveTo(centerX, centerY - maxRadius)
      radarCtx.lineTo(centerX, centerY + maxRadius)
      radarCtx.stroke()

      // 绘制扫描线
      const scanAngle = (frameCount * 2) % 360
      const radians = (scanAngle * Math.PI) / 180
      radarCtx.strokeStyle = 'rgba(0, 212, 255, 0.6)'
      radarCtx.lineWidth = 2
      radarCtx.beginPath()
      radarCtx.moveTo(centerX, centerY)
      radarCtx.lineTo(
        centerX + Math.cos(radians) * maxRadius,
        centerY + Math.sin(radians) * maxRadius
      )
      radarCtx.stroke()

      // 绘制扫描区域
      radarCtx.fillStyle = 'rgba(0, 212, 255, 0.1)'
      radarCtx.beginPath()
      radarCtx.moveTo(centerX, centerY)
      radarCtx.arc(centerX, centerY, maxRadius, radians - 0.3, radians + 0.3)
      radarCtx.lineTo(centerX, centerY)
      radarCtx.fill()

      // 绘制目标点
      const targetDistance = (distance.value / 300) * maxRadius
      const targetAngle = (frameCount * 1.5) % 360
      const targetRadians = (targetAngle * Math.PI) / 180
      const targetX = centerX + Math.cos(targetRadians) * targetDistance
      const targetY = centerY + Math.sin(targetRadians) * targetDistance

      radarCtx.fillStyle = 'rgba(255, 0, 110, 0.8)'
      radarCtx.beginPath()
      radarCtx.arc(targetX, targetY, 6, 0, Math.PI * 2)
      radarCtx.fill()

      // 目标周围的光晕
      radarCtx.strokeStyle = 'rgba(255, 0, 110, 0.4)'
      radarCtx.lineWidth = 2
      radarCtx.beginPath()
      radarCtx.arc(targetX, targetY, 12, 0, Math.PI * 2)
      radarCtx.stroke()

      frameCount++
      radarAnimationId = requestAnimationFrame(drawRadar)
    }

    const drawWaveform = () => {
      if (!waveformCtx) return

      const canvas = waveformCanvas.value
      const width = canvas.width
      const height = canvas.height

      // 清空画布
      waveformCtx.fillStyle = 'rgba(10, 14, 39, 0.1)'
      waveformCtx.fillRect(0, 0, width, height)

      // 绘制网格
      waveformCtx.strokeStyle = 'rgba(0, 212, 255, 0.1)'
      waveformCtx.lineWidth = 1
      const gridSpacing = 40
      for (let i = 0; i < width; i += gridSpacing) {
        waveformCtx.beginPath()
        waveformCtx.moveTo(i, 0)
        waveformCtx.lineTo(i, height)
        waveformCtx.stroke()
      }
      for (let i = 0; i < height; i += gridSpacing) {
        waveformCtx.beginPath()
        waveformCtx.moveTo(0, i)
        waveformCtx.lineTo(width, i)
        waveformCtx.stroke()
      }

      // 绘制波形
      waveformCtx.strokeStyle = 'rgba(0, 212, 255, 0.8)'
      waveformCtx.lineWidth = 2
      waveformCtx.beginPath()
      for (let x = 0; x < width; x++) {
        const t = (x + frameCount * 2) / 50
        const y = height / 2 + Math.sin(t) * (height / 4) + Math.sin(t * 0.5) * (height / 8)
        if (x === 0) {
          waveformCtx.moveTo(x, y)
        } else {
          waveformCtx.lineTo(x, y)
        }
      }
      waveformCtx.stroke()

      // 绘制第二条波形
      waveformCtx.strokeStyle = 'rgba(0, 153, 255, 0.6)'
      waveformCtx.lineWidth = 1.5
      waveformCtx.beginPath()
      for (let x = 0; x < width; x++) {
        const t = (x + frameCount * 1.5) / 50
        const y = height / 2 + Math.cos(t) * (height / 5)
        if (x === 0) {
          waveformCtx.moveTo(x, y)
        } else {
          waveformCtx.lineTo(x, y)
        }
      }
      waveformCtx.stroke()

      // 更新数据
      distance.value = Math.sin(frameCount * 0.02) * 100 + 150
      velocity.value = Math.sin(frameCount * 0.015) * 2 + 2.5
      signalStrength.value = Math.sin(frameCount * 0.01) * 20 - 45
      frequency.value = Math.sin(frameCount * 0.025) * 10 + 60

      waveformAnimationId = requestAnimationFrame(drawWaveform)
    }

    onMounted(() => {
      const radarCanvas_ = radarCanvas.value
      radarCtx = radarCanvas_.getContext('2d')
      radarCanvas_.width = radarCanvas_.offsetWidth
      radarCanvas_.height = radarCanvas_.offsetHeight
      drawRadar()

      const waveformCanvas_ = waveformCanvas.value
      waveformCtx = waveformCanvas_.getContext('2d')
      waveformCanvas_.width = waveformCanvas_.offsetWidth
      waveformCanvas_.height = waveformCanvas_.offsetHeight
      drawWaveform()
    })

    onUnmounted(() => {
      if (radarAnimationId) cancelAnimationFrame(radarAnimationId)
      if (waveformAnimationId) cancelAnimationFrame(waveformAnimationId)
    })

    return {
      radarCanvas,
      waveformCanvas,
      distance,
      velocity,
      signalStrength,
      frequency
    }
  }
}
</script>

<style scoped>
.mmwave-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 20px;
  gap: 15px;
}

@media (max-width: 1024px) {
  .mmwave-container {
    padding: 15px;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .mmwave-container {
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

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

@media (max-width: 768px) {
  .status-indicator {
    font-size: 10px;
  }
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success-color);
  animation: pulse 1.5s ease-in-out infinite;
}

/* 主显示区域 */
.mmwave-display {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 15px;
  flex: 1;
}

@media (max-width: 1024px) {
  .mmwave-display {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .mmwave-display {
    gap: 10px;
  }
}

.radar-section {
  position: relative;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
  overflow: hidden;
  min-height: 200px;
}

@media (max-width: 768px) {
  .radar-section {
    min-height: 150px;
  }
}

.radar-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

.radar-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.center-dot {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 8px;
  height: 8px;
  background: var(--primary-color);
  border-radius: 50%;
  box-shadow: 0 0 10px rgba(0, 212, 255, 0.8);
}

/* 数据面板 */
.data-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 15px;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
}

@media (max-width: 768px) {
  .data-panel {
    padding: 10px;
    gap: 8px;
  }
}

.data-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  background: rgba(0, 212, 255, 0.05);
  border-radius: 4px;
  border: 1px solid rgba(0, 212, 255, 0.1);
  flex-wrap: wrap;
}

@media (max-width: 768px) {
  .data-row {
    padding: 6px;
    gap: 6px;
  }
}

.data-label {
  min-width: 60px;
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

@media (max-width: 768px) {
  .data-label {
    min-width: 50px;
    font-size: 10px;
  }
}

.data-value-wrapper {
  display: flex;
  align-items: baseline;
  gap: 4px;
  min-width: 80px;
}

@media (max-width: 768px) {
  .data-value-wrapper {
    min-width: 60px;
  }
}

.data-value {
  font-size: 16px;
  font-weight: bold;
  color: var(--primary-color);
  font-family: 'Courier New', monospace;
}

@media (max-width: 768px) {
  .data-value {
    font-size: 14px;
  }
}

.data-unit {
  font-size: 10px;
  color: var(--text-secondary);
}

@media (max-width: 768px) {
  .data-unit {
    font-size: 9px;
  }
}

.progress-bar {
  flex: 1;
  height: 4px;
  background: rgba(0, 212, 255, 0.1);
  border-radius: 2px;
  overflow: hidden;
  min-width: 60px;
}

@media (max-width: 768px) {
  .progress-bar {
    height: 3px;
  }
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--primary-color), var(--secondary-color));
  border-radius: 2px;
  transition: width 0.3s ease;
}

/* 波形显示 */
.waveform-section {
  height: 120px;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 4px;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .waveform-section {
    height: 100px;
  }
}

@media (max-width: 768px) {
  .waveform-section {
    height: 80px;
  }
}

.waveform-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
</style>

