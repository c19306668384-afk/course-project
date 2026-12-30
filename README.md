# course-project

> 课程资料归档仓库。按课程分文件夹存放，每个文件夹对应一门课程，保留课件、实验代码、作业、项目文档与汇报材料。

**作者**：陈丽婷｜学生 · 产品经理方向
**在线作品集**：https://chenliting-portfolio.app.workbuddy.host/?sharecode=L57DNC6WJH
**配套仓库**：[personal-project](https://github.com/c19306668384-afk/personal-project)

**能力标签**：`用户研究` `竞品分析` `产品定义` `Vue 3` `Spring Boot` `STM32` `CAN 通信` `FreeRTOS` `ROS` `SLAM` `MoveIt` `PID` `MPC` `LabVIEW` `LMS 自适应滤波` `SolidWorks` `Python` `Git LFS`

## 目录

- [课程总览](#课程总览)
- [仓库结构](#仓库结构)
- [课程详情](#课程详情)
- [使用说明](#使用说明)
- [相关链接](#相关链接)

---

## 课程总览

| 文件夹 | 课程 | 核心内容 |
|---|---|---|
| `Conputer_basics/` | 计算机基础 | 智脸通 · 会议室预约系统（Vue 3 + Spring Boot + 人脸识别） |
| `Emnedded/` | 嵌入式系统 | STM32 / HAL / CAN 通信 / 三轴机械臂 / Webots 仿真 |
| `Humanities and Society/` | 人文与社会 | 南头古城青年租户兴趣社交小程序（实地调研 + 方案 + 期末路演） |
| `Signals_and_Systems/` | 信号与系统 | 沐音 ShowerTunes 期末项目：LMS 自适应滤波降噪（LabVIEW / myRIO） |
| `quantifying engineering design/` | 量化工程设计 | 散热片、饮水机、波浪实验与量化分析 |
| `robot_basis/` | 移动机器人基础 | 全向三轮扫地机器人：底盘 / 里程计 / SLAM 建图 |
| `三维建模与仿真/` | 三维建模与仿真 | 折叠电助力自行车「4+2」骑游场景 |
| `工程原理/` | 工程原理 | 交流电路、电子秤、循迹小车 PCB、Multisim 仿真 |
| `量化工程分析/` | 量化工程分析 | 无动力船舶设计：船型对比 + 工程计算 |
| `Business and Marketing/` | 商业与市场 | 颈衡 · 电子理疗仪：用户研究 + 产品定义 + 立项书 |
| `Medical Device Design/` | 医疗器械设计 | 仿真资料 |
| `Robot System Design/` | 机器人系统设计 | 智能复合机器人：视觉识别 + 抓取联动（ROS / MoveIt） |
| `System Control and Optimization/` | 系统控制与优化 | 无人机 PID 姿态控制 + ego-planner + MPC 轨迹跟踪 |

## 仓库结构

```text
course-project/
├── README.md
├── .gitattributes                       # Git LFS 规则
├── Business and Marketing/              # 商业与市场
├── Conputer_basics/                     # 计算机基础
├── Emnedded/                            # 嵌入式系统
├── Humanities and Society/              # 人文与社会
├── Medical Device Design/               # 医疗器械设计
├── Robot System Design/                 # 机器人系统设计
├── Signals_and_Systems/                 # 信号与系统
├── System Control and Optimization/     # 系统控制与优化
├── quantifying engineering design/      # 量化工程设计
├── robot_basis/                         # 移动机器人基础
├── 三维建模与仿真/                      # 三维建模与仿真
├── 工程原理/                            # 工程原理
└── 量化工程分析/                        # 量化工程分析
```

---

## 课程详情

### 计算机基础（`Conputer_basics/`）

学院会议室预约系统「智脸通」：从"跑空、冲突、难管理"的真实痛点出发，把预约 → 人脸验证 → 开门串成自动化流程。负责需求分析与功能 / 非功能需求定义，拆成 8 大模块；把体验翻译成可验收指标（人脸验证 ≤2 秒、并发 ≥500 人、可用性 ≥99.5%）。技术选型 Vue 3 + Element Plus、Uni-app、Spring Boot、Redis、百度 AI 人脸识别 API，安全需求前置（加密存储、BCrypt/SHA-256、RBAC、HTTPS）。

**目录**：`ispace/`、`project/`、`python/`、`作业/`、`后端代码/`、`视频分析与展示/`，含开发过程记录与课堂笔记。

### 嵌入式系统（`Emnedded/`）

三轴机械臂制作：把"用遥控器控制三轴机械臂多种模式运动"这个目标拆成 4 阶段可执行路径 —— 控制板基础（GPIO / 中断 / PWM / 串口）→ CAN 通信一拖三（使能 / 零点 / 速度 / MIT / 位置-速度模式）→ 正逆运动学与轨迹规划 → Webots 仿真 + FreeRTOS；硬件并行 3D 建模打印。

**目录**：`HAL/`、`STM32芯片原理手册/`、`Tool2.0/`、`matlab/`、`python/`、`solidworks/`、`webots/`、`串口/`、`嘉立创/`、`嵌入式项目资料/`，含 Debug 笔记。

### 人文与社会（`Humanities and Society/`）

南头古城青年租户兴趣社交小程序：实地走访古城，围绕 18–35 岁异地独居青年"独居、邻里陌生、同好难寻"的痛点，定位"以租户为核心、兴趣导向的轻量化社区社交小程序"。三大创新：社区 / 商户 / 个人三类活动聚合、兴趣标签匹配低压力社交、微信小程序零下载；配套运营方案与风险应对。

**目录**：任务书 PDF、`方案/`、`期末路演/`（展览相关材料、路演成果）、三次调研实践记录。

### 信号与系统（`Signals_and_Systems/`）

沐音 ShowerTunes 期末项目：浴室淋浴声分析，用 **LMS 自适应滤波器**降噪（阶数 N=64、步长 μ=0.02、目标 SNR ≥ 12 dB），处理 ref/mic 各 3 档音量与淋浴声共 8 个 16 kHz 音频，并做采样率适配。

**目录**：`LABVIEW/`、`final_project/`、`python/`、`test/`、`作业/`、`配套程序--myRIO/`。

### 量化工程设计（`quantifying engineering design/`）

围绕散热片、饮水机、波浪等对象做量化实验与报告，含第一 / 二版实验报告、汇报 PPT 与海报。

**目录**：`heat_sink/`、`water/`、`wave/`、`wave_middle/`、`python/`。

### 移动机器人基础（`robot_basis/`）

全向三轮移动扫地机器人：完成底盘设计、运动控制、里程计解算、路径规划与 SLAM 仿真建图。主导排查"SLAM 建图失败"问题，拆成三层根因 —— TF 时间戳错误（绑定 `msg.header.stamp`）、里程计开环漂移（引入 EKF 融合）、雷达数据多为 inf / 超范围（待解决）。里程计精度 X 轴 ±0.02 m、Yaw 轴 ±0.01 m。

**目录**：`lslidar_driver/`、`my_base/`、`tbot_description/`、`tbot_nav2/`、`机器人照片/`，含调试报告与中期 / 期末汇报 PPT。

### 三维建模与仿真（`三维建模与仿真/`）

折叠电助力自行车「4+2」骑游场景：负责用户定义与场景调研，把空间、续航、便携、路况四类痛点翻译成设计要求（可折叠小体积、长续航快拆、单人可搬运、平顺动力辅助），并参与结构设计与整车装配建模。

**目录**：`4 2_骑游电助力战略.pptx`、`作业/`、`折叠/`、`项目/`。

### 工程原理（`工程原理/`）

交流电路作业、发光二极管电流问题、电子秤实验报告与拆解报告、循迹小车 PCB 板，以及 Multisim 仿真文件。

**目录**：`工程原理-Multisim/`、`电子秤拆解报告素材/`，含多份 Word 作业与 `.eprj` 工程文件。

### 量化工程分析（`量化工程分析/`）

无动力船舶设计：在尖底船与平底船之间做有依据的方案取舍（选尖底船，因面向高速与抗风浪），负责工程计算 —— 用 SolidWorks 取质心、Free Ship 与 Python 按阿基米德原理算不同载重下的水线与吃水深度（船体 55×20×12 cm，空载 1.416 kg、吃水 0.0386 m）。

**目录**：`船舶/`、`船舶实践报告.docx`、`无动力船舶设计项目.docx`、`3D建模.mp4`、`动画.mp4`、`曲面的表示MATLAB代码/`。

### 商业与市场（`Business and Marketing/`）

颈衡 · 电子理疗仪：从"买来就闲置"（闲置率 23.3%）重新定义产品。三源研究（5 场深访 + 两轮问卷 + 约 1100 条竞品评论），切出"自己扛族"人群，把产品定义为三层能力栈（可信层 → 有效层 → 留存层），并明确砍掉 AI 自动识别痛处等 3 项"看起来很酷"的功能。交付 31 页立项书、PRD、SAB 需求分级与答辩稿。

**目录**：`产品定义/`、`产品概念设计/`、`产品营销/`、`市场调研/`、`用户研究/`、`竞品分析/`、`项目立项书/`。

### 医疗器械设计（`Medical Device Design/`）

医疗器械设计相关课程资料。

**目录**：`仿真/`。

### 机器人系统设计（`Robot System Design/`）

智能复合机器人：任组长与系统集成，基于 ROS Noetic + OpenCV + MoveIt!，让机器人现场识别随机抽签的三色立方体并自主抓取放置。关键技术包括三色 HSV 抗干扰识别、反光立方体三维定位、四级坐标变换、36 种随机任务的有限状态机调度；设计纯视觉 / 仅定位 / 单步监督 / 完整任务四种运行模式分级验证。

**目录**：`仓储拾取/`、`学习资料/`、`定点巡航/`、`实践1/`、`实践2/`、`实践3/`。

### 系统控制与优化（`System Control and Optimization/`）

无人机控制与规划三门连贯项目：① PID 姿态控制器设计（稳态误差 ≤0.01、相位裕度 >65°，含软件在环 / 硬件在环 / 实飞）；② ego-planner 轨迹规划复现（B 样条 + L-BFGS 四项代价优化，进阶 ego-swarm 集群）；③ MPC 轨迹跟踪（CasADi / Acados 方案调研复现）。

**目录**：`matlab/`、`作业/`、`课程项目1/`、`课程项目2-无人机轨迹规划与跟踪/`、`课程项目2-模型参数辨识/`、`课程项目3_MPC/`、`课程项目3_simulink/`。

---

## 使用说明

- 超过 100MB 的 6 个大文件（共约 3GB）通过 Git LFS 存储，clone 后需安装 Git LFS 并执行 `git lfs pull` 获取完整文件。
- 上传时已排除 `.pyc` 缓存、Office 锁文件、依赖目录等临时文件。
- 配套的个人产品仓库：[personal-project](https://github.com/c19306668384-afk/personal-project)。

## 相关链接

- 在线作品集：https://chenliting-portfolio.app.workbuddy.host/?sharecode=L57DNC6WJH
- 个人产品仓库：[personal-project](https://github.com/c19306668384-afk/personal-project)
