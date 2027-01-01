# course-project · 课程项目与工程能力归档

> 13 门课程的项目、实验与作业资料。对面试官：**不用全看**，下面「推荐先看」的 5 个项目已能覆盖产品定义、用户研究、软硬件开发与算法落地能力。

**定位**：学生 · 产品经理方向（智能硬件 / 软硬件结合）
**在线作品集**：[chenliting-portfolio.app.workbuddy.host/?sharecode=L57DNC6WJH](https://chenliting-portfolio.app.workbuddy.host/?sharecode=L57DNC6WJH)
**个人产品仓库**：[personal-project](https://github.com/c19306668384-afk/personal-project)

## 推荐先看（5 个）

| 能力 | 课程项目 | 看点 | 目录 |
|---|---|---|---|
| 需求定义与可验收指标 | 智脸通 · 会议室预约系统 | 把「跑空、冲突、难管理」翻译成 ≤2s / ≥500 并发 / ≥99.5% 指标 | [`Conputer_basics/`](Conputer_basics/) |
| 用户研究与立项 | 颈衡 · 电子理疗仪 | 从 23.3% 闲置率切出「自己扛族」，砍掉 3 项伪需求，交付 31 页立项书 | [`Business and Marketing/`](Business%20and%20Marketing/) |
| 嵌入式与硬件控制 | 三轴机械臂 | STM32 / CAN 一拖三 / 正逆运动学 / Webots / FreeRTOS | [`Emnedded/`](Emnedded/) |
| 机器人系统集成 | 智能复合机器人 | 组长与系统集成，ROS + OpenCV + MoveIt，36 种随机任务状态机 | [`Robot System Design/`](Robot%20System%20Design/) |
| 信号处理落地 | 沐音 LMS 自适应降噪 | LabVIEW / myRIO，N=64、μ=0.02、目标 SNR ≥ 12 dB | [`Signals_and_Systems/`](Signals_and_Systems/) |

**能力标签**：`用户研究` `产品定义` `Vue 3` `Spring Boot` `STM32` `CAN 通信` `FreeRTOS` `ROS` `SLAM` `MoveIt` `PID` `MPC` `LabVIEW` `LMS 自适应滤波` `SolidWorks` `Python`

---

## 课程索引（按能力分组）

### 产品与用户研究

| 目录 | 课程 | 核心内容 |
|---|---|---|
| [`Business and Marketing/`](Business%20and%20Marketing/) | 商业与市场 | 颈衡 · 电子理疗仪：5 场深访 + 两轮问卷 + 约 1100 条竞品评论，产品定义、PRD、SAB 需求分级与立项书 |
| [`Humanities and Society/`](Humanities%20and%20Society/) | 人文与社会 | 南头古城青年租户兴趣社交小程序：实地走访 + 方案 + 期末路演 |

### 嵌入式与硬件

| 目录 | 课程 | 核心内容 |
|---|---|---|
| [`Emnedded/`](Emnedded/) | 嵌入式系统 | 三轴机械臂：GPIO / 中断 / PWM / 串口 → CAN 一拖三 → 正逆运动学 → Webots + FreeRTOS |
| [`工程原理/`](%E5%B7%A5%E7%A8%8B%E5%8E%9F%E7%90%86/) | 工程原理 | 交流电路、电子秤拆解与校准、循迹小车 PCB、Multisim 仿真 |
| [`三维建模与仿真/`](%E4%B8%89%E7%BB%B4%E5%BB%BA%E6%A8%A1%E4%B8%8E%E4%BB%BF%E7%9C%9F/) | 三维建模与仿真 | 折叠电助力自行车「4+2」骑游场景：用户定义、痛点转设计要求、整车装配建模 |

### 机器人与自动控制

| 目录 | 课程 | 核心内容 |
|---|---|---|
| [`robot_basis/`](robot_basis/) | 移动机器人基础 | 全向三轮扫地机器人：底盘、里程计、路径规划与 SLAM 建图；三层根因定位 + EKF 融合 |
| [`Robot System Design/`](Robot%20System%20Design/) | 机器人系统设计 | 智能复合机器人：三色 HSV 识别、三维定位、四级坐标变换、36 种任务有限状态机 |
| [`System Control and Optimization/`](System%20Control%20and%20Optimization/) | 系统控制与优化 | 无人机 PID 姿态控制 + ego-planner 轨迹规划 + MPC 轨迹跟踪 |

### 数据与算法

| 目录 | 课程 | 核心内容 |
|---|---|---|
| [`Conputer_basics/`](Conputer_basics/) | 计算机基础 | 智脸通 · 会议室预约系统：Vue 3 + Element Plus + Spring Boot + Redis + 人脸识别 API |
| [`Signals_and_Systems/`](Signals_and_Systems/) | 信号与系统 | 沐音 ShowerTunes 期末项目：8 个 16 kHz 音频、LMS 自适应滤波降噪（LabVIEW / myRIO） |
| [`量化工程分析/`](%E9%87%8F%E5%8C%96%E5%B7%A5%E7%A8%8B%E5%88%86%E6%9E%90/) | 量化工程分析 | 无动力船舶设计：尖底船 vs 平底船数据驱动取舍，SolidWorks / Free Ship / Python 工程计算 |
| [`quantifying engineering design/`](quantifying%20engineering%20design/) | 量化工程设计 | 散热片、饮水机、波浪实验与量化分析报告 |

### 其他资料

| 目录 | 课程 | 核心内容 |
|---|---|---|
| [`Medical Device Design/`](Medical%20Device%20Design/) | 医疗器械设计 | 仿真资料 |

---

## 使用说明

- **目录命名**：部分顶层目录沿用课程原始英文命名（含原始拼写），保留原样以对应历史提交与原始材料，上表已给出对应中文课程名。
- **内容范围**：已清理软件安装包、厂商 SDK 驱动、编译产物、原始访谈录音/视频与第三方资料，只保留报告、代码与成果文件。
- **隐私处理**：已移除真实姓名、学号、私人邮箱与作者信息，仓库内容与历史提交均已核查。
- 配套的个人产品仓库：[personal-project](https://github.com/c19306668384-afk/personal-project)。

## 相关链接

- 在线作品集：https://chenliting-portfolio.app.workbuddy.host/?sharecode=L57DNC6WJH
- 个人产品仓库：[personal-project](https://github.com/c19306668384-afk/personal-project)
