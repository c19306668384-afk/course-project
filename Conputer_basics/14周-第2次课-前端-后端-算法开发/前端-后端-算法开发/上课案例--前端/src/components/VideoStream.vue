<template>
  <div class="video-stream-container">
    <!-- 顶部标题 + 控制 -->
    <div class="card-header">
      <div class="header-title">
        <span class="icon">📹</span>
        <span class="title">实时视频流</span>
      </div>
      <div class="header-controls">
        <button class="control-btn" :class="{ active: isPlaying }" @click="toggleCamera">
          <span class="dot" :style="{ opacity: isPlaying ? 1 : .4 }"></span>
          {{ isPlaying ? '停止摄像头' : '开启摄像头' }}
        </button>
        <button class="control-btn" @click="startRecord">
          ⏺ 开始录制
        </button>
        <button class="control-btn" @click="stopRecord">
          ⏹ 停止录制
        </button>
        <span class="divider"></span>
        <button class="control-btn" @click="pickFile">📂 打开录像</button>
        <button class="control-btn" :disabled="!playbackUrl" @click="togglePlayback">
          {{ playbackPlaying ? '⏸ 暂停播放' : '▶ 播放录像' }}
        </button>
        <button class="control-btn" :disabled="!playbackUrl" @click="clearPlayback">🧹 清除播放</button>
        <select class="control-select" v-model.number="playbackSpeed" :disabled="!playbackUrl" @change="applyPlaybackSpeed">
          <option :value="0.5">0.5x</option>
          <option :value="1">1x</option>
          <option :value="1.5">1.5x</option>
          <option :value="2">2x</option>
        </select>
        <input ref="fileInput" type="file" accept="video/*" class="hidden-input" @change="onFilePicked" />
        <span class="divider"></span>
        <button class="control-btn" @click="openSetVideosUrlBase">⚙️ 设置保存路径</button>
        <span class="ctl-label" v-if="videosUrlBase">当前URL: {{ videosUrlBase }}</span>
        <button class="control-btn" @click="openSetVideosDirBase">📁 设置本地目录</button>
        <span class="ctl-label" v-if="localVideosDirBase">当前目录: {{ localVideosDirBase }}</span>
      </div>
    </div>

    <!-- 双屏布局：左实时，右回放 -->
    <div class="video-split">
      <!-- 实时屏 -->
      <div class="panel">
        <div class="panel-header">
          <span class="badge live" :class="{ on: isPlaying }">LIVE</span>
          <span class="panel-sub">{{ deviceLabel || '默认摄像头' }}</span>
        </div>
        <div class="video-area">
          <div class="video-placeholder">
            <video
              ref="videoRef"
              class="video-el"
              playsinline
              muted
              :autoplay="isPlaying"
            ></video>
            <!-- 录制合成专用的隐藏画布（用于把时间段叠加进成品视频） -->
            <canvas ref="mixCanvas" class="mix-canvas"></canvas>
            <div class="video-overlay">
              <div class="time-banner live">
                <span>{{ nowStr }}</span>
                <span v-if="recordingStart">｜{{ recordRangeText }}</span>
              </div>
              <div class="scan-line" v-if="isPlaying && showScan"></div>
              <div class="corner corner-tl"></div>
              <div class="corner corner-tr"></div>
              <div class="corner corner-bl"></div>
              <div class="corner corner-br"></div>
            </div>
            <div class="video-info">
              <span class="info-badge">{{ resolution }}</span>
              <span class="info-badge">{{ fps }} FPS</span>
              <span class="info-badge" v-if="isRecording">REC</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 回放屏 -->
      <div class="panel">
        <div class="panel-header">
          <span class="badge playback">PLAYBACK</span>
          <span class="panel-sub">{{ playbackName || '未选择文件' }}</span>
        </div>
        <div class="video-area">
          <div class="video-placeholder">
            <video
              ref="playbackRef"
              class="video-el"
              controls
              :src="playbackUrl || null"
              @play="playbackPlaying = true"
              @pause="playbackPlaying = false"
              @timeupdate="onPlaybackTimeUpdate"
            ></video>
            <div class="video-overlay" v-if="playbackUrl">
              <div class="time-banner playback">{{ playbackTimeText }}</div>
            </div>
            <div class="video-info" v-if="playbackUrl">
              <span class="info-badge">{{ playbackResolution }}</span>
              <span class="info-badge">{{ Math.round(playbackSpeed*100)/100 }}x</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 存储数据列表 -->
    <div class="records-panel" v-if="showInlineRecords">
      <div class="panel-header">
        <span class="badge playback">存储数据</span>
        <div class="records-controls">
          <button class="control-btn" @click="refreshRecords" :disabled="recordsLoading">↻ 刷新</button>
          <label class="ctl-label">每页</label>
          <select class="control-select" v-model.number="pageSize" @change="refreshRecords" :disabled="recordsLoading">
            <option :value="5">5</option>
            <option :value="10">10</option>
            <option :value="20">20</option>
          </select>
          <span class="divider"></span>
          <input class="control-input" v-model.trim="condId" placeholder="ID" />
          <input class="control-input" v-model.trim="condEmotion" placeholder="情绪状态" />
          <button class="control-btn" @click="doCondQuery" :disabled="recordsLoading">条件查询</button>
          <span class="divider"></span>
          <input class="control-input long" v-model.trim="timeStart" placeholder="开始时间 YYYY-MM-DD HH:mm:ss" />
          <input class="control-input long" v-model.trim="timeEnd" placeholder="结束时间 YYYY-MM-DD HH:mm:ss" />
          <button class="control-btn" @click="doTimeQuery" :disabled="recordsLoading">时间段查询</button>
          <button class="control-btn" @click="resetQuery" :disabled="recordsLoading">重置</button>
        </div>
      </div>
      <div class="records-table">
        <div class="thead">
          <div>执行时间</div>
          <div>情绪状态</div>
          <div>置信度</div>
          <div>视频路径</div>
          <div class="center">操作</div>
        </div>
        <div v-if="!recordsLoading && records.length === 0" class="empty">暂无数据</div>
        <div v-else class="tbody">
          <div class="row" v-for="r in records" :key="r.id || r._id || r.video_path + String(r['置信度'])">
            <div>{{ formatRecordTime(r) }}</div>
            <div>{{ r['情绪状态'] || r.emotion_state || r.emotion || '-' }}</div>
            <div>{{ (r['置信度'] ?? r.confidence) ?? '-' }}</div>
            <div class="path" :title="r.video_path">{{ r.video_path }}</div>
            <div class="center">
              <button class="mini-btn" @click="openRecord(r)">播放</button>
              <button class="mini-btn" @click="analyzeRecord(r)">分析</button>
            </div>
          </div>
        </div>
        <div class="pager">
          <button class="mini-btn" @click="prevPage" :disabled="page<=1 || recordsLoading">上一页</button>
          <span>第 {{ page }} 页</span>
          <button class="mini-btn" @click="nextPage" :disabled="recordsLoading || !hasMore">下一页</button>
        </div>
      </div>
    </div>

    <!-- 统计信息（可选） -->
    <div class="stats-container">
      <div class="stat-item">
        <span class="stat-label">状态</span>
        <span class="stat-value">{{ isPlaying ? '运行中' : '未开启' }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">实时FPS</span>
        <span class="stat-value">{{ fps }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">回放</span>
        <span class="stat-value">{{ playbackUrl ? (playbackPlaying ? '播放中' : '暂停') : '—' }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">录制</span>
        <span class="stat-value">{{ isRecording ? '进行中' : '—' }}</span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onUnmounted } from 'vue'
import { exampleInfo } from '../services/exampleInfo'
import { uploadVideo } from '../services/upload'
import { API_BASE } from '../services/http'
import { toLocalDate, formatUTCDateTime, formatHMS } from '../utils/time'

export default {
  name: 'VideoStream',
  setup() {
    // 实时相关
    const videoRef = ref(null)
    const streamRef = ref(null)
    const isPlaying = ref(false)
    const isRecording = ref(false)
    const mediaRecorder = ref(null)
    const recordChunks = ref([])

    // 录制格式优先选择 MP4（若浏览器支持），否则回退 WebM
    let chosenMime = 'video/webm'
    let chosenExt = 'webm'
    const pickMime = () => {
      const candidates = [
        'video/mp4;codecs=avc1', // H.264 in MP4（部分浏览器支持，如 Safari）
        'video/mp4',
        'video/webm;codecs=vp9',
        'video/webm;codecs=vp8',
        'video/webm'
      ]
      if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported) {
        for (const m of candidates) {
          try {
            if (MediaRecorder.isTypeSupported(m)) {
              const ext = m.includes('mp4') ? 'mp4' : 'webm'
              return { mime: m, ext }
            }
          } catch {}
        }
      }
      return { mime: 'video/webm', ext: 'webm' }
    }

    const resolution = ref('—')
    const fps = ref(0)
    const deviceLabel = ref('')
    const showScan = ref(true)

    // 叠加合成（把时间段写进视频）
    const mixCanvas = ref(null)
    let mixCtx = null
    const canvasStreamRef = ref(null)
    let compositeRaf = null

    // 时间段显示（实时报时 + 录制时间段）
    const nowStr = ref('')
    const recordingStart = ref(null)
    const recordingEnd = ref(null)
    const recordRangeText = ref('')
    let clockTimer = null

    // 回放相关
    const playbackRef = ref(null)
    const playbackUrl = ref('')
    const playbackName = ref('')
    const playbackPlaying = ref(false)
    const playbackSpeed = ref(1)
    const playbackResolution = ref('—')
    const playbackTimeText = ref('00:00:00 / 00:00:00')
    const fileInput = ref(null)

    // 可配置：保存到数据库的视频基础URL（优先用本地设置，其次用环境变量）
    const initialVideosUrlBase = ((localStorage.getItem('VIDEOS_URL_BASE') || import.meta?.env?.VITE_VIDEOS_URL_BASE || '').trim()).replace(/\/$/, '')
    const videosUrlBase = ref(initialVideosUrlBase)
    const openSetVideosUrlBase = () => {
      const curr = videosUrlBase.value || ''
      const example = curr || `${API_BASE.replace(/\/$/, '')}/videos`
      const val = prompt('请输入视频基础URL（用于存入数据库，如 http://服务器IP:端口/videos）：', example)
      if (val == null) return
      const cleaned = String(val).trim().replace(/\/$/, '')
      if (!/^https?:\/\//i.test(cleaned)) {
        alert('必须以 http:// 或 https:// 开头')
        return
      }
      videosUrlBase.value = cleaned
      try { localStorage.setItem('VIDEOS_URL_BASE', cleaned) } catch {}
      alert('保存成功：' + cleaned)
    }

    // 方案A：把可访问URL(/videos/xxx 或 http(s)://API_BASE/videos/xxx)映射为服务器本地绝对路径
    const ENV_VIDEOS_DIR_BASE = (import.meta?.env?.VITE_VIDEOS_DIR_BASE ?? '').trim().replace(/[\\\/]$/, '')
    const initialLocalVideosDirBase = ((localStorage.getItem('VIDEOS_DIR_BASE') || ENV_VIDEOS_DIR_BASE)).trim()
    const localVideosDirBase = ref(initialLocalVideosDirBase)
    const openSetVideosDirBase = () => {
      const curr = localVideosDirBase.value || ''
      const val = prompt('请输入本地视频目录（用于AI分析本地绝对路径，如 C:/Users/你/Downloads 或 /srv/videos）：', curr)
      if (val == null) return
      const cleaned = String(val).trim().replace(/[\\\/]$/, '')
      if (!cleaned) { alert('目录不能为空'); return }
      localVideosDirBase.value = cleaned
      try { localStorage.setItem('VIDEOS_DIR_BASE', cleaned) } catch {}
      alert('本地目录已保存：' + cleaned)
    }
    const urlToLocal = (p) => {
      if (!p) return p
      const BASE_DIR = (localVideosDirBase.value || ENV_VIDEOS_DIR_BASE || '').replace(/[\\\/]$/, '')
      if (!BASE_DIR) return p
      try {
        const base = (API_BASE || '').replace(/\/$/, '')
        // 1) 绝对 URL 且与 API_BASE 同源，且指向 /videos/
        if (/^https?:\/\//i.test(p)) {
          const u = new URL(p)
          const b = new URL(base)
          if (u.origin === b.origin && u.pathname.startsWith('/videos/')) {
            const rel = decodeURIComponent(u.pathname.substring('/videos/'.length))
            return `${BASE_DIR}/${rel}`
          }
          return p
        }
        // 2) 相对路径以 /videos/ 开头
        if (p.startsWith('/videos/')) {
          const rel = p.substring('/videos/'.length)
          return `${BASE_DIR}/${rel}`
        }
        return p
      } catch {
        return p
      }
    }
    const normalizePathForOS = (abs) => {
      if (!abs) return abs
      const BASE_DIR = localVideosDirBase.value || ENV_VIDEOS_DIR_BASE
      // 简单判断是否为 Windows 盘符，若是则用反斜杠
      if (/:/.test(BASE_DIR || '')) {
        return abs.replace(/\//g, '\\')
      }
      return abs
    }

    // 用于入库的情绪与置信度（可与 EmotionData 联动后替换）
    const currentEmotion = ref('开心')
    const currentConfidence = ref(0.95)


    const showInlineRecords = ref(false)

    // 记录列表 & 查询条件
    const records = ref([])
    const allRecords = ref([])
    const totalCount = ref(0)
    const recordsLoading = ref(false)
    const page = ref(1)
    const pageSize = ref(20)
    const hasMore = ref(false)
    const condId = ref('')
    const condEmotion = ref('')
    const timeStart = ref('')
    const timeEnd = ref('')

    const parseAndSet = (list) => {
      allRecords.value = Array.isArray(list) ? list : []
      page.value = 1
      const start = 0
      const end = Math.min(pageSize.value, allRecords.value.length)
      records.value = allRecords.value.slice(start, end)
      hasMore.value = end < allRecords.value.length
    }

    const fetchRecords = async () => {
      recordsLoading.value = true
      try {
        const json = await exampleInfo.fullQuery()
        const list = Array.isArray(json?.data) ? json.data : []
        totalCount.value = json?.count ?? list.length
        parseAndSet(list)
      } catch (e) {
        console.warn('获取存储数据失败：', e)
        parseAndSet([])
        totalCount.value = 0
      } finally {
        recordsLoading.value = false
      }
    }

    const refreshRecords = () => { page.value = 1; fetchRecords() }
    const nextPage = () => { if (hasMore.value) { page.value++; const start=(page.value-1)*pageSize.value; const end=start+pageSize.value; records.value=allRecords.value.slice(start,end); hasMore.value=end<allRecords.value.length } }
    const prevPage = () => { if (page.value > 1) { page.value--; const start=(page.value-1)*pageSize.value; const end=start+pageSize.value; records.value=allRecords.value.slice(start,end); hasMore.value=end<allRecords.value.length } }

    const doCondQuery = async () => {
      recordsLoading.value = true
      try {
        const body = {}
        if (condId.value) { const n = Number(condId.value); if (!isNaN(n)) body.id = n }
        if (condEmotion.value) body['情绪状态'] = condEmotion.value
        const json = await exampleInfo.query(body)
        const list = Array.isArray(json?.data) ? json.data : []
        totalCount.value = json?.count ?? list.length
        parseAndSet(list)
      } catch (e) {
        console.warn('条件查询失败：', e)
        parseAndSet([])
      } finally {
        recordsLoading.value = false
      }
    }

    const doTimeQuery = async () => {
      if (!timeStart.value || !timeEnd.value) { alert('请输入开始时间与结束时间'); return }
      recordsLoading.value = true
      try {
        const body = { start_time: timeStart.value, end_time: timeEnd.value }
        const json = await exampleInfo.timeQuery(body)
        const list = Array.isArray(json?.data) ? json.data : []
        totalCount.value = json?.count ?? list.length
        parseAndSet(list)
      } catch (e) {
        console.warn('时间段查询失败：', e)
        parseAndSet([])
      } finally {
        recordsLoading.value = false
      }
    }

    const resetQuery = () => {
      condId.value = ''
      condEmotion.value = ''
      timeStart.value = ''
      timeEnd.value = ''
      refreshRecords()
    }

    const openRecord = (r) => {
      const path = r?.video_path
      if (!path) return alert('无视频路径')
      const url = /^https?:\/\//i.test(path) ? path : (path.startsWith('/') ? `${API_BASE}${path}` : path)
      setPlaybackUrl(url, r?.video_path)
    }

    // 调用后端AI分析接口，返回情绪与置信度
    const analyzeRecord = async (r) => {
      try {
        const raw = r?.video_path
        if (!raw) { alert('无视频路径'); return }
        // 直接把数据库里的值传给后端；若是 URL 且后端需要本地绝对路径，可手动覆盖
        let payloadPath = normalizePathForOS(urlToLocal(raw))
        const res = await exampleInfo.ai({ video_path: payloadPath })
        const ok = res?.success !== false
        if (!ok) {
          throw new Error(res?.message || '分析失败')
        }
        const data = res?.data || {}
        // 更新当前情绪/置信度
        if (data.emotion_state != null) currentEmotion.value = data.emotion_state
        if (typeof data.confidence === 'number') currentConfidence.value = data.confidence
        // 自动将分析结果入库
        const pathToSave = (data.video_path ?? raw)
        try {
          await exampleInfo.add({
            '情绪状态': data.emotion_state ?? currentEmotion.value,
            emotion_state: data.emotion_state ?? currentEmotion.value,
            '置信度': data.confidence ?? currentConfidence.value,
            confidence: data.confidence ?? currentConfidence.value,
            video_path: pathToSave
          })
          refreshRecords()
          const confTxt = typeof (data.confidence ?? currentConfidence.value) === 'number'
            ? `${((data.confidence ?? currentConfidence.value)*100).toFixed(1)}%`
            : String(data.confidence ?? currentConfidence.value ?? '-')
          alert(`${res?.message || '分析完成，已入库'}\n情绪：${data.emotion_state ?? currentEmotion.value ?? '-'}\n置信度：${confTxt}`)
        } catch (saveErr) {
          console.warn('分析结果入库失败：', saveErr)
          const confTxt = typeof data.confidence === 'number' ? `${(data.confidence*100).toFixed(1)}%` : String(data.confidence ?? '-')
          alert(`${res?.message || '分析完成'}（入库失败）\n情绪：${data.emotion_state ?? '-'}\n置信度：${confTxt}`)
        }
      } catch (e) {
        // 失败时允许用户手动输入本地绝对路径再次尝试
        const manual = prompt('分析失败，是否手动输入该视频在服务器上的本地绝对路径再试一次？\n例如 C:/videos/xxx.mp4 或 /srv/videos/xxx.mp4', '')
        if (manual) {
          try {
            const res2 = await exampleInfo.ai({ video_path: manual })
            const data2 = res2?.data || {}
            if (data2.emotion_state != null) currentEmotion.value = data2.emotion_state
            if (typeof data2.confidence === 'number') currentConfidence.value = data2.confidence
            const confTxt2 = typeof data2.confidence === 'number' ? `${(data2.confidence*100).toFixed(1)}%` : String(data2.confidence ?? '-')
            alert(`${res2?.message || '分析完成'}\n情绪：${data2.emotion_state ?? '-'}\n置信度：${confTxt2}`)
          } catch (e2) {
            alert('分析接口调用失败：' + (e2.message || e2))
          }
        }
      }
    }

    // FPS 计算
    let rafId = null
    let lastTime = performance.now()
    let frameCounter = 0

    const tick = (now) => {
      frameCounter++
      if (now - lastTime >= 1000) {
        fps.value = frameCounter
        frameCounter = 0
        lastTime = now
      }
      rafId = requestAnimationFrame(tick)
    }

    const pad2 = (n) => String(n).padStart(2, '0')
    const formatDateTime = (d) => `${d.getFullYear()}-${pad2(d.getMonth()+1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`
    const formatHMS = (sec) => {
      sec = Math.max(0, Math.floor(sec || 0))
      const s = sec % 60; const m = Math.floor(sec/60) % 60; const h = Math.floor(sec/3600)
      return `${pad2(h)}:${pad2(m)}:${pad2(s)}`
    }

    // 将后端返回的各种时间格式统一转为本地时间并格式化
    const toLocalDate = (val) => {
      if (val == null) return null
      // 如果是数字或数字字符串，判断是否为秒级时间戳
      if (typeof val === 'number' || (/^\d+$/.test(String(val)))) {
        let num = Number(val)
        if (num < 1e12) num *= 1000 // 秒转毫秒
        const d = new Date(num)
        return isNaN(d.getTime()) ? null : d
      }
      // 其他字符串（如 GMT 字符串）
      const d = new Date(val)
      return isNaN(d.getTime()) ? null : d
    }

    const formatRecordTime = (r) => {
      const raw = r?.['执行时间']
        ?? r?.created_at ?? r?.create_at ?? r?.create_time ?? r?.created_time
        ?? r?.insert_time ?? r?.insertTime ?? r?.ctime
        ?? r?.createdAt ?? r?.createAt
        ?? r?.time ?? r?.datetime ?? r?.timestamp
      const d = toLocalDate(raw)
      if (!d) return raw != null ? String(raw) : '-'
      // 按数据库一致的 UTC 时间展示
      const fmt = new Intl.DateTimeFormat('zh-CN', {
        timeZone: 'UTC', hour12: false,
        year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', second: '2-digit'
      })
      return fmt.format(d).replace(/\//g, '-')
    }

    const updateClock = () => {
      const now = new Date()
      nowStr.value = formatDateTime(now)
      if (recordingStart.value) {
        const end = isRecording.value ? now : (recordingEnd.value || now)
        const startTxt = formatDateTime(recordingStart.value).split(' ')[1]
        const endTxt = formatDateTime(end).split(' ')[1]
        const elapsed = (end - recordingStart.value) / 1000
        recordRangeText.value = `${startTxt} - ${endTxt} (${formatHMS(elapsed)})`
      } else {
        recordRangeText.value = ''
      }
    }

    const updateResolutionFromVideo = () => {
      const v = videoRef.value
      if (v && v.videoWidth && v.videoHeight) {
        resolution.value = `${v.videoWidth}x${v.videoHeight}`
      }
    }

    // 合成渲染：把视频帧 + 时间文本绘制到 canvas
    const startComposite = () => {
      const v = videoRef.value
      const c = mixCanvas.value
      if (!v || !c) return
      const w = v.videoWidth || v.clientWidth || 1280
      const h = v.videoHeight || v.clientHeight || 720
      c.width = w; c.height = h
      mixCtx = c.getContext('2d')

      const draw = () => {
        if (!mixCtx) return
        // 背景视频
        mixCtx.drawImage(v, 0, 0, w, h)
        // 半透明底条
        mixCtx.fillStyle = 'rgba(0,0,0,0.45)'
        mixCtx.fillRect(8, 8, w * 0.6, 24)
        // 主时间
        mixCtx.fillStyle = '#E6FAFF'
        mixCtx.font = 'bold 14px sans-serif'
        mixCtx.textBaseline = 'middle'
        mixCtx.fillText(nowStr.value, 14, 20)
        // 录制时段
        if (recordRangeText.value) {
          mixCtx.fillStyle = '#AEEBFF'
          mixCtx.font = '12px sans-serif'
          mixCtx.fillText(`| ${recordRangeText.value}`, 14 + mixCtx.measureText(nowStr.value).width + 10, 20)
        }
        compositeRaf = requestAnimationFrame(draw)
      }
      cancelAnimationFrame(compositeRaf)
      draw()
      // 采集 Canvas 流
      canvasStreamRef.value = c.captureStream(30)
    }

    const stopComposite = () => {
      cancelAnimationFrame(compositeRaf)
      compositeRaf = null
      if (canvasStreamRef.value) {
        canvasStreamRef.value.getTracks().forEach(t => t.stop())
        canvasStreamRef.value = null
      }
      mixCtx = null
    }

    const startCamera = async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        alert('当前浏览器不支持摄像头访问，请使用最新的 Chrome/Edge/Firefox。')
        return
      }
      try {
        const constraints = {
          audio: false,
          video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30, max: 60 }, facingMode: 'user' }
        }
        const stream = await navigator.mediaDevices.getUserMedia(constraints)
        streamRef.value = stream
        const v = videoRef.value
        v.srcObject = stream
        await v.play()
        isPlaying.value = true
        const track = stream.getVideoTracks?.()[0]
        deviceLabel.value = track?.label || '默认摄像头'
        v.onloadedmetadata = () => updateResolutionFromVideo()
        lastTime = performance.now(); frameCounter = 0
        if ('requestVideoFrameCallback' in HTMLVideoElement.prototype) {
          const step = () => { updateResolutionFromVideo(); v.requestVideoFrameCallback(step) }
          v.requestVideoFrameCallback(step)
        } else {
          rafId = requestAnimationFrame(tick)
        }
      } catch (err) {
        console.error('打开摄像头失败:', err)
        alert('无法访问摄像头：' + (err.message || err.name))
      }
    }

    const stopCamera = () => {
      const stream = streamRef.value
      if (stream) { stream.getTracks().forEach(t => t.stop()); streamRef.value = null }
      const v = videoRef.value
      if (v) { v.pause(); v.srcObject = null }
      isPlaying.value = false
      cancelAnimationFrame(rafId)
      fps.value = 0
      resolution.value = '—'
    }

    const toggleCamera = () => { isPlaying.value ? stopCamera() : startCamera() }

    // 上传录制视频到后端，返回“可直接访问的绝对URL”，用于直接入库并可点击播放
    const uploadRecordedVideo = async (blob, filename) => {
      const VIDEOS_URL_BASE = ((videosUrlBase?.value) || (import.meta?.env?.VITE_VIDEOS_URL_BASE) || '').replace(/\/$/, '')
      const toAbsoluteUrl = (p) => {
        if (!p) return ''
        if (/^https?:\/\//i.test(p)) return p // 已是绝对URL
        // 优先使用 VITE_VIDEOS_URL_BASE（形如 http://IP:PORT/videos）
        if (p.startsWith('/videos/')) {
          const rel = p.substring('/videos/'.length)
          return VIDEOS_URL_BASE
            ? `${VIDEOS_URL_BASE}/${rel}`
            : `${API_BASE}${p}`
        }
        if (p.startsWith('/')) return `${API_BASE}${p}`
        // p 不是以 / 开头的纯文件名或相对路径
        return VIDEOS_URL_BASE
          ? `${VIDEOS_URL_BASE}/${p.replace(/^\/+/, '')}`
          : `${API_BASE}/${p.replace(/^\/+/, '')}`
      }
      try {
        const json = await uploadVideo(blob, filename)
        const raw = json?.data?.path || json?.path || json?.data?.url || json?.url || json?.data?.video_path || json?.video_path
        if (!raw) throw new Error('后端未返回保存路径')
        const absUrl = toAbsoluteUrl(raw)
        if (!/^https?:\/\//i.test(absUrl)) throw new Error('无法构造绝对URL，请检查 API_BASE 或上传返回值/VITE_VIDEOS_URL_BASE')
        return absUrl
      } catch (e) {
        console.warn('上传失败，改为手动输入路径(URL): ', e)
        const VIDEOS_URL_BASE = (import.meta?.env?.VITE_VIDEOS_URL_BASE ?? '').replace(/\/$/, '')
        const fallbackBase = VIDEOS_URL_BASE || `${API_BASE}/videos`
        const manual = prompt('请输入该视频在服务器上的“绝对URL”，用于入库（例：http://服务器IP:端口/videos/xxx.mp4）：', `${fallbackBase}/${filename}`)
        if (!manual) throw e
        return manual
      }
    }

    // 调用 example_info/add 入库
    const addExampleInfo = async (absPath) => {
      const body = {
        '情绪状态': currentEmotion.value,
        emotion_state: currentEmotion.value,
        video_path: absPath,
        '置信度': currentConfidence.value,
        confidence: currentConfidence.value
      }
      const json = await exampleInfo.add(body)
      alert(json?.message || 'example_info数据添加成功')
      refreshRecords()
    }

    // 录制到本地 WebM，同时自动在右侧回放与入库
    const startRecord = () => {
      if (isRecording.value) { alert('已经在录制中'); return }
      if (!streamRef.value) { alert('请先开启摄像头'); return }
      // 启动合成
      startComposite()
      const stream = canvasStreamRef.value || streamRef.value
      // 选择最优可用的录制格式（优先 MP4/H.264，其次 WebM/VP8/VP9）
      const picked = pickMime()
      chosenMime = picked.mime
      chosenExt = picked.ext
      try {
        mediaRecorder.value = new MediaRecorder(stream, { mimeType: chosenMime })
      } catch (e1) {
        // 降级到 VP8
        try {
          mediaRecorder.value = new MediaRecorder(stream, { mimeType: 'video/webm;codecs=vp8' })
          chosenMime = 'video/webm;codecs=vp8'
          chosenExt = 'webm'
        } catch (e2) {
          // 最后保底
          mediaRecorder.value = new MediaRecorder(stream)
          chosenMime = 'video/webm'
          chosenExt = 'webm'
        }
      }
      recordChunks.value = []
      recordingStart.value = new Date(); recordingEnd.value = null; updateClock()
      mediaRecorder.value.ondataavailable = (e) => { if (e.data && e.data.size > 0) recordChunks.value.push(e.data) }
      mediaRecorder.value.onstop = async () => {
        try {
          stopComposite()
          recordingEnd.value = new Date(); updateClock()
          const blob = new Blob(recordChunks.value, { type: chosenMime })
          const filename = `record_${Date.now()}.${chosenExt}`
          const url = URL.createObjectURL(blob)
          // 预览到右侧
          setPlaybackUrl(url, filename)
          // 入库：先上传拿绝对路径，再调用 add
          const absPath = await uploadRecordedVideo(blob, filename)
          await addExampleInfo(absPath)
          // 同步触发下载（可选）
          const a = document.createElement('a'); a.href = url; a.download = filename; a.click()
        } catch (e) {
          alert('保存/入库失败：' + (e.message || e))
        }
      }
      mediaRecorder.value.start()
      isRecording.value = true
    }

    const stopRecord = () => {
      if (!isRecording.value || !mediaRecorder.value) { alert('当前未在录制'); return }
      mediaRecorder.value.stop()
      isRecording.value = false
      recordingEnd.value = new Date(); updateClock()
    }

    // 回放相关逻辑
    const setPlaybackUrl = (url, name = '') => {
      // 释放旧URL
      if (playbackUrl.value && playbackUrl.value.startsWith('blob:')) URL.revokeObjectURL(playbackUrl.value)
      playbackUrl.value = url
      playbackName.value = name
      const pv = playbackRef.value
      if (pv) {
        pv.src = url
        pv.onloadedmetadata = () => {
          playbackResolution.value = `${pv.videoWidth || 0}x${pv.videoHeight || 0}`
          pv.playbackRate = playbackSpeed.value
          playbackTimeText.value = `${formatHMS(pv.currentTime)} / ${formatHMS(pv.duration)}`
        }
        pv.play().catch(() => {})
      }
    }

    const onPlaybackTimeUpdate = () => {
      const pv = playbackRef.value
      if (!pv) return
      playbackTimeText.value = `${formatHMS(pv.currentTime)} / ${formatHMS(pv.duration)}`
    }

    const pickFile = () => fileInput.value?.click()
    const onFilePicked = (e) => {
      const file = e.target.files?.[0]
      if (!file) return
      const url = URL.createObjectURL(file)
      setPlaybackUrl(url, file.name)
      e.target.value = ''
    }

    const togglePlayback = () => {
      const pv = playbackRef.value
      if (!pv) return
      if (pv.paused) pv.play(); else pv.pause()
      playbackPlaying.value = !pv.paused
    }

    const clearPlayback = () => {
      const pv = playbackRef.value
      if (pv) { pv.pause(); pv.removeAttribute('src'); pv.load() }
      if (playbackUrl.value && playbackUrl.value.startsWith('blob:')) URL.revokeObjectURL(playbackUrl.value)
      playbackUrl.value = ''
      playbackName.value = ''
      playbackResolution.value = '—'
      playbackTimeText.value = '00:00:00 / 00:00:00'
      playbackPlaying.value = false
    }

    const applyPlaybackSpeed = () => {
      const pv = playbackRef.value
      if (pv) pv.playbackRate = playbackSpeed.value
    }

    onMounted(() => {
      updateClock()
      clockTimer = setInterval(updateClock, 1000)
      fetchRecords()
      // 监听来自中心列表的播放/分析指令
      const onOpen = (e) => { try { openRecord(e.detail) } catch(_){} }
      const onAnalyze = (e) => { try { analyzeRecord(e.detail) } catch(_){} }
      window.addEventListener('open-record', onOpen)
      window.addEventListener('analyze-record', onAnalyze)
      // 存起来便于卸载
      window.__videoStreamHandlers = { onOpen, onAnalyze }
    })
    onUnmounted(() => {
      clearInterval(clockTimer)
      stopComposite()
      clearPlayback(); stopRecord(); stopCamera()
      // 卸载全局事件
      const h = window.__videoStreamHandlers
      if (h) {
        window.removeEventListener('open-record', h.onOpen)
        window.removeEventListener('analyze-record', h.onAnalyze)
        delete window.__videoStreamHandlers
      }
    })

    return {
      // refs / state
      videoRef, isPlaying, isRecording, resolution, fps, deviceLabel, showScan,
      nowStr, recordRangeText, recordingStart,
      playbackRef, playbackUrl, playbackName, playbackPlaying, playbackSpeed, playbackResolution, playbackTimeText,
      fileInput, mixCanvas, videosUrlBase, localVideosDirBase,
      // 记录列表 & 查询条件
      records, recordsLoading, page, pageSize, hasMore,
      condId, condEmotion, timeStart, timeEnd,
      totalCount,
      // actions
      toggleCamera, startRecord, stopRecord,
      pickFile, onFilePicked, openSetVideosUrlBase, openSetVideosDirBase, togglePlayback, clearPlayback, applyPlaybackSpeed,
      onPlaybackTimeUpdate,
      refreshRecords, nextPage, prevPage, openRecord, analyzeRecord,
      doCondQuery, doTimeQuery, resetQuery,
      formatRecordTime
    }
  }
}
</script>

<style scoped>
.video-stream-container { 
  display: flex; 
  flex-direction: column; 
  height: 100%; 
  padding: 20px; 
  gap: 15px;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .video-stream-container {
    padding: 15px;
    gap: 12px;
  }
}

@media (max-width: 768px) {
  .video-stream-container {
    padding: 10px;
    gap: 10px;
  }
}

.card-header { display: flex; justify-content: space-between; align-items: center; padding-bottom: 15px; border-bottom: 1px solid var(--border-color); flex-wrap: wrap; gap: 10px; }

@media (max-width: 768px) {
  .card-header {
    padding-bottom: 10px;
    gap: 8px;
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
.header-controls { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }

@media (max-width: 768px) {
  .header-controls {
    gap: 6px;
    width: 100%;
  }
}

.control-btn { padding: 6px 12px; background: transparent; border: 1px solid var(--border-color); border-radius: 4px; color: var(--text-secondary); font-size: 11px; cursor: pointer; transition: all 0.3s ease; display: flex; align-items: center; gap: 6px; text-transform: uppercase; letter-spacing: 0.5px; white-space: nowrap; }

@media (max-width: 768px) {
  .control-btn {
    padding: 4px 8px;
    font-size: 10px;
    gap: 4px;
  }
}

@media (max-width: 480px) {
  .control-btn {
    padding: 3px 6px;
    font-size: 9px;
  }
}

.control-btn:hover { border-color: var(--primary-color); color: var(--primary-color); }
.control-btn.active { border-color: var(--success-color); color: var(--success-color); }
.control-btn[disabled] { opacity: .5; cursor: not-allowed; }
.control-btn .dot { display: inline-block; width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: pulse 1s ease-in-out infinite; }

.control-select { padding: 6px 8px; border: 1px solid var(--border-color); border-radius: 4px; background: transparent; color: var(--text-secondary); font-size: 11px; }

@media (max-width: 768px) {
  .control-select {
    padding: 4px 6px;
    font-size: 10px;
  }
}

.divider { width: 1px; height: 20px; background: var(--border-color); margin: 0 2px; }

@media (max-width: 768px) {
  .divider {
    height: 16px;
    margin: 0 1px;
  }
}

.hidden-input { display: none; }

.control-input { padding: 6px 8px; border: 1px solid var(--border-color); border-radius: 4px; background: transparent; color: var(--text-secondary); font-size: 11px; width: 90px; }

@media (max-width: 768px) {
  .control-input {
    padding: 4px 6px;
    font-size: 10px;
    width: 70px;
  }
}

.control-input.long { width: 190px; }

@media (max-width: 768px) {
  .control-input.long {
    width: 120px;
  }
}

@media (max-width: 480px) {
  .control-input.long {
    width: 100%;
  }
}

/* 双屏布局 */
.video-split { 
  flex: 1; 
  display: grid; 
  grid-template-columns: 1fr 1fr; 
  gap: 12px; 
  min-height: 0;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .video-split {
    grid-template-columns: 1fr;
    gap: 10px;
  }
}

@media (max-width: 768px) {
  .video-split {
    gap: 8px;
  }
}

.panel { 
  display: flex; 
  flex-direction: column; 
  background: rgba(0,0,0,.3); 
  border: 1px solid var(--border-color); 
  border-radius: 6px; 
  overflow: hidden;
  min-height: 0;
  flex: 1;
  position: relative;
  z-index: 0;
}
.panel-header { display: flex; align-items: flex-start; justify-content: space-between; padding: 8px 12px; border-bottom: 1px solid var(--border-color); flex-wrap: wrap; gap: 6px; }

/* 让记录控件独占一行，避免和“存储数据”徽章挤在一排 */
.panel-header > .records-controls { flex: 1 1 100%; }
.panel-header > .badge { flex: 0 0 auto; margin-right: 6px; }

@media (max-width: 768px) {
  .panel-header {
    padding: 6px 8px;
    gap: 4px;
  }
}

.badge { font-size: 10px; padding: 2px 6px; border-radius: 10px; font-weight: bold; letter-spacing: .5px; }

@media (max-width: 768px) {
  .badge {
    font-size: 9px;
    padding: 2px 4px;
  }
}

.badge.live { background: rgba(255, 82, 82, .15); color: #ff5252; border: 1px solid rgba(255,82,82,.4); }
.badge.live.on { box-shadow: 0 0 10px rgba(255,82,82,.4); }
.badge.playback { background: rgba(0,212,255,.15); color: var(--primary-color); border: 1px solid rgba(0,212,255,.4); }
.panel-sub { font-size: 11px; color: var(--text-secondary); }

@media (max-width: 768px) {
  .panel-sub {
    font-size: 10px;
  }
}

.video-area { 
  flex: 1; 
  display: flex; 
  align-items: center; 
  justify-content: center; 
  background: rgba(0, 0, 0, 0.2); 
  position: relative; 
  min-height: 300px;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .video-area {
    min-height: 250px;
  }
}

@media (max-width: 768px) {
  .video-area {
    min-height: 220px;
  }
}

@media (max-width: 480px) {
  .video-area {
    min-height: 180px;
  }
}

.video-placeholder { 
  width: 100%; 
  height: 100%; 
  position: relative; 
  background: linear-gradient(135deg, rgba(0, 0, 0, 0.3), rgba(0, 20, 40, 0.3)); 
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.video-el { 
  width: 100%; 
  height: 100%; 
  object-fit: cover; 
  display: block;
  position: relative;
  z-index: 1;
}

/* 录制合成的隐藏画布 */
.mix-canvas { 
  display: none !important;
  position: absolute;
  width: 0;
  height: 0;
  pointer-events: none;
}

.video-overlay { 
  position: absolute; 
  inset: 0; 
  pointer-events: none; 
  z-index: 10;
  display: flex;
  flex-direction: column;
}

.time-banner { 
  position: absolute; 
  top: 8px; 
  left: 10px; 
  display: inline-flex; 
  align-items: center; 
  gap: 8px; 
  padding: 4px 8px; 
  font-size: 11px; 
  color: #e6faff; 
  border-radius: 4px; 
  background: rgba(0, 0, 0, 0.42); 
  border: 1px solid rgba(0, 212, 255, 0.45); 
  backdrop-filter: blur(2px); 
  z-index: 11;
  pointer-events: auto;
}

.time-banner.playback { left: 10px; top: 10px; }

.scan-line { 
  position: absolute; 
  top: 0; 
  left: 0; 
  width: 100%; 
  height: 2px; 
  background: linear-gradient(90deg, transparent, rgba(0, 212, 255, 0.5), transparent); 
  animation: scan 3s linear infinite;
  z-index: 5;
}

.corner { 
  position: absolute; 
  width: 20px; 
  height: 20px; 
  border: 2px solid var(--primary-color); 
  opacity: 0.5;
  z-index: 5;
}

.corner-tl { top: 10px; left: 10px; border-right: none; border-bottom: none; }
.corner-tr { top: 10px; right: 10px; border-left: none; border-bottom: none; }
.corner-bl { bottom: 10px; left: 10px; border-right: none; border-top: none; }
.corner-br { bottom: 10px; right: 10px; border-left: none; border-top: none; }

.video-info { 
  position: absolute; 
  bottom: 10px; 
  right: 10px; 
  display: flex; 
  gap: 8px; 
  flex-wrap: wrap; 
  justify-content: flex-end; 
  z-index: 11;
  pointer-events: auto;
}
.info-badge { padding: 4px 8px; background: rgba(0, 212, 255, 0.2); border: 1px solid var(--primary-color); border-radius: 3px; font-size: 10px; color: var(--primary-color); font-weight: bold; text-transform: uppercase; }

/* 存储数据列表 */
.records-panel { 
  background: rgba(0,0,0,.3); 
  border: 1px solid var(--border-color); 
  border-radius: 6px; 
  overflow: hidden;
  flex-shrink: 0;
}
.records-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  row-gap: 8px;
  flex-wrap: wrap;
  width: 100%;
  padding: 8px 10px;
  background: linear-gradient(180deg, rgba(0, 20, 40, 0.35), rgba(0, 10, 20, 0.25));
  border: 1px solid rgba(0, 212, 255, 0.25);
  border-radius: 10px;
  box-shadow: 0 10px 24px rgba(0,0,0,0.25), inset 0 0 20px rgba(0, 212, 255, 0.05);
}

.records-controls > * { flex: 0 0 auto; }

@media (max-width: 768px) {
  .records-controls {
    padding: 6px 8px;
    gap: 6px;
  }
}

.records-controls .control-select,
.records-controls .control-input,
.records-controls .control-btn {
  height: 32px;
  border-radius: 8px;
  border: 1px solid rgba(0, 212, 255, 0.25);
  background: rgba(0, 0, 0, 0.25);
  color: var(--text-secondary);
  transition: all .2s ease;
}

@media (max-width: 768px) {
  .records-controls .control-select,
  .records-controls .control-input,
  .records-controls .control-btn {
    height: 28px;
    font-size: 10px;
  }
}

.records-controls .control-input {
  padding: 6px 10px;
  width: 140px;
}

@media (max-width: 768px) {
  .records-controls .control-input {
    padding: 4px 8px;
    width: 100px;
  }
}

.records-controls .control-input.long { width: 220px; }

@media (max-width: 768px) {
  .records-controls .control-input.long {
    width: 140px;
  }
}

@media (max-width: 480px) {
  .records-controls .control-input.long {
    width: 100%;
  }
}

.records-controls .control-input::placeholder { color: rgba(200,230,255,0.55); }

.records-controls .control-select { padding: 6px 8px; }

.records-controls .control-btn {
  padding: 0 10px;
  color: #9bdcff;
  border-color: rgba(0, 212, 255, 0.35);
  background: linear-gradient(180deg, rgba(0,0,0,0.15), rgba(0,0,0,0.25));
}

@media (max-width: 768px) {
  .records-controls .control-btn {
    padding: 0 6px;
  }
}

.records-controls .control-btn:hover {
  color: var(--primary-color);
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(0,212,255,0.12) inset;
}

.records-controls .control-input:focus,
.records-controls .control-select:focus {
  outline: none;
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(0,212,255,0.12);
  color: #e6faff;
}

.records-controls .divider { height: 22px; width: 1px; background: rgba(0, 212, 255, 0.2); margin: 0 4px; }

@media (max-width: 768px) {
  .records-controls .divider {
    height: 18px;
    margin: 0 2px;
  }
}

.ctl-label { font-size: 11px; color: var(--text-secondary); }

@media (max-width: 768px) {
  .ctl-label {
    font-size: 10px;
  }
}

.records-table { 
  padding: 8px 12px 12px; 
  overflow: auto;
  max-height: 150px;
  flex: 1;
}

@media (max-width: 768px) {
  .records-table {
    padding: 6px 8px 8px;
    max-height: 120px;
  }
}

.thead, .row { display: grid; grid-template-columns: 160px 120px 100px 1fr 120px; gap: 10px; align-items: center; }

@media (max-width: 1024px) {
  .thead, .row {
    grid-template-columns: 120px 100px 80px 1fr 90px;
  }
}

@media (max-width: 768px) {
  .thead, .row {
    grid-template-columns: 100px 80px 70px 1fr 70px;
    gap: 6px;
    font-size: 11px;
  }
}

@media (max-width: 480px) {
  .thead, .row {
    grid-template-columns: 80px 70px 60px 1fr 60px;
    gap: 4px;
    font-size: 10px;
  }
}

.thead { font-size: 12px; color: var(--text-secondary); padding: 6px 0; border-bottom: 1px solid var(--border-color); }

@media (max-width: 768px) {
  .thead {
    font-size: 11px;
    padding: 4px 0;
  }
}

.tbody .row { padding: 8px 0; border-bottom: 1px dashed rgba(0,212,255,.1); }

@media (max-width: 768px) {
  .tbody .row {
    padding: 6px 0;
  }
}

.path { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #9bdcff; }
.center { text-align: center; }
.empty { padding: 16px; color: var(--text-secondary); }

@media (max-width: 768px) {
  .empty {
    padding: 12px;
  }
}

.pager { display: flex; justify-content: flex-end; gap: 10px; align-items: center; padding-top: 10px; flex-wrap: wrap; }

@media (max-width: 768px) {
  .pager {
    gap: 6px;
    padding-top: 8px;
    font-size: 11px;
  }
}

.mini-btn { padding: 4px 8px; font-size: 11px; background: transparent; color: var(--text-secondary); border: 1px solid var(--border-color); border-radius: 4px; cursor: pointer; white-space: nowrap; }

@media (max-width: 768px) {
  .mini-btn {
    padding: 3px 6px;
    font-size: 10px;
  }
}

.mini-btn:hover { color: var(--primary-color); border-color: var(--primary-color); }

/* 统计栏 */
.stats-container { 
  display: grid; 
  grid-template-columns: repeat(4, 1fr); 
  gap: 10px; 
  padding-top: 10px; 
  border-top: 1px solid var(--border-color);
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .stats-container {
    grid-template-columns: repeat(2, 1fr);
    gap: 6px;
    padding-top: 8px;
  }
}

@media (max-width: 480px) {
  .stats-container {
    grid-template-columns: 1fr;
    gap: 4px;
  }
}

.stat-item { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 8px; background: rgba(0, 212, 255, 0.05); border-radius: 4px; border: 1px solid rgba(0, 212, 255, 0.1); }

@media (max-width: 768px) {
  .stat-item {
    padding: 6px;
    gap: 2px;
  }
}

.stat-label { font-size: 10px; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px; }

@media (max-width: 768px) {
  .stat-label {
    font-size: 9px;
  }
}

.stat-value { font-size: 14px; font-weight: bold; color: var(--primary-color); font-family: 'Courier New', monospace; }

@media (max-width: 768px) {
  .stat-value {
    font-size: 12px;
  }
}

@keyframes scan { from { transform: translateY(0); } to { transform: translateY(100%); } }
@keyframes pulse { 0%, 100% { transform: scale(1); opacity: .7 } 50% { transform: scale(1.3); opacity: 1 } }
</style>
