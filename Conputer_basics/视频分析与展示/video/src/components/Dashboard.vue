<template>
  <div class="dashboard-container">
    <header class="dashboard-header">
      <div class="header-left">
        <div class="logo">
          <span class="logo-icon">📊</span>
          <span class="logo-text">数据可视化大屏</span>
        </div>
      </div>
      <div class="header-center">
        <div class="time-display">
          <span class="time">{{ currentTime }}</span>
          <span class="date">{{ currentDate }}</span>
        </div>
      </div>
      <div class="header-right">
        <div class="system-status">
          <span class="status-item">
            <span class="status-dot online"></span>
            <span>系统在线</span>
          </span>
          <span class="status-item">
            <span class="status-dot">●</span>
            <span>{{ fps }} FPS</span>
          </span>
        </div>
        <button type="button" class="logout-btn" @click.stop.prevent="emitLogout" aria-label="登出">登出</button>
      </div>
    </header>
    <main class="dashboard-main">
      <div class="dashboard-section left-section">
        <VideoStream />
      </div>
      <div class="dashboard-section center-section">
        <MillimeterWaveData />
      </div>
      <div class="dashboard-section right-top-section">
        <EmotionData />
      </div>
      <div class="dashboard-section right-bottom-section">
        <FocusData />
      </div>
    </main>
    <footer class="dashboard-footer">
      <div class="footer-item">
        <span class="label">数据更新频率：</span>
        <span class="value">60Hz</span>
      </div>
      <div class="footer-item">
        <span class="label">连接状态：</span>
        <span class="value online">✓ 已连接</span>
      </div>
      <div class="footer-item">
        <span class="label">数据源：</span>
        <span class="value">多源融合</span>
      </div>
      <div class="footer-item">
        <span class="label">最后更新：</span>
        <span class="value">{{ lastUpdate }}</span>
      </div>
    </footer>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import VideoStream from './VideoStream.vue'
import MillimeterWaveData from './MillimeterWaveData.vue'
import EmotionData from './EmotionData.vue'
import FocusData from './FocusData.vue'

export default {
  name: 'Dashboard',
  components: {
    VideoStream,
    MillimeterWaveData,
    EmotionData,
    FocusData
  },
  emits: ['logout'],
  setup(_, { emit }) {
    const currentTime = ref('')
    const currentDate = ref('')
    const lastUpdate = ref('')
    const fps = ref(60)
    let updateInterval = null
    let fpsInterval = null
    let frameCount = 0
    let lastFpsTime = Date.now()

    const updateDateTime = () => {
      const now = new Date()
      const hours = String(now.getHours()).padStart(2, '0')
      const minutes = String(now.getMinutes()).padStart(2, '0')
      const seconds = String(now.getSeconds()).padStart(2, '0')
      currentTime.value = `${hours}:${minutes}:${seconds}`

      const year = now.getFullYear()
      const month = String(now.getMonth() + 1).padStart(2, '0')
      const date = String(now.getDate()).padStart(2, '0')
      const dayNames = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
      const dayName = dayNames[now.getDay()]
      currentDate.value = `${year}-${month}-${date} ${dayName}`

      lastUpdate.value = `${hours}:${minutes}:${seconds}`
    }

    const calculateFps = () => {
      frameCount++
      const now = Date.now()
      if (now - lastFpsTime >= 1000) {
        fps.value = frameCount
        frameCount = 0
        lastFpsTime = now
      }
    }

    onMounted(() => {
      updateDateTime()
      updateInterval = setInterval(updateDateTime, 1000)
      fpsInterval = setInterval(calculateFps, 16)
    })

    onUnmounted(() => {
      clearInterval(updateInterval)
      clearInterval(fpsInterval)
    })

    const emitLogout = () => {
      emit('logout')
    }

    return {
      currentTime,
      currentDate,
      lastUpdate,
      fps,
      emitLogout
    }
  }
}
</script>

