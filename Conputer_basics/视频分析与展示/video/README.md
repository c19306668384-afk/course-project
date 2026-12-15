# 智能视频分析与展示系统（前端）

本项目是一个“前端可视化大屏 + 实时/回放视频 + 情绪与专注力分析”的展示系统。采用前后端解耦设计，所有后端接口通过服务层统一封装；后端地址可通过环境变量一处配置，便于迁移与部署。

> 适合零基础同学，本文档从安装、启动、使用到二次开发、上线部署，手把手说明。

---

## 功能综述

- 实时视频
  - 开启/停止摄像头
  - 录制 WebM 视频：停止录制后自动右侧回放、自动上传（需后端提供 /api/upload_video）并自动入库（/api/example_info/add）
  - 叠加信息：分辨率、FPS、REC 状态；视频上显示当前时间与录制区间
- 回放视频
  - 播放本地选择的文件或点击“存储数据”列表中的“播放”
  - 播放/暂停、播放速度（0.5x/1x/1.5x/2x）、清空播放
- 存储数据列表
  - 全量查询（/api/example_info/full_query）
  - 条件查询（ID、情绪状态；/api/example_info/query）
  - 时间段查询（开始/结束时间；/api/example_info/time_query）
  - 支持分页与刷新；点击“播放”在右侧回放
  - 列表“执行时间”与数据库一致，按 UTC 显示
- 情绪折线图
  - 数据来自 full_query 的“执行时间 + 置信度”，纵轴=置信度（%），横轴=UTC 时间
  - 点数超过窗口时自动轮播；悬浮提示（时间 | 置信度%）；点击画布可暂停/继续
  - 显示“主要情绪”（取最新一条）
- 专注力分析
  - 仪表盘 + 时间线（前端模拟数据，已做边界安全处理）
- 登录页（示例）
  - 已接注册/改密/注销示例接口（可迁移到服务层）

---

## 快速开始

### 环境要求
- Node.js 16+
- npm / pnpm / yarn（任选其一）
- 现代浏览器（建议 Chrome/Edge 最新）

### 安装与启动
```bash
# 进入前端目录
cd video

# 安装依赖（任选其一）
npm i
# pnpm i
# yarn

# 启动开发服务
npm run dev
# 浏览器访问控制台提示的地址（如 http://localhost:5173/ ）

# 生产构建
npm run build
# 构建产物在 dist/
```

### 配置后端地址
在 `video` 根目录新建 `.env` 或 `.env.local`：
```env
VITE_API_BASE=http://127.0.0.1:5000
```
不配置时默认使用 `http://127.0.0.1:5000`。

---

## 项目结构

> 仅列出与本项目相关的主要文件/目录，方便你快速定位。

```
video/
├─ README.md                # 本说明文档
├─ package.json             # 项目脚本与依赖
├─ .env(.local)            # 可选：后端基址配置 VITE_API_BASE
├─ public/                  # 静态资源
├─ src/
│  ├─ App.vue
│  ├─ main.*                # Vite 入口（若存在）
│  ├─ components/
│  │  ├─ Dashboard.vue          # 总览面板布局（左：视频 / 中：毫米波 / 右上：情绪 / 右下：专注力）
│  │  ├─ VideoStream.vue        # 实时/回放、录制、上传入库，底部“存储数据”查询列表
│  │  ├─ EmotionData.vue        # 情绪折线图（Y=置信度，X=UTC 时间；轮播与悬浮提示）
│  │  ├─ FocusData.vue          # 专注力分析（仪表盘 + 时间线）
│  │  ├─ MillimeterWaveData.vue # 毫米波数据（按需接入）
│  │  └─ Login.vue              # 登录页（注册/改密/注销示例）
│  ├─ services/             # 前端服务层（统一接口封装，彻底解耦 fetch 与组件）
│  │  ├─ http.js                # request(path, { method, json, body, timeout })；读取 VITE_API_BASE
│  │  ├─ exampleInfo.js         # fullQuery/query/timeQuery/add 等接口
│  │  └─ upload.js              # uploadVideo(fileOrBlob, filename)
│  └─ utils/
│     └─ time.js               # toLocalDate/formatUTCDateTime/formatHMS 等通用时间工具
└─ vite.* / tsconfig.* / ...   # Vite 或 TS 配置（若存在）
```

---

## 使用指南（一步一步）

### 1）连接后端
- 确保你的后端服务启动并开放以下接口（方法为 POST，支持 OPTIONS 预检）
  - `/api/example_info/full_query`
  - `/api/example_info/query`
  - `/api/example_info/time_query`
  - `/api/example_info/add`
  - `/api/upload_video`
- 在前端 `.env` 写入后端基址：`VITE_API_BASE=http://127.0.0.1:5000`
- 开启 CORS（开发阶段可允许 `http://localhost:*` 或 `*`）

### 2）实时视频与录制
- 打开页面 → 左侧“实时视频流”卡片 → 点击“开启摄像头”（浏览器会询问授权）
- 点击“开始录制”，再次点击“停止录制”
  - 停止后：右侧立即回放；前端尝试调用 `/api/upload_video` 上传到后端；随后调用 `/api/example_info/add` 入库
  - 同时会触发浏览器下载生成的 WebM 文件（可选）

