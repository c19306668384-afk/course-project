<template>
  <div class="records-panel">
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
            <button class="mini-btn" @click="emitPlay(r)">播放</button>
            <button class="mini-btn" @click="emitAnalyze(r)">分析</button>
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
</template>

<script>
import { ref, onMounted } from 'vue'
import { exampleInfo } from '../services/exampleInfo'

export default {
  name: 'RecordsList',
  setup() {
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

    const pad2 = (n) => String(n).padStart(2, '0')
    const formatDateTime = (d) => `${d.getFullYear()}-${pad2(d.getMonth()+1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`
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
    const formatRecordTime = (r) => {
      const raw = r?.['执行时间']
        ?? r?.execute_time
        ?? r?.created_at ?? r?.create_at ?? r?.create_time ?? r?.created_time
        ?? r?.insert_time ?? r?.insertTime ?? r?.ctime
        ?? r?.createdAt ?? r?.createAt
        ?? r?.time ?? r?.datetime ?? r?.timestamp
      const d = toLocalDate(raw)
      if (!d) return raw != null ? String(raw) : '-'
      return formatDateTime(d)
    }

    const emitPlay = (r) => {
      window.dispatchEvent(new CustomEvent('open-record', { detail: r }))
    }
    const emitAnalyze = (r) => {
      window.dispatchEvent(new CustomEvent('analyze-record', { detail: r }))
    }

    onMounted(() => {
      fetchRecords()
    })

    return {
      // state
      records, allRecords, totalCount, recordsLoading, page, pageSize, hasMore,
      condId, condEmotion, timeStart, timeEnd,
      // actions
      refreshRecords, nextPage, prevPage,
      doCondQuery, doTimeQuery, resetQuery,
      formatRecordTime,
      emitPlay, emitAnalyze
    }
  }
}
</script>

<style scoped>
.records-panel { 
  background: rgba(0,0,0,.3); 
  border: 1px solid var(--border-color); 
  border-radius: 6px; 
  overflow: hidden;
  display: flex;
  flex-direction: column;
  height: 100%;
}
.panel-header { display: flex; align-items: flex-start; justify-content: space-between; padding: 8px 12px; border-bottom: 1px solid var(--border-color); flex-wrap: wrap; gap: 6px; }
.panel-header > .records-controls { flex: 1 1 100%; }
.panel-header > .badge { flex: 0 0 auto; margin-right: 6px; }
.badge { font-size: 10px; padding: 2px 6px; border-radius: 10px; font-weight: bold; letter-spacing: .5px; }
.badge.playback { background: rgba(0,212,255,.15); color: var(--primary-color); border: 1px solid rgba(0,212,255,.4); }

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
.records-controls .control-select,
.records-controls .control-input,
.records-controls .control-btn {
  height: 32px;
  border-radius: 8px;
  border: 1px solid rgba(0, 212, 255, 0.25);
  background: rgba(0, 0, 0, 0.25);
  color: var(--text-secondary);
}
.records-controls .control-input { padding: 6px 10px; width: 140px; }
.records-controls .control-input.long { width: 220px; }
.records-controls .control-input::placeholder { color: rgba(200,230,255,0.55); }
.records-controls .control-select { padding: 6px 8px; }
.records-controls .control-btn { padding: 0 10px; color: #9bdcff; border-color: rgba(0, 212, 255, 0.35); background: linear-gradient(180deg, rgba(0,0,0,0.15), rgba(0,0,0,0.25)); }
.records-controls .divider { height: 22px; width: 1px; background: rgba(0, 212, 255, 0.2); margin: 0 4px; }
.ctl-label { font-size: 11px; color: var(--text-secondary); }

.records-table { 
  padding: 8px 12px 12px; 
  overflow: auto;
  flex: 1;
}
.thead, .row { display: grid; grid-template-columns: 160px 120px 100px 1fr 120px; gap: 10px; align-items: center; }
.thead { font-size: 12px; color: var(--text-secondary); padding: 6px 0; border-bottom: 1px solid var(--border-color); }
.tbody .row { padding: 8px 0; border-bottom: 1px dashed rgba(0,212,255,.1); }
.path { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #9bdcff; }
.center { text-align: center; }
.empty { padding: 16px; color: var(--text-secondary); }
.pager { display: flex; justify-content: flex-end; gap: 10px; align-items: center; padding-top: 10px; flex-wrap: wrap; }
.mini-btn { padding: 4px 8px; font-size: 11px; background: transparent; color: var(--text-secondary); border: 1px solid var(--border-color); border-radius: 4px; cursor: pointer; white-space: nowrap; }
.mini-btn:hover { color: var(--primary-color); border-color: var(--primary-color); }
</style>