<style scoped>
.dashboard-container {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  background: linear-gradient(135deg, #0a0e27 0%, #1a1f4b 50%, #0a0e27 100%);
  color: var(--text-primary);
  overflow: hidden;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 30px;
  background: rgba(10, 14, 39, 0.8);
  border-bottom: 1px solid var(--border-color);
  backdrop-filter: blur(10px);
  z-index: 100;
  flex-wrap: wrap;
  gap: 10px;
}

@media (max-width: 1024px) {
  .dashboard-header {
    padding: 12px 20px;
  }
}

@media (max-width: 768px) {
  .dashboard-header {
    padding: 10px 15px;
    flex-direction: column;
    gap: 8px;
  }
}

.header-left {
  flex: 1;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 20px;
  font-weight: bold;
}

@media (max-width: 768px) {
  .logo {
    font-size: 16px;
    gap: 8px;
  }
}

.logo-icon {
  font-size: 28px;
}

.logo-text {
  background: linear-gradient(135deg, var(--primary-color), var(--secondary-color));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.header-center {
  flex: 1;
  text-align: center;
}

.time-display {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.time {
  font-size: 18px;
  font-weight: bold;
  color: var(--primary-color);
  font-family: 'Courier New', monospace;
}

.date {
  font-size: 12px;
  color: var(--text-secondary);
}

.header-right {
  flex: 1;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 30px;
}

@media (max-width: 1024px) {
  .header-right {
    gap: 20px;
  }
}

@media (max-width: 768px) {
  .header-right {
    flex: none;
    gap: 15px;
  }
}

.system-status {
  display: flex;
  gap: 20px;
  font-size: 12px;
}

@media (max-width: 768px) {
  .system-status {
    gap: 10px;
    font-size: 10px;
  }
}

.status-item {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
}

.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--warning-color);
  animation: pulse 1.5s ease-in-out infinite;
}

.status-dot.online {
  background: var(--success-color);
}

.logout-btn {
  padding: 8px 16px;
  background: transparent;
  border: 1px solid var(--primary-color);
  border-radius: 4px;
  color: var(--primary-color);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.logout-btn:hover {
  background: var(--primary-color);
  color: #000;
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.4);
}

.dashboard-main {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  grid-template-rows: 1fr 1fr;
  gap: 20px;
  padding: 20px;
  overflow: hidden;
}

.dashboard-section {
  background: rgba(15, 21, 53, 0.4);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow: hidden;
  backdrop-filter: blur(10px);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  animation: slideInUp 0.6s ease-out;
}

.left-section {
  grid-column: 1;
  grid-row: 1 / 3;
  animation-delay: 0.1s;
}

.center-section {
  grid-column: 2;
  grid-row: 1 / 3;
  animation-delay: 0.2s;
}

.right-top-section {
  grid-column: 3;
  grid-row: 1;
  animation-delay: 0.3s;
}

.right-bottom-section {
  grid-column: 3;
  grid-row: 2;
  animation-delay: 0.4s;
}

.dashboard-footer {
  display: flex;
  justify-content: space-around;
  align-items: center;
  padding: 15px 30px;
  background: rgba(10, 14, 39, 0.8);
  border-top: 1px solid var(--border-color);
  backdrop-filter: blur(10px);
  font-size: 12px;
  flex-wrap: wrap;
  gap: 10px;
}

.footer-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.footer-item .label {
  color: var(--text-secondary);
}

.footer-item .value {
  color: var(--primary-color);
  font-weight: bold;
}

.footer-item .value.online {
  color: var(--success-color);
}

/* 超大屏幕 */
@media (max-width: 1920px) {
  .dashboard-main {
    gap: 16px;
    padding: 16px;
  }
}

/* 大屏幕 */
@media (max-width: 1600px) {
  .dashboard-main {
    grid-template-columns: 1fr 1fr;
    grid-template-rows: 1fr 1fr 1fr;
  }

  .left-section {
    grid-column: 1;
    grid-row: 1 / 3;
  }

  .center-section {
    grid-column: 2;
    grid-row: 1 / 3;
  }

  .right-top-section {
    grid-column: 1 / 3;
    grid-row: 3;
  }

  .right-bottom-section {
    display: none;
  }
}

/* 中等屏幕 */
@media (max-width: 1200px) {
  .dashboard-main {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
    gap: 12px;
    padding: 12px;
  }

  .left-section,
  .center-section,
  .right-top-section,
  .right-bottom-section {
    grid-column: 1;
    grid-row: auto;
  }
}

/* 平板 */
@media (max-width: 1024px) {
  .dashboard-main {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
    gap: 12px;
    padding: 12px;
  }

  .left-section,
  .center-section,
  .right-top-section,
  .right-bottom-section {
    grid-column: 1;
    grid-row: auto;
  }

  .dashboard-footer {
    padding: 12px 20px;
    font-size: 11px;
  }
}

/* 小屏幕 */
@media (max-width: 768px) {
  .dashboard-main {
    gap: 10px;
    padding: 10px;
  }

  .dashboard-footer {
    padding: 10px 15px;
    font-size: 10px;
    justify-content: flex-start;
  }

  .footer-item {
    gap: 4px;
  }
}

/* 超小屏幕 */
@media (max-width: 480px) {
  .dashboard-main {
    gap: 8px;
    padding: 8px;
  }

  .dashboard-footer {
    padding: 8px 10px;
    font-size: 9px;
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>

