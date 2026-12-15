import { request } from './http'

export async function uploadVideo(fileOrBlob, filename) {
  const fd = new FormData()
  fd.append('file', fileOrBlob, filename)
  // 不要设置 Content-Type，浏览器会自动设置 multipart 边界
  return request('/api/upload_video', { method: 'POST', body: fd })
}