### 3）回放
- 右侧“回放屏”卡片
  - “打开录像”选择本地文件直接预览
  - 也可以去底部列表点击“播放”载入该条视频
  - 支持播放/暂停、速度切换、清除播放

### 4）存储数据查询
- 工具条支持：
  - 刷新、每页条数、条件查询（ID/情绪）、时间段查询（开始/结束）与重置
- 列表点击“播放”在右侧播放
- 执行时间按“数据库 UTC 时间”显示（与数据表一致）

### 5）情绪折线图
- 右上卡片“情绪分析”
  - 每 8 秒从 full_query 拉取数据，使用“执行时间 + 置信度”绘制
  - 点多时自动轮播；鼠标悬浮显示“时间 | 置信度%”；点击画布可暂停/继续
  - Y 轴=置信度（0–100%），X 轴=时间（UTC），轴标题已标注

---

## 服务层与接口（解耦说明）

### 统一请求
- `src/services/http.js`
```js
export const API_BASE = (import.meta?.env?.VITE_API_BASE ?? 'http://127.0.0.1:5000').replace(/\/$/, '')
export async function request(path, { method='GET', json, body, headers={}, timeout=15000 }={}) {
  // 封装 fetch，自动 JSON、超时与错误抛出
}
```

### 业务接口
- `src/services/exampleInfo.js`
```js
exampleInfo.fullQuery()     // POST /api/example_info/full_query
exampleInfo.query(payload)  // POST /api/example_info/query
exampleInfo.timeQuery(body) // POST /api/example_info/time_query
exampleInfo.add(body)       // POST /api/example_info/add
```

- `src/services/upload.js`
```js
uploadVideo(fileOrBlob, filename) // POST /api/upload_video (FormData)
```

> 组件只 import 这些服务方法，不直接写 fetch，从而做到“后端地址一处配置、接口易于替换、便于mock”。

---

## 后端对接要点

1. 接口方法统一使用 POST（包括 full_query）
2. 允许 CORS 与 OPTIONS（预检）
3. 视频访问建议：将后端存储目录映射为 `/videos` 静态路由，前端直接以 `http(s)://server/videos/xxx.webm` 访问
4. 数据库时间是 UTC，前端列表与折线图都按 UTC 格式显示（保持一致）。若要显示本地时间可自行修改对应格式化函数。

---

## 常见问题（FAQ）

- 405 METHOD NOT ALLOWED？
  - 后端对应路由未允许 POST 或未处理预检 OPTIONS。请在后端开放方法并配置 CORS。
- 摄像头打不开？
  - 确保浏览器允许摄像头访问；尽量使用 HTTPS 或 localhost。
- 录像回放不了？
  - `video_path` 建议使用可访问 URL（如 `/videos/xxx.webm`）。浏览器无法直接访问本机盘符 `C:\...`。
- 折线图看不到/太小？
  - 卡片有最小高度。若仍看不到，可调高 `.emotion-chart` 高度或父容器高度。

---

## 二次开发建议

- 统一样式
  - 查询工具条样式在 `VideoStream.vue` 的 `.records-controls` 内，可调整边框、圆角、渐变、hover/focus 效果
- 折线图调整
  - `EmotionData.vue` 顶部：`maxPoints`（显示窗口点数）、`carouselStepFrames`（轮播速度）
  - `fmtTime` 可改为 `MM-dd HH:mm` 或仅 `HH:mm`
- 接口扩展
  - 在 `src/services/` 新增模块与方法，组件里直接 `import` 调用
- 生产部署
  - 前端：`npm run build` 后将 `dist/` 放到任意静态服务器
  - 后端：提供上述接口与 `/videos` 静态映射；配置 CORS；将前端 `VITE_API_BASE` 指向后端域名

---

## 关键文件速览

- `src/components/VideoStream.vue`
  - 摄像头开启/停止、录制/停止、右侧回放
  - 上传 `/api/upload_video` → 返回路径后 `/api/example_info/add`
  - 列表查询：`full_query` / `query` / `time_query`
  - 美化的查询工具条（输入/下拉/按钮统一样式）
- `src/components/EmotionData.vue`
  - 折线图（UTC 时间轴、置信度、轮播、悬浮提示、暂停）
- `src/components/FocusData.vue`
  - 仪表盘与时间线，前端模拟数据，画布安全兜底
- `src/services/*`
  - http.js：统一请求
  - exampleInfo.js：示例信息相关接口
  - upload.js：上传视频
- `src/utils/time.js`
  - 时间解析/格式化工具

---

## 结语

至此，你已经可以：
- 启动前端 → 连接后端 → 开启摄像头/录制/回放/上传入库
- 在底部列表进行“全量/条件/时间段”查询并播放
- 在右上折线图查看置信度随时间变化（UTC）

如果你需要：
- 让折线图按“时间段查询”绘制
- 接入更多后端接口
- 替换样式主题/适配大屏尺寸

欢迎继续提需求，我可以一次性帮你接好并更新文档。