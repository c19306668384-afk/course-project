import { request } from './http'

export const exampleInfo = {
  // 全量查询
  fullQuery() {
    return request('/api/example_info/full_query', { method: 'POST', json: {} })
  },
  // 条件查询：{ id?, "情绪状态"? }
  query(payload) {
    return request('/api/example_info/query', { method: 'POST', json: payload })
  },
  // 时间段查询：{ start_time, end_time }
  timeQuery(payload) {
    return request('/api/example_info/time_query', { method: 'POST', json: payload })
  },
  // 添加一条记录：{ "情绪状态", video_path, "置信度" }
  add(payload) {
    return request('/api/example_info/add', { method: 'POST', json: payload })
  },
  // 人脸情绪分析：{ video_path }
  ai(payload) {
    return request('/api/example_info/ai', { method: 'POST', json: payload })
  }
}

